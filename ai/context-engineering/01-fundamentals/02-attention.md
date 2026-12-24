---
title: Transformer Attention（Q/K/V、causal mask、multi-head、O(n²) 成本）
aliases: [self-attention, causal mask, multi-head attention, attention 成本]
tags: [context-engineering, transformer, attention]
created: 2026-10-19
related:
  - "[[01-tokenization]]"
  - "[[03-kv-cache]]"
  - "[[04-long-context-quality]]"
---
# Transformer Attention

> [!summary] TL;DR
> - **Attention 看到的是數字，不是文字**：
>   - 文字 → tokenizer 換成 ID → 查 embedding 表換成向量 → 進到第 1 層 attention；之後每層的輸入是上一層的輸出。
>   - `SmolLM2-135M` 是 49,152 × 576 的 embedding 表、30 層（實測 config，<u>Section 0.1</u>）。
> - 每個 token 產生 **Q（query：我要找什麼）、K（key：我有什麼）、V（value：我的內容）**。
>   - Token 對每個 token 算 `Q·K / √d` 分數，softmax 成權重，再對 V 加權平均。這一步決定「這個 token 從 context 裡讀到什麼」。
> - **Causal mask** 把未來 token 的分數設成 `-inf`，權重變 0。實測：句子後面多接一個 token，前 4 個 token 的輸出**完全不變**（max |Δ| = 0.0）；沒有 mask 時會變（0.269）。這正是 KV cache 能成立的原因（[03-kv-cache.md](03-kv-cache.md)）。
> - **Multi-head**：把 `d_model` 切成多份各自做 attention。SmolLM2-135M 是 576 = 9 heads × 64，每層每個 head 都有一張 n × n 的權重矩陣（實測 shape `(1, 9, 6, 6)`）。
> - **O(n²)**：分數矩陣是 n × n。實測一個 head：n 從 1024 加倍到 8192，矩陣 4 → 16 → 64 → 256 MiB，每次加倍正好 ×4；計算時間 0.9 → 65.1 ms（8 倍長、約 72 倍時間）。Context 長度加倍，attention 的記憶體和運算約變 4 倍。
> - **Attention ≠ transformer**：attention 是每層裡的一個機制，transformer 是整個架構（embedding + 30 層 attention 加 MLP + 輸出層）。
>   - SmolLM2-135M 的參數只有 19.7% 在 attention，59.2% 在 MLP、21.0% 在 embedding 表（實測，<u>Section 5</u>）。
> - 真模型的 attention 矩陣上三角全是 0（causal mask），而且第 15 層把 80–99% 的權重放在**第一個 token**（實測，一個 head）。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6、numpy 2.5.4、torch 2.14.1+cpu、transformers 5.20.1，在 scratchpad 的拋棄式 venv 執行，CPU only。
> - <u>Section 1</u>–<u>Section 2</u> 的 Q/K/V 是 `numpy` 隨機 seed（`default_rng(0)`）產生的**玩具權重**：數字是真的計算結果，但不代表任何模型學到的語意。<u>Section 3.3</u> 是真模型 `HuggingFaceTB/SmolLM2-135M` 的 attention。
> - <u>Section 0.1</u> 的 SmolLM2-135M `config.json`（`vocab_size` 49,152、`hidden_size` 576、`num_hidden_layers` 30）與 tokenizer 切法：2026-10-21；Python 3.14.6、tokenizers 0.23.3、huggingface_hub 2.2.0，在 scratchpad 的拋棄式 venv 執行。<u>Section 0.1</u> 的 mermaid 未經 `mermaid.parse()` 驗證（環境沒有 node）。
> - <u>Section 5</u> 的模型結構與參數量：2026-10-21；Python 3.14.6、torch 2.14.1+cpu、transformers 5.20.2，在 scratchpad 的拋棄式 venv 執行。<u>Section 5.2</u> 的 mermaid 未經 `mermaid.parse()` 驗證（環境沒有 node）。
> - <u>Section 4</u> 的計時是 CPU 上的 numpy 矩陣乘法，只看趨勢，不代表 GPU 上的數字。FlashAttention 的部分引自論文，未實測。

---
## 0. Attention 是什麼
> 一句話：讓每個 token 的意思依上下文而定。

---
### 主要作用

1. **消除歧義**
   沒有 attention 時，`bank` 永遠是同一個 vector。有了 attention，它會看周圍的字。旁邊有 `river` 就偏向「河岸」，旁邊有 `money` 就偏向「銀行」。

