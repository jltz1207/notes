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
> - 每個 token 產生 **Q（query：我要找什麼）、K（key：我有什麼）、V（value：我的內容）**。Token 對每個 token 算 `Q·K / √d` 分數，softmax 成權重，再對 V 加權平均。這一步決定「這個 token 從 context 裡讀到什麼」。
> - **Causal mask** 把未來 token 的分數設成 `-inf`，權重變 0。實測：句子後面多接一個 token，前 4 個 token 的輸出**完全不變**（max |Δ| = 0.0）；沒有 mask 時會變（0.269）。這正是 KV cache 能成立的原因（[03-kv-cache.md](03-kv-cache.md)）。
> - **Multi-head**：把 `d_model` 切成多份各自做 attention。SmolLM2-135M 是 576 = 9 heads × 64，每層每個 head 都有一張 n × n 的權重矩陣（實測 shape `(1, 9, 6, 6)`）。
> - **O(n²)**：分數矩陣是 n × n。實測一個 head：n 從 1024 加倍到 8192，矩陣 4 → 16 → 64 → 256 MiB，每次加倍正好 ×4；計算時間 0.9 → 65.1 ms（8 倍長、約 72 倍時間）。Context 長度加倍，attention 的記憶體和運算約變 4 倍。
> - 真模型的 attention 矩陣上三角全是 0（causal mask），而且第 15 層把 80–99% 的權重放在**第一個 token**（實測，一個 head）。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6、numpy 2.5.4、torch 2.14.1+cpu、transformers 5.20.1，在 scratchpad 的拋棄式 venv 執行，CPU only。
> - Section 1–2 的 Q/K/V 是 `numpy` 隨機 seed（`default_rng(0)`）產生的**玩具權重**：數字是真的計算結果，但不代表任何模型學到的語意。Section 3.3 是真模型 `HuggingFaceTB/SmolLM2-135M` 的 attention。
> - Section 4 的計時是 CPU 上的 numpy 矩陣乘法，只看趨勢，不代表 GPU 上的數字。FlashAttention 的部分引自論文，未實測。

---
## 0. Attention 是什麼

### 0.1 每個 token 要問的問題：「我該從哪些字讀資訊？」

把 attention 想成**在圖書館查資料**：

- **Q（query）**：你手上的查詢單，寫著「我要找什麼」
- **K（key）**：每本書書背的標籤，寫著「我有什麼」
- **V（value）**：書的內容
- 查詢單和每個標籤比對，越像分數越高，分數高的書就多讀一點

> Attention = 拿自己的 Q 去和每個 token 的 K 比對，再按比對結果混合大家的 V。

---
### 0.2 一步一步看：`the` 在看誰

句子 `Claude reads the prompt`，看第 3 個 token `the`（Section 1.3 實測輸出 ① ② 的第 3 列）：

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
### 0.3 兩個限制：不能偷看未來、越長越貴

**① 不能偷看未來**（causal mask，Section 2）

- 上面的 `the` 有 61% 來自**後面**的 `prompt`
- 但生成文字時，`prompt` 還沒寫出來，不可能看到
- 所以把未來 token 的分數改成 `-inf`，比例變 0：`the` 變成 Claude 0.18、reads 0.20、the 0.62、prompt 0（Section 2.3 實測）

> 每個 token 只看自己和前面的 token。

**② 越長越貴**（O(n²)，Section 4）

- n 個 token 兩兩比對，就是 n × n 個分數
- 實測一個 head：n 從 1024 加倍到 2048，分數矩陣從 4 MiB 變 16 MiB

> Context 長度加倍，attention 的成本約變 4 倍。

---
## 1. Q、K、V：每個 token 怎麼決定看誰

### 1.1 為什麼要注意

Context engineering 處理的「放什麼進 context」，最後都要經過 attention 才會影響輸出：模型每產生一個 token，都靠 attention 決定要從前面哪些 token 讀資訊。Context 越長、這一步越貴（Section 4），塞進去的東西也會互相搶權重（[04-long-context-quality.md](04-long-context-quality.md)）。

---
### 1.2 圖解：`the` 這個 token 在看誰

句子 `Claude reads the prompt`，看第 3 個 token `the` 的那一列（Section 1.3 輸出 ① ②，沒有 mask）：

```mermaid
flowchart LR
    Q["the 的 Q"] -->|"Q·K 除以 √4"| S["分數<br>Claude -0.49<br>reads -0.39<br>the 0.73<br>prompt 1.64"]
    S -->|"softmax"| W["權重（加總 = 1）<br>Claude 0.07<br>reads 0.08<br>the 0.24<br>prompt 0.61"]
    W -->|"對 V 加權平均"| O["the 的輸出<br>61% 來自 prompt"]
    classDef bad fill:#ffebee,stroke:#e53935
    class O bad
```

- Softmax 把分數差距放大：`prompt` 的分數 1.64 只比 `the` 的 0.73 高 0.91，權重卻是 0.61 vs 0.24。
- ⚠️ `the` 有 61% 的資訊來自**後面**的 `prompt`。生成文字時，`prompt` 根本還沒產生，這在推論時不可能發生，所以需要 causal mask（Section 2）。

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
- 4 個 token 就有 4 × 4 = 16 個分數：**每個 token 對每個 token** 都要算一次，這就是 Section 4 的 n²。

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

接著在句尾多接一個 token `carefully`（Section 2.3 輸出 ④）：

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

一個 head 只有一組權重分配。Multi-head 把 `d_model` 切成 h 份，每份有自己的 Q/K/V 投影，各自決定看誰，最後再接回來。不同 head 可以專門處理不同關係（例如前一個字、主詞、對應的括號）。對 context 成本的影響是：**每一層、每一個 head 都有一張 n × n 的權重矩陣**。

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

- **Tokenization 先決定 n**：`Claude` 在這個 tokenizer 被切成 `Cl` `aud` `e` 三個 token（`Ġ` 代表前導空白，見 [01-tokenization.md](01-tokenization.md) Section 1.1），所以 4 個字變成 6 × 6 的矩陣。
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

**推論**（依 Section 4.3 的公式與 Llama-3-8B 公開架構：32 層、32 個 query head）：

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