2. **建立遠距離關聯**
   例如代名詞指代（`it` → `animal`）、主詞和動詞的一致、前文定義的變數名稱。不管兩個 token 相隔多遠，attention 都能一步直接連上。RNN 則必須一格一格傳遞，距離一遠資訊就會流失。

3. **動態決定資訊流向**
   權重不是固定的，而是依據每次的輸入即時計算。同一個模型面對不同句子，「該看哪裡」也會不同。

4. **可平行計算**
   所有 token 同時計算，不必依序處理，所以能在 GPU 上訓練超大模型。


---
### 0.1 文字怎麼走到 attention？

Attention 看不到文字，也看不到 ID；它收到的是每個 token **目前的一串數字**。

用真模型 SmolLM2-135M 看 `Claude reads the prompt` 一路怎麼走（實測）：

>📌**Remark**
>- `Attention` = 大家交換資訊：每個 token 去看其他 token，把讀到的東西混進自己身上。
>- `MLP` = 各自回座位消化：每個 token 自己把剛收到的資訊再加工一次，不再看別人。
>
> Attention 決定「從誰那裡讀」，MLP 決定「讀到以後怎麼處理」。

<br/>

>📌**爲何要經過多層 self-attention?**
>
>因為一層 attention 只能做一輪「看別人、混資訊」。很多關係需要先知道 A，才能推出 B，必須疊好幾輪。
>
>**① 多步推理需要多跳**
>
>例子（示意，未實測）：`Alice 把書給了 Bob，他很開心。`「他」指的是誰？
>
>- **第一層**：「他」只能看到表面資訊，Alice、Bob 都是人名
>- **中間層**：「Bob」已經融合了「接收者」的資訊
>- **後面的層**：「他」再看「Bob」時，看到的已經是「收到東西的人」，所以能做出更好的判斷
>
>> 後面的層看的是前面層加工過的表示，所以每多一層，就能多推一步。
>
>- 已知的具體例子是 **induction head**：負責「前面出現過 A B，現在又看到 A，就預測 B」這種複製模式。
>    - 研究顯示，這種機制至少需要兩層 attention 互相配合才能形成（引自 Anthropic〈In-context Learning and Induction Heads〉等研究，未實測）。
>
>---
>**② 由淺到深的層次結構**
>
>**Probing（探測）** 研究：拿某一層的向量去訓練一個小分類器，看它能不能預測出詞性、句法這類資訊。這類研究觀察到一個大致趨勢，是傾向，不是嚴格分工（引自 probing 研究，未實測）：
>
>- **低層**：詞性、局部片語、鄰近字的關係
>- **中層**：句法結構、指代
>- **高層**：語意、任務相關的抽象概念
>
>這跟 CNN（Convolutional Neural Network，卷積神經網路，常用在影像）的情況類似：從邊緣到形狀再到物件，一層一層組合起來。
>
>---
>**③ 單層的表達能力有限**
>
>- Attention 的輸出是對 V 做加權平均，偏向線性組合。
>    - 權重本身是 softmax 算出來的，但輸出仍是各個 V 按比例相加。
>- 每層後面接的 MLP（也叫 FFN，Feed-Forward Network）提供非線性轉換：SmolLM2 用的是 SiLU。
>
>> 「attention 加 MLP」疊很多次之後，模型才有足夠能力表達複雜的函數；只疊一層，就像只用一層的神經網路，能做的事很有限。

```mermaid
flowchart TD
    T["文字：Claude reads the prompt"] -->|"① tokenizer"| I["6 個 ID<br>Cl 3603 · aud 6155 · e 85<br>Ġreads 12927 · Ġthe 260 · Ġprompt 6011"]
    I -->|"② 查 embedding 表（49,152 列 × 576 欄）"| E["6 個向量，每個 576 個數字<br>Ġthe = 第 260 列"]
    E ==>|"③ 進到第 1 層的 attention"| L1["第 1 層：attention，再 MLP"]
    L1 -->|"④ 輸出交給下一層"| L2["第 2 層：attention，再 MLP"]
    L2 -->|"…"| L30["第 30 層：attention，再 MLP"]
    L30 --> P["預測下一個 token"]
```

- **① tokenizer**：文字切成 token、換成 ID（[01-tokenization.md](01-tokenization.md) <u>Section 1.1</u>）。`Claude` 被切成 `Cl` `aud` `e` 3 塊，所以是 6 個 token。
- **② embedding**：模型裡有一張 49,152 列 × 576 欄的表，vocab 裡每個 token 一列。用 ID 查表，`Ġthe` 的 ID 是 260，就取第 260 列。
    - 這就是「模型替每個 token 準備一組 embedding」（[01b-bpe.md](01b-bpe.md) <u>Section 2.5</u>），也是 vocab 越大、模型參數越多的原因。
- **③④ 進到 attention**：每一層的第一步是 attention。
    - 第 1 層收到的是 embedding，也就是 <u>Section 1.3</u> code 裡的 `X`；接著 `X` 乘上 `Wq`、`Wk`、`Wv` 得到 Q、K、V。
    - 第 2 層以後收到的是上一層的輸出，每個 token 的數字已經混進別的 token 的資訊。**推論**：SmolLM2 有 30 層，每個 token 要經過 30 次 attention，一層比一層讀到更多。

> 「進到 attention」= 某一層準備開始做 attention 的那一刻：第 1 層看到 embedding，之後每一層看到上一層的結果。

- **筆記的玩具例子跳過了 ① ②**：<u>Section 1.3</u> 的 `X = rng.normal(size=(4, 4))` 是直接隨機產生的，假裝它是 4 個 token 的 embedding，每個只有 4 個數字。所以玩具例子是 4 個 token，真模型是 6 個。
- **位置資訊**：光有 embedding，分不出 `the` 是第幾個字。SmolLM2 的 config 有 `rope_theta`，代表它用 **RoPE（Rotary Position Embedding）**，在 attention 裡依位置「旋轉」Q 和 K，把位置放進比對分數裡（引自 RoPE 的說明，未實測）。

---
### 0.2 每個 token 要問的問題：「我該從哪些字讀資訊？」

把 attention 想成**在圖書館查資料**：

- **Q（query）**：你手上的查詢單，寫著「我要找什麼」
- **K（key）**：每本書書背的標籤，寫著「我有什麼」
- **V（value）**：書的內容
- 查詢單和每個標籤比對，越像分數越高，分數高的書就多讀一點

> Attention = 拿自己的 Q 去和每個 token 的 K 比對，再按比對結果混合大家的 V。

---
### 0.3 一步一步看：`the` 在看誰

句子 `Claude reads the prompt`，看第 3 個 token `the`（<u>Section 1.3</u> 實測輸出 ① ② 的第 3 列）：

```text
步驟 1 比對：the 的 Q 和每個 K 算分數（Q·K / √d）
       Claude -0.49   reads -0.39   the 0.73   prompt 1.64
步驟 2 換成比例：softmax，加總 = 1
       Claude 0.07    reads 0.08    the 0.24   prompt 0.61
步驟 3 混合：the 的輸出 = 0.07 × V(Claude) + 0.08 × V(reads) + 0.24 × V(the) + 0.61 × V(prompt)
```

- 分數只差 0.91（1.64 vs 0.73），比例卻是 0.61 vs 0.24：softmax 會放大差距。
- 每個 token 都要做一次步驟 1：4 個 token 就是 4 × 4 = 16 個分數。

> 一個 token 讀到什麼，取決於它的 Q 和誰的 K 最像。

---
### 0.4 兩個限制：不能偷看未來、越長越貴

**① 不能偷看未來**（causal mask，<u>Section 2</u>）

- 上面的 `the` 有 61% 來自**後面**的 `prompt`
- 但生成文字時，`prompt` 還沒寫出來，不可能看到
- 所以把未來 token 的分數改成 `-inf`，比例變 0：`the` 變成 Claude 0.18、reads 0.20、the 0.62、prompt 0（<u>Section 2.3</u> 實測）

> 每個 token 只看自己和前面的 token。

**② 越長越貴**（O(n²)，<u>Section 4</u>）

- n 個 token 兩兩比對，就是 n × n 個分數
- 實測一個 head：n 從 1024 加倍到 2048，分數矩陣從 4 MiB 變 16 MiB

> Context 長度加倍，attention 的成本約變 4 倍。

---
## 1. Q、K、V：每個 token 怎麼決定看誰

### 1.1 為什麼要注意

Context engineering 處理的「放什麼進 context」，最後都要經過 attention 才會影響輸出：模型每產生一個 token，都靠 attention 決定要從前面哪些 token 讀資訊。Context 越長、這一步越貴（<u>Section 4</u>），塞進去的東西也會互相搶權重（[04-long-context-quality.md](04-long-context-quality.md)）。

---
### 1.2 圖解：`the` 這個 token 在看誰

句子 `Claude reads the prompt`，看第 3 個 token `the` 的那一列（<u>Section 1.3</u> 輸出 ① ②，沒有 mask）：

```mermaid
flowchart LR
    Q["the 的 Q"] -->|"Q·K 除以 √4"| S["分數<br>Claude -0.49<br>reads -0.39<br>the 0.73<br>prompt 1.64"]
    S -->|"softmax"| W["權重（加總 = 1）<br>Claude 0.07<br>reads 0.08<br>the 0.24<br>prompt 0.61"]
    W -->|"對 V 加權平均"| O["the 的輸出<br>61% 來自 prompt"]
    classDef bad fill:#ffebee,stroke:#e53935
    class O bad
```

- Softmax 把分數差距放大：`prompt` 的分數 1.64 只比 `the` 的 0.73 高 0.91，權重卻是 0.61 vs 0.24。
- ⚠️ `the` 有 61% 的資訊來自**後面**的 `prompt`。生成文字時，`prompt` 根本還沒產生，這在推論時不可能發生，所以需要 causal mask（<u>Section 2</u>）。

---
### 1.3 實測

```python
import numpy as np

rng = np.random.default_rng(0)
tokens = ["Claude", "reads", "the", "prompt"]
d = 4
X = rng.normal(size=(len(tokens), d))           # token embeddings (toy)
Wq, Wk, Wv = (rng.normal(size=(d, d)) for _ in range(3))

def softmax(z):
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)

def attend(X, causal):
    Q, K, V = X @ Wq, X @ Wk, X @ Wv            # each token -> Q, K, V
    S = Q @ K.T / np.sqrt(d)                    # n x n scores
    if causal:                                  # future positions -> -inf
        S = np.where(np.triu(np.ones_like(S, dtype=bool), k=1), -np.inf, S)
    A = softmax(S)                              # each row sums to 1
    return S, A, A @ V                          # output = weighted sum of V

S, A, O = attend(X, causal=False)
```

輸出（列 = 正在看的 token，欄 = 被看的 token，順序 `Claude reads the prompt`）：

```text
== ① scores Q·K^T/sqrt(d), no mask
[[-0.59 -2.04  1.59  2.35]
 [-1.47 -6.99  4.9   6.84]
 [-0.49 -0.39  0.73  1.64]
 [-0.03 -0.8   1.05  0.92]]
== ② weights softmax, no mask (rows sum to 1)
[[0.03 0.01 0.31 0.65]
 [0.   0.   0.13 0.87]
 [0.07 0.08 0.24 0.61]
 [0.14 0.07 0.42 0.37]] [1. 1. 1. 1.]
```

- 除以 `√d` 是為了讓分數不要隨維度變大而爆掉：`d` 越大，`Q·K` 的變異越大，softmax 會變得極端（幾乎 one-hot）。
- 4 個 token 就有 4 × 4 = 16 個分數：**每個 token 對每個 token** 都要算一次，這就是 <u>Section 4</u> 的 n²。
- Q、K、V 各自代表什麼、為什麼除以 `√d`、W_Q 怎麼學出來，見 [02b-qkv.md](02b-qkv.md)。

---
## 2. Causal mask

### 2.1 為什麼要注意

Decoder 模型（GPT、Claude、Llama）一次產生一個 token，產生第 k 個 token 時只看得到前 k−1 個。訓練時為了一次算完整句，用 causal mask 擋住「偷看未來」。這個限制有一個重要副作用：**舊 token 的計算結果不會因為後面加了新 token 而改變**，所以可以快取（[03-kv-cache.md](03-kv-cache.md)）。

---
### 2.2 圖解：加上 mask 前後，同一列 `the`

```mermaid
flowchart LR
    subgraph NM["沒有 mask"]
        A["the 的權重<br>Claude 0.07 · reads 0.08<br>the 0.24 · prompt 0.61"]
    end
    subgraph CM["causal mask"]
        B["the 的權重<br>Claude 0.18 · reads 0.20<br>the 0.62 · prompt 0"]
    end
    A -->|"prompt 的分數 1.64 改成 -inf"| B
```

- 被擋掉的 0.61 不是消失，而是 softmax 重新分配給前面 3 個 token：`the` 自己從 0.24 升到 0.62。

接著在句尾多接一個 token `carefully`（<u>Section 2.3</u> 輸出 ④）：

```mermaid
flowchart LR
    S4["Claude reads the prompt<br>前 4 個 token 的輸出"]
    S5["Claude reads the prompt carefully<br>前 4 個 token 的輸出"]
    S4 ==>|"causal mask：max 變化 0.0"| S5
    S4 -.->|"沒有 mask：max 變化 0.269"| S5
    classDef good fill:#e8f5e9,stroke:#43a047
    class S5 good
```

- 有 causal mask 時，前 4 個 token 的輸出**一個 bit 都沒變**：它們本來就看不到第 5 個 token。
- 所以生成第 5 個 token 時，前 4 個 token 的 K、V 不必重算，直接拿上次的，這就是 KV cache。

---
### 2.3 實測

```python
Sc, Ac, Oc = attend(X, causal=True)

x_new = rng.normal(size=(1, d))                 # 5th token: "carefully"
X5 = np.vstack([X, x_new])
_, _, O5_causal = attend(X5, causal=True)
_, _, O5_full = attend(X5, causal=False)
print("causal: max |Δ| of first 4 outputs =", np.abs(O5_causal[:4] - Oc).max())
print("no mask: max |Δ| of first 4 outputs =", np.abs(O5_full[:4] - O).max().round(3))
```

```text
== ③ weights with causal mask
[[1.   0.   0.   0.  ]
 [1.   0.   0.   0.  ]
 [0.18 0.2  0.62 0.  ]
 [0.14 0.07 0.42 0.37]]
== ④ append 5th token 'carefully'
causal: max |Δ| of first 4 outputs = 0.0
no mask: max |Δ| of first 4 outputs = 0.269
```

- 第 1 列 `Claude` 只能看自己，權重必然是 1。
- 第 2 列 `reads` 顯示 `1. 0.` 是四捨五入：分數 -1.47 vs -6.99，softmax 後是 0.996 vs 0.004。
- 最後一列 `prompt` 本來就能看全部 4 個 token，所以有沒有 mask 都一樣（對照輸出 ②）。

---
## 3. Multi-head

### 3.1 為什麼要注意

一個 head 只有一組權重分配。Multi-head 讓每個 head 都讀完整的 `d_model` 輸入，用自己的 Q/K/V 投影成 `d_model / h` 維，各自決定看誰，最後再把 h 個輸出接回來；被切開的是輸出，不是輸入（見 [02b-qkv.md](02b-qkv.md) <u>Section 4.5</u>）。不同 head 可以專門處理不同關係（例如前一個字、主詞、對應的括號）。對 context 成本的影響是：**每一層、每一個 head 都有一張 n × n 的權重矩陣**。

---
### 3.2 實測：shape 怎麼變

```python
dm, h = 8, 2
Xm = rng.normal(size=(4, dm))
Q = Xm @ rng.normal(size=(dm, dm))
Qh = Q.reshape(4, h, dm // h).transpose(1, 0, 2)   # (heads, tokens, head_dim)
print("Q", Q.shape, "-> per-head", Qh.shape, "-> scores per head", (Qh @ Qh.transpose(0, 2, 1)).shape)
```

```text
Q (4, 8) -> per-head (2, 4, 4) -> scores per head (2, 4, 4)
```

`d_model` 8 切成 2 個 head，每個 head 的 `head_dim` 是 4；每個 head 各有一張 4 × 4 分數矩陣。

---
### 3.3 實測：真模型 SmolLM2-135M

同一句 `Claude reads the prompt` 丟進真模型，取出 attention 權重：

```python
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

repo = "HuggingFaceTB/SmolLM2-135M"
tok = AutoTokenizer.from_pretrained(repo)
model = AutoModelForCausalLM.from_pretrained(repo, attn_implementation="eager")  # eager: 才會回傳權重
ids = tok("Claude reads the prompt", return_tensors="pt")
with torch.no_grad():
    out = model(**ids, output_attentions=True)
print(out.attentions[0][0, 0])     # layer 0, batch 0, head 0
```

```text
config: layers 30 q heads 9 kv heads 3 hidden 576 head_dim 64
tokens: ['Cl', 'aud', 'e', 'Ġreads', 'Ġthe', 'Ġprompt']
num attention tensors: 30 shape of one: (1, 9, 6, 6)
layer 0 head 0:
tensor([[1.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.49, 0.51, 0.00, 0.00, 0.00, 0.00],
        [0.13, 0.23, 0.64, 0.00, 0.00, 0.00],
        [0.20, 0.24, 0.24, 0.32, 0.00, 0.00],
        [0.04, 0.04, 0.09, 0.05, 0.78, 0.00],
        [0.12, 0.09, 0.10, 0.18, 0.12, 0.39]], dtype=torch.bfloat16)
layer 15 head 0:
tensor([[1.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.99, 0.01, 0.00, 0.00, 0.00, 0.00],
        [0.95, 0.03, 0.02, 0.00, 0.00, 0.00],
        [0.80, 0.05, 0.07, 0.08, 0.00, 0.00],
        [0.93, 0.01, 0.02, 0.03, 0.01, 0.00],
        [0.82, 0.01, 0.01, 0.02, 0.06, 0.08]], dtype=torch.bfloat16)
```

- **Tokenization 先決定 n**：`Claude` 在這個 tokenizer 被切成 `Cl` `aud` `e` 三個 token（`Ġ` 代表前導空白，見 [01-tokenization.md](01-tokenization.md) <u>Section 1.1</u>），所以 4 個字變成 6 × 6 的矩陣。
- **上三角全是 0.00**：真模型確實套了 causal mask。
- **`(1, 9, 6, 6)` × 30 層**：9 個 head、30 層，一次 forward 就有 270 張 6 × 6 權重矩陣。
- **第 15 層把大部分權重放在第一個 token**（`Cl` 拿到 0.80–0.99）。這種「第一個 token 吸走權重」的現象在文獻中叫 **attention sink**（Xiao et al., 2023，*Efficient Streaming Language Models with Attention Sinks*；引自論文，本篇只在一個 head 觀察到，未系統性實測）。
- `kv heads 3` 少於 `q heads 9`：這是 GQA，9 個 query head 共用 3 組 K/V，用來縮小 KV cache，見 [03-kv-cache.md](03-kv-cache.md)。

---
## 4. O(n²) 成本

### 4.1 為什麼要注意

n 個 token，每個都對每個算分數，就是 n × n。Context 從 4k 拉到 8k，attention 這部分約變 4 倍，不是 2 倍。這是「長 context 又貴又慢」的根源之一，也是 prompt caching 能省很多的原因（省掉的 prefill 正是這段運算）。

---
### 4.2 圖解：每次加倍，矩陣 ×4

```mermaid
flowchart LR
    A["n = 1024<br>4 MiB<br>0.9 ms"] -->|"n ×2 → 記憶體 ×4"| B["n = 2048<br>16 MiB<br>4.2 ms"]
    B -->|"n ×2 → 記憶體 ×4"| C["n = 4096<br>64 MiB<br>14.2 ms"]
    C -->|"n ×2 → 記憶體 ×4"| D["n = 8192<br>256 MiB<br>65.1 ms"]
    classDef bad fill:#ffebee,stroke:#e53935
    class D bad
```

- 記憶體每次精準 ×4；時間從 1024 到 8192（8 倍長）變成約 72 倍。
- 這只是**一個 head、一層**的分數矩陣（fp32）。

---
### 4.3 實測

```python
import time
for n in [1024, 2048, 4096, 8192]:
    Qn = rng.standard_normal((n, 64), dtype=np.float32)   # head_dim = 64
    Kn = rng.standard_normal((n, 64), dtype=np.float32)
    t = time.perf_counter()
    for _ in range(3):
        Sn = Qn @ Kn.T
    dt = (time.perf_counter() - t) / 3
    print(f"n={n:5d}  matrix {n}x{n} = {Sn.nbytes/2**20:7.1f} MiB  QK^T {dt*1000:7.1f} ms")
```

```text
n= 1024  matrix 1024x1024 =     4.0 MiB  QK^T     0.9 ms
n= 2048  matrix 2048x2048 =    16.0 MiB  QK^T     4.2 ms
n= 4096  matrix 4096x4096 =    64.0 MiB  QK^T    14.2 ms
n= 8192  matrix 8192x8192 =   256.0 MiB  QK^T    65.1 ms
```

---
### 4.4 換算到真模型

**推論**（依 <u>Section 4.3</u> 的公式與 Llama-3-8B 公開架構：32 層、32 個 query head）：

| 項目 | 算式 | 結果 |
| :-- | :-- | --: |
| 一個 head 的分數矩陣，n = 8192，fp16 | 8192 × 8192 × 2 bytes | 128 MiB |
| 一層 32 個 head | 128 MiB × 32 | 4 GiB |
| 32 層如果全部同時存在 | 4 GiB × 32 | 128 GiB |

實際上沒有人這樣存。**FlashAttention**（Dao et al., 2022）把 Q/K/V 切成小塊在 GPU SRAM 裡算完 softmax 再丟掉，從不把完整的 n × n 矩陣寫進記憶體，所以 attention 的**記憶體**降到與 n 成線性；但**運算量仍是 O(n²)**（引自論文，未實測）。

---
### 4.5 限制

- 時間不是精準 ×4（0.9 → 4.2 → 14.2 → 65.1 ms，每步 ×4.7、×3.4、×4.6），因為 CPU cache、BLAS 的多執行緒效率會隨矩陣大小變。記憶體才是精準的 ×4。
- **計時要在 CPU 空閒時量**：第一次量時背景正在跑 Ollama，同樣的 code 量到 3.3 / 5.4 / 18.4 / 97.6 ms，比空閒時慢 1.3–3.7 倍。上面的數字是 CPU 空閒時重量的結果。
- 這裡只量了 `Q·Kᵀ`，沒有算 softmax、乘 V，也沒有算 attention 以外的 MLP。MLP 的成本和 n 成線性，所以 context 很短時 MLP 佔大宗，context 越長 attention 的 n² 越吃重（**推論**）。
- 生成階段（decode）每個新 token 只算 1 × n 的一列，靠的就是 KV cache；但產生 n 個 token 的總成本仍然是 1 + 2 + … + n，也是 O(n²)（**推論**）。Prefill 與 decode 的時間拆解見[02-latency.md](../02-api-cost-and-limits/02-latency.md)。

---
## 5. Transformer 和 attention 差在哪？

### 5.1 為什麼要分清楚

兩個詞常被混著用，連本篇標題都是「Transformer Attention」。但它們不是同一層級的東西：

- **Attention**：一個**機制**，負責讓每個 token 去看其他 token、混合大家的 V（<u>Section 1</u>）
- **Transformer**：一整個**模型架構**，attention 只是它每一層裡的其中一步

> 用 <u>Section 0.1</u> 的比喻：attention 是「開會交換資訊」這一個動作；transformer 是整個流程：先查表拿到 embedding、再開 30 次會，每次開完都各自回座位消化（MLP），最後預測下一個字。

分不清楚會誤判兩件事：

- **成本從哪來**：attention 的成本是 O(n²)（<u>Section 4</u>），但模型大部分的**參數**在 MLP，不在 attention（<u>Section 5.3</u>）。
- **改進在改哪裡**：FlashAttention 這類技術只改 attention 這一步（<u>Section 4.4</u>），transformer 其他部分不變。

---
### 5.2 圖解：SmolLM2-135M 裡，attention 在哪

```mermaid
flowchart TD
    I["6 個 ID：Cl aud e Ġreads Ġthe Ġprompt"] --> EMB["embed_tokens：49,152 × 576 查表"]
    EMB --> L1
    subgraph TF["Transformer：LlamaForCausalLM"]
        subgraph L1["LlamaDecoderLayer × 30（以第 1 層為例）"]
            N1["input_layernorm（RMSNorm）"] ==> ATT["self_attn：attention<br>q 576 · k 192 · v 192 · o 576"]
            ATT -->|"加回輸入（residual）"| N2["post_attention_layernorm（RMSNorm）"]
            N2 --> MLP["mlp：576 → 1536 → 576，SiLU"]
            MLP -->|"加回輸入（residual）"| OUT1["交給下一層"]
        end
        OUT1 --> FN["norm：最後的 RMSNorm"]
        FN --> HEAD["lm_head：576 → 49,152<br>和 embed_tokens 共用同一張表"]
    end
    HEAD --> P["下一個 token 的機率"]
    classDef att fill:#fff8e1,stroke:#f9a825
    class ATT att
```

- 黃色那一格才是 **attention**；整張圖（包含查表、30 層、MLP、normalization、輸出層）才是 **transformer**。
- 位置資訊（RoPE）不是獨立的一層：`rotary_emb` 算出旋轉角度，在 attention 裡套到 Q 和 K 上（<u>Section 0.1</u>）。

---
### 5.3 實測：把 SmolLM2-135M 拆開看

印出模型結構（`print(model.model.layers[0])`，節錄）：

```text
LlamaForCausalLM
model children: embed_tokens=Embedding, layers=ModuleList, norm=LlamaRMSNorm, rotary_emb=LlamaRotaryEmbedding
layers: 30
LlamaDecoderLayer(
  (self_attn): LlamaAttention(
    (q_proj): Linear(in_features=576, out_features=576, bias=False)
    (k_proj): Linear(in_features=576, out_features=192, bias=False)
    (v_proj): Linear(in_features=576, out_features=192, bias=False)
    (o_proj): Linear(in_features=576, out_features=576, bias=False)
  )
  (mlp): LlamaMLP(
    (gate_proj): Linear(in_features=576, out_features=1536, bias=False)
    (up_proj): Linear(in_features=576, out_features=1536, bias=False)
    (down_proj): Linear(in_features=1536, out_features=576, bias=False)
    (act_fn): SiLUActivation()
  )
  (input_layernorm): LlamaRMSNorm((576,), eps=1e-05)
  (post_attention_layernorm): LlamaRMSNorm((576,), eps=1e-05)
)
lm_head: Linear(in_features=576, out_features=49152, bias=False)  tied=True
```

- `self_attn` 是 attention，裡面 4 個矩陣：`q_proj`、`k_proj`、`v_proj` 產生 Q、K、V（<u>Section 1</u>），`o_proj` 把 9 個 head 的結果拼回 576 維。
- `k_proj`、`v_proj` 只輸出 192（= 3 個 head × 64），比 `q_proj` 的 576 少：這是 GQA，見 [03-kv-cache.md](03-kv-cache.md)。
- `tied=True`：`lm_head` 和 `embed_tokens` 是同一塊記憶體，輸出層直接共用 embedding 表。
- 印出的順序不是執行順序。執行順序是 `input_layernorm` → `self_attn` → 加回 → `post_attention_layernorm` → `mlp` → 加回（依 transformers 的 `LlamaDecoderLayer` 實作）。

參數分布（實測）：

| 部分 | 屬於 | 參數量 | 占比 |
| :-- | :-- | --: | --: |
| MLP（30 層） | transformer 的一部分 | 79,626,240 | 59.2% |
| Embedding 表 | transformer 的一部分 | 28,311,552 | 21.0% |
| **Attention（30 層）** | **attention 本身** | **26,542,080** | **19.7%** |
| RMSNorm（61 個） | transformer 的一部分 | 35,136 | 0.03% |
| 合計 | | 134,515,008 | |

> Attention 只占 SmolLM2-135M 參數的 19.7%；「135M」大部分是 MLP 和 embedding 表。

---
### 5.4 對照表

| | Attention | Transformer |
| :-- | :-- | :-- |
| 是什麼 | 一個機制：Q 比對 K、按權重混合 V | 一個模型架構：embedding + N 層（attention + MLP）+ 輸出層 |
| 在 SmolLM2-135M 裡 | 每層的 `self_attn` | 整個 `LlamaForCausalLM` |
| 會不會看其他 token | **會**：token 之間交換資訊的唯一管道 | 只有 attention 那一步會；MLP、norm 都是每個 token 各算各的 |
| 參數占比（SmolLM2-135M） | 19.7% | 100% |
| 成本和 context 長度 n | O(n²)（<u>Section 4</u>） | attention 部分 O(n²)、MLP 部分 O(n)（<u>Section 4.5</u>，**推論**） |

---
### 5.5 細節

- **Attention 比 transformer 早**：attention 最早用在 RNN 的翻譯模型上（Bahdanau et al., 2014）；transformer（Vaswani et al., 2017〈Attention Is All You Need〉）的改變是**拿掉 RNN**，只靠 attention 讓 token 交換資訊（引自論文，未實測）。
- **原始 transformer 有兩半**：encoder 和 decoder，用在翻譯。GPT、Llama、SmolLM2 只用 decoder 那一半，加上 causal mask（<u>Section 2</u>）；BERT 只用 encoder 那一半，可以看前後文（引自各模型論文，未實測）。
- **Self-attention vs cross-attention**：本篇講的都是 self-attention，Q、K、V 都來自同一段文字。原始 transformer 的 decoder 還有 cross-attention：Q 來自 decoder、K 和 V 來自 encoder（引自論文，未實測）。SmolLM2 這類 decoder-only 模型只有 self-attention（<u>Section 5.3</u> 的結構裡只有 `self_attn`）。
