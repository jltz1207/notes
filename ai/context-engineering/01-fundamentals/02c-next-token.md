---
title: 模型怎麼產生下一個 token（prefill、decode、LM head）
aliases: [next-token prediction, prefill, decode, autoregressive, LM head, logits]
tags: [context-engineering, transformer, inference]
created: 2026-10-26
related:
  - "[[02-attention]]"
  - "[[02b-qkv]]"
  - "[[03-kv-cache]]"
  - "[[02-latency]]"
---
# 模型怎麼產生下一個 token

> [!summary] TL;DR
> - **生成 = 不斷預測下一個 token**（autoregressive）：選出的 token 接回輸入，直到選出結束 token 或到 `max_new_tokens`。
> - **Prefill**：整段 prompt 一次平行跑完 30 層，產出兩樣東西：
>     - 30 層 × 6 個位置的 K、V（存進 KV cache）
>     - 第 1 個輸出 token `,`（SmolLM2-135M 實測，[03-kv-cache.md](03-kv-cache.md) <u>Section 1.3</u>）
> - **只看最後一個位置 h₅^(30) 就能選字**：因為「看其他位置」這件事，在 30 層的 attention 裡已經做完了。
> - **LM head** 是 576 → 49,152 的矩陣，SmolLM2 和 embedding 表共用（`tied=True`，實測）。h₅^(30) 和每一列做內積就是 logits，取最高分就是下一個 token。
> - **Decode**：每步只輸入 1 個 token。新 token 的 embedding 沒有前文，靠每一層讀 cache 收集回來；h₅^(30) 本身不傳下去，前後兩步只靠「選出的字」和 cache 連著。
> - **分工的效果**：有 cache 時 prompt 從 180 變 720 tokens，生成 64 個 token 只多 0.42 s（[03-kv-cache.md](03-kv-cache.md) <u>Section 1.4</u>）。

> [!info] 查證
> - 查證日期：2026-10-26。本篇**沒有新跑程式**，數字都引自同資料夾已實測的筆記：
>     - `Claude reads the prompt` 切成 6 個 token、下一個 token 是 `,`、cache 的 shape：[03-kv-cache.md](03-kv-cache.md) <u>Section 1.3</u>（Python 3.14.6、torch 2.14.1+cpu、transformers 5.20.1）。
>     - `hidden_size` 576、`vocab_size` 49,152、30 層、`lm_head` 的 shape 與 `tied=True`：[02-attention.md](02-attention.md) <u>Section 0.1</u>、<u>Section 5.3</u>。
> - 沒實測的部分逐項標 **推論** 或 **示意**。
> - 本篇的 mermaid 沒經 `mermaid.parse()` 驗證（環境沒有 node）。
> - KV cache 本身（為什麼能 cache、記憶體多大）見 [03-kv-cache.md](03-kv-cache.md)；本篇只講 cache 在 prefill / decode 裡怎麼被寫入和讀取。

---
## 0. 回答是怎麼產生的

### 0.1 模型怎麼「寫」出一整段回答？

把生成想成**文字接龍**：每次只接一個字，接完再看整串，決定下一個。

```text
第 1 步：Cl aud e reads the prompt              → ,
第 2 步：Cl aud e reads the prompt ,            → （下一個 token）
第 3 步：Cl aud e reads the prompt , ...        → ...
...直到選出結束 token，或到 max_new_tokens
```

- 第 1 步的 `,` 是 SmolLM2-135M 的實測（[03-kv-cache.md](03-kv-cache.md) <u>Section 1.3</u>）；之後的 token 沒有記錄。
- 這種「自己的輸出變成下一步的輸入」的生成方式叫 **autoregressive（自迴歸）**。

> 生成一整段回答 = 不斷預測下一個 token。

為什麼是這樣？因為模型**只學過這一件事**：預訓練（pretraining）的目標就是看前面的 token、猜下一個（<u>Section 1.5</u> 的 LM head 補充說明）。

- **回答問題 = 接著 prompt 寫下去**：聊天模型也一樣，只是 prompt 被包成對話格式，模型接下去寫的內容剛好就是回答。
- **什麼時候停**：選出結束 token（聊天模型是 end-of-turn token）就停，所以回答多長也是一步一步預測出來的。
- **選定的 token 不會收回**：第 3 步選錯了，後面只能接著錯的寫下去。

> 回答是一個 token 一個 token「接」出來的，不是先想好整段再輸出。

<br/>

> **兩個常見的例外說法（未查證）**：
>
> - **speculative decoding**：先用小模型猜好幾個 token，再讓大模型一次驗證。看起來一步產生多個 token，但每個仍是「給定前文，下一個是什麼」的判斷（引述，未查證）。
> - **模型有沒有在規劃整段**：有研究指出 hidden state 裡可能已帶有對後面內容的預期，但輸出機制仍是一次一個 token（**推論**，未查證）。

---
### 0.2 兩個階段：prefill 和 decode

接龍的第 1 步和之後的每一步，做的事不一樣：

```text
prefill：輸入 Cl aud e reads the prompt（6 個 token，一次餵完）
         → 30 層 × 6 個 token 的 K、V 寫進 cache
         → 選出第 1 個輸出 token：,
decode ：輸入 ,（1 個 token）→ 讀 cache → 自己的 K、V 寫回 cache → 選出下一個 token
         輸入下一個 token → ...（重複）
```

- **prefill**：整段 prompt 只算一次，結果是填好 cache、選出第 1 個 token（<u>Section 1</u>）。
- **decode**：之後每步只算 1 個新 token，靠 cache 拿到前文（<u>Section 2</u>）。

> Prefill 把 cache 填滿；decode 每步讀 cache、再往裡面加 1 個位置。

---
## 1. Prefill：一次讀完整段 prompt

### 1.1 一步一步看

prefill 把整段 prompt **一次全部**餵進模型：

- **只做一次**：不管之後生成多少 token，prompt 只在這裡算一次。
- **可以平行算**：prompt 的 6 個 token 都已知，不用等誰，6 個位置一起過 30 層。

```mermaid
flowchart LR
    E["6 個 token<br>Cl aud e reads the prompt"] --> L["30 層<br>每層 6 個位置都算 K、V"]
    L -->|"每層 6 個位置的 K、V"| C["KV cache<br>30 層 × 6 個位置"]
    L -->|"位置 0–4 的 h^(30)"| X["不拿來選字"]
    L ==>|"位置 5 的 h₅^(30)"| H["final RMSNorm → LM head"]
    H ==>|"argmax"| T["第 1 個輸出 token：,"]
    classDef good fill:#e8f5e9,stroke:#43a047
    class C,T good
```

- prefill 產出兩樣東西（綠色）：**cache**（<u>Section 1.2</u>）和**第 1 個 token**（<u>Section 1.4</u>、<u>Section 1.5</u>）。
- 位置 0–4 跑完 30 層的向量不拿來選字，但它們每一層的 K、V **都留在 cache**。

<br/>

> **符號 h₅^(30) 怎麼讀**：
>
> 寫法是 `h_位置^(層)`：h 是 hidden state，下標是位置（從 0 算），上標是跑完幾層。
>
> ```text
> 位置：  0     1     2     3       4     5
> token： Cl    aud   e     reads   the   prompt
>
> h₅^(0)   = prompt 的 embedding（還沒進第 0 層）
> h₃^(5)   = reads 跑完 5 層的結果
> h₅^(30)  = prompt 跑完 30 層的結果 → 拿去 LM head
> ```

---
### 1.2 存進 cache 的 K、V 是什麼

SmolLM2 有 30 層，每層都有自己的 attention，所以每層各存一份 K、V（`layers: 30`，[03-kv-cache.md](03-kv-cache.md) <u>Section 1.3</u>）：

- **每層的權重不同**：各有自己的 `W_K`、`W_V`。
- **每層的輸入不同**：第 l 層吃的是前一層的輸出 h^(l)，不是原始 embedding。

以位置 5（`prompt`）為例，第 l 層（l = 0…29）的計算順序：

```text
h₅^(0) = embedding("prompt")（查表得到的向量）

第 l 層：
  x         = RMSNorm(h₅^(l))          # 先 normalize
  K         = RoPE(x · W_K^l)          # 投影到 3 head × 64 維，再加位置旋轉 → 存進 cache
  V         = x · W_V^l                # V 不加 RoPE → 存進 cache
  h₅^(l+1)  = h₅^(l) + attention 輸出 + MLP 輸出   # 交給下一層
```

- 第 0 層 K 的 shape 是 `(1, 3, 6, 64)`：1 個 batch、3 個 KV head、6 個位置、每個 head 64 維（實測，[03-kv-cache.md](03-kv-cache.md) <u>Section 1.3</u>）。
- 計算順序依 transformers 的 Llama 實作整理（**推論**，沒有手算 K 和 `cache.layers[0].keys` 比對）。
    - 實際上 MLP 前還有一次 RMSNorm，執行順序見 [02-attention.md](02-attention.md) <u>Section 5.3</u>。

所以 cache 裡的 K 不是「`W_K` × lookup embedding」：

- **第 0 層**：`RoPE(RMSNorm(embedding) · W_K)`，最接近 lookup embedding，但多了 normalize 和位置旋轉。
- **第 1–29 層**：h^(l) 已經過前面幾層的 attention，所以第 5 層 `reads` 的 K 也帶有 `Cl aud e` 的資訊。

> 越深的層，K、V 越像「這個 token 在前文脈絡下的意思」，而不是「這個字本身」。

<br/>

> **V 和 softmax、residual 的關係**：
>
> V 是從 h^(l) 投影出來的：`V = RMSNorm(h^(l)) · W_V^l`。
> - h^(l) 是前一層的結果：前一層的輸入 + attention 輸出 + MLP 輸出。
> - 加進 h 的 attention 輸出，是「V 經 softmax 加權平均、再乘 `W_O`」的結果，不是 V 本身。
>
> 所以這一層的 V，間接帶著前面所有層 softmax 加權收集到的資訊（細節見 <u>Section 1.3</u>）。

---
### 1.3 h₅^(30) 怎麼收集前文

h₅^(30) 不是所有 embedding 的平均。它從 `prompt` 自己的 embedding 開始，每層**往上加**兩樣東西，加 30 輪：

```text
h₅^(0)  = embedding("prompt")                          ← 只有 prompt 自己
h₅^(1)  = h₅^(0)  + 第 0 層 attention 輸出 + 第 0 層 MLP 輸出
...
h₅^(30) = h₅^(29) + 第 29 層 attention 輸出 + 第 29 層 MLP 輸出   ← 帶著整句的資訊
```

這種一路往上疊、不覆蓋的結構叫 **residual stream**（玩具例子見 [02b-qkv.md](02b-qkv.md) <u>Section 5.6</u>）。

每一層的 attention 裡，位置 5 用自己的 Q 去對位置 0–5 的 K 打分數，再按權重收集它們的 V。這個「收集」和「所有 embedding 的平均」差在三點：

1. **加權平均，不是平均分配**
    - softmax 算出的權重每個 token 不同，每層、每個 head 也不同。
    - 例如（**示意**）：`prompt` 這格可能給 `reads` 0.4、給 `Cl` 只有 0.05。
2. **平均的是 V，不是 embedding**
    - 從第 1 層開始，V 是從混過前文的 hidden state 投影出來的（<u>Section 1.2</u>）。
    - 平均完還要乘 `W_O` 才加回去。
3. **只看自己和前面**：causal mask 讓位置 5 只能收集位置 0–5 的 V（[02-attention.md](02-attention.md) <u>Section 2</u>）。

MLP 則完全不是平均：只處理自己這一格，對向量做非線性加工。

> h₅^(30) = `prompt` 的 embedding + 30 次「加權收集前文」 + 30 次「加工」，是累加出來的，不是一次平均。

---
### 1.4 為什麼只看最後一個位置？

> 只看 h₅^(30) 就夠，因為**「看其他位置」這件事，在 30 層裡已經做完了**：h₅^(30) 不是只有 `prompt` 這個字，它已經把前面 5 個 token 的資訊收集進來了（<u>Section 1.3</u>）。

而其他位置不適合拿來選字。每個位置的 logits 都在預測「**它後面**的那個 token」：

| 位置 | 看得到的內容（causal mask） | 預測的是 |
| --- | --- | --- |
| 0 `Cl` | `Cl` | 下一個 token（答案已知：`aud`） |
| 1 `aud` | `Cl aud` | 下一個 token（答案已知：`e`） |
| … | … | … |
| 5 `prompt` | 全部 6 個 token | **第 7 個 token**：要生成的就是這個 |

- 前 5 個位置的預測對象已經在 prompt 裡，生成時用不到。
    - 訓練時才有用：6 個位置可以同時算 loss（**推論**）。
- 它們看到的也比較少：h₃^(30)（`reads`）只讀過 `Cl aud e reads`，沒看過 `the prompt`。

對應 [03-kv-cache.md](03-kv-cache.md) <u>Section 1.3</u> 的這行：

```python
nxt = out.logits[:, -1:].argmax(-1)   # next token: ","
```

- `out.logits` 的 shape 是 `(1, 6, 49152)`：6 個位置各有一排分數。
- `[:, -1:]` 只取最後一個位置。
- `argmax(-1)` 取分數最高的 token id → `,`。

> 前 5 個位置的 logits 沒用，但它們的 **K、V 有用**：這就是 prefill 存進 cache 的東西。

---
### 1.5 LM head：拿 h₅^(30) 和每個 token 打分數

LM head 是一個矩陣（實測，[02-attention.md](02-attention.md) <u>Section 5.3</u>）：

```text
lm_head: Linear(in_features=576, out_features=49152, bias=False)  tied=True
```

- **列數** = 詞表大小 49,152，每個 token 佔一列。
- **每一列** = 576 個數字，可以想成那個 token 的「特徵向量」。
- `tied=True`：LM head 和輸入端的 embedding 表是同一塊記憶體，所以「第 `,` 列」就是 `,` 在 embedding 表裡的那個向量。

打分數就是拿 h₅^(30)（先過 final RMSNorm）和**每一列**各做一次內積：

- 內積越大，代表 h₅^(30) 和那個 token 的方向越像，模型越想接這個字。
- 49,152 個分數合起來就是 **logits**。

縮小版例子（**示意**，數字是編的；假設只有 3 維、詞表 3 個 token）：

```text
h₅^(30) = [2, 0, 1]

LM head：
  ","    → [1, 0, 2]
  "and"  → [0, 3, 0]
  "."    → [1, 1, 0]

","   ：[2, 0, 1] · [1, 0, 2] = 2×1 + 0×0 + 1×2 = 4
"and" ：[2, 0, 1] · [0, 3, 0] = 2×0 + 0×3 + 1×0 = 0
"."   ：[2, 0, 1] · [1, 1, 0] = 2×1 + 0×1 + 1×0 = 2

logits = [4, 0, 2]  → 最高分是 ","
```

實際是 576 維 × 49,152 列，算法一樣。

> LM head = 拿 h₅^(30) 和每個 token 的特徵向量逐一做內積，最高分就是下一個 token。

<br/>

> **LM head 從哪裡來**：
>
> 它是模型權重的一部分，和 `W_K`、`W_V` 一樣是訓練學出來的，存在 checkpoint 裡。
> - 參數量 49,152 × 576 = 28,311,552，約 28.3M。
> - SmolLM2 因為 `tied=True`，這 28.3M 和 embedding 表共用，不另外存。
>
> 訓練時從隨機數字開始，靠 next-token loss 調整（**示意**）：
>
> ```text
> 訓練語料："... reads the prompt, then ..."
>   → 位置 prompt 的 h^(30) 和每一列做內積 → logits
>   → 正確答案是 ","，但 "," 的分數不夠高 → loss 大
>   → gradient descent：
>       把 "," 那一列往這個 h^(30) 的方向推（內積變大）
>       把其他錯誤 token 的列往反方向推
> ```
>
> - 看過大量語料後，每一列變成「哪種 hidden state 後面常接這個 token」的特徵向量。
> - 前面 30 層也同時學會把 h^(30) 算成容易和正確 token 對上的樣子，兩邊一起訓練。
>
> LM head 不是人設計的對照表，是 next-token loss 把 49,152 列一起推出來的。

<br/>

> **final RMSNorm 在做什麼**：
>
> 在內積之前，把 h₅^(30) 的大小縮放到穩定範圍。
> - 30 層 residual 一路相加後，數值可能變得很大或很小。
> - 先 normalize，分數才不會被向量的整體大小帶偏。

<br/>

> **為什麼不用先 softmax**：
>
> softmax 不改變大小順序，所以 greedy decoding 直接對 logits 取 argmax。
> - 要 sampling（設了 `temperature`、`top_p`）時才需要 softmax 轉成機率再抽，所以同一個 prompt 每次的回答可能不同。
> - [03-kv-cache.md](03-kv-cache.md) <u>Section 1.4</u> 用的是 `do_sample=False`，也就是 greedy。

---
### 1.6 為什麼 prefill 不只填 cache，還要選出一個 token？

因為 decode 第 1 步需要一個輸入：

```text
prefill：輸入 Cl aud e reads the prompt → 選出 ,
decode 第 1 步：輸入 ,  ← 這個 , 是 prefill 給的
```

- decode 每步都要「上一步選出的 token」當輸入（<u>Section 2.1</u>）；第 1 步之前沒有上一步，只能由 prefill 產生。
- 幾乎不用額外成本：prefill 本來就要讓 6 個位置跑完 30 層才能填 cache，h₅^(30) 已經算好，只差乘 LM head。

> Prefill 一定要算到 h₅^(30)，順便選出第 1 個 token，decode 才有東西可以接。

---
## 2. Decode：一次只產生一個 token

### 2.1 一步一步看

prefill 之後，每一步只輸入**上一步選出的 1 個 token**：

```text
decode 第 1 步：輸入 ,（位置 6）
  → 30 層：每層只算 , 的 Q、K、V
  → , 的 Q 對 cache 裡位置 0–5 的 K、V，加上自己的，做 attention
  → , 的 K、V 寫回 cache（cache 變 7 個位置）
  → 取最後一個位置的 logits → 選出第 2 個輸出 token
decode 第 2 步：輸入第 2 個輸出 token（位置 7）→ 同上，cache 變 8 個位置
...
重複，直到產生結束 token 或到 max_new_tokens
```

- **每步只算 1 個 token 的投影**：舊 token 的 K、V 直接讀 cache，不重算。
- **選字方式和 prefill 一樣**：取最後一個位置的 logits 過 LM head（<u>Section 1.5</u>）。
    - 差別是輸入只有 1 個 token，最後一個位置就是它自己。
    - [03-kv-cache.md](03-kv-cache.md) <u>Section 1.3</u> 的 `model(nxt, past_key_values=cache, ...).logits[:, -1]` 就是 decode 第 1 步。
- **只能一個一個來**：每一步要等上一步選出 token 才能開始，不能像 prefill 那樣平行。
- 第 2 個輸出 token 是什麼，[03-kv-cache.md](03-kv-cache.md) <u>Section 1.3</u> 沒有記錄，trace 裡不寫。

```mermaid
flowchart LR
    P["prefill 後的 cache<br>位置 0–5<br>Cl aud e reads the prompt"] -->|"decode 第 1 步：輸入 ,"| D1["cache 位置 0–6<br>多了 ,"]
    D1 -->|"decode 第 2 步：輸入第 2 個輸出 token"| D2["cache 位置 0–7"]
    D2 -->|"重複到結束 token 或 max_new_tokens"| E["生成結束"]
```

- cache 每一步多 1 個位置，**只增不改**：舊位置的 K、V 寫下後不再變（causal mask，[03-kv-cache.md](03-kv-cache.md) <u>Section 0.1</u>）。
- 但每步的 Q 要和**所有**舊 K 做內積：cache 越長，每步 decode 越慢（[03-kv-cache.md](03-kv-cache.md) <u>Section 1.2</u>）。

> Decode 每步讀整份 cache、算 1 個新 token、再往 cache 加 1 個位置。

---
### 2.2 新 token 的 embedding 沒有前文，語意從哪來？

`,`（位置 6）剛進來時，h₆^(0) = embedding(`,`)，**只代表逗號這個字**，沒有前文的語意。

前文的語意是在 decode 的 30 層裡，**透過 cache 補進來的**：

```text
h₆^(0) = embedding(",")                    ← 只有「逗號」，沒有前文

第 0 層：, 的 Q 對 cache 第 0 層位置 0–5 的 K，加上自己的 → 加權收集 V → 加回 h₆
第 1 層：, 的 Q 對 cache 第 1 層位置 0–5 的 K，加上自己的 → 再收集一次
...
第 29 層：再收集一次

h₆^(30)                                     ← 「接在 Claude reads the prompt 後面的逗號」
```

- cache 裡的 K、V 本身就帶前文語意：從第 1 層開始，它們是從混過前文的 hidden state 投影出來的（<u>Section 1.2</u>）。
- `,` 每過一層就從 cache 收集一次；跑完 30 層，h₆^(30) 和 prefill 的 h₅^(30) 一樣帶著整句的資訊（收集方式見 <u>Section 1.3</u>）。

> 新 token 的 embedding 沒有前文，但它在 30 層的 attention 裡讀 cache，前文就被收集進來了。

---
### 2.3 h₅^(30) 沒有直接傳給下一步

prefill 結束後，傳給 decode 的只有 token id `,`，h₅^(30) 這個 576 維向量本身被丟掉：

| 東西 | 留下來了嗎 |
| --- | --- |
| h₅^(30)（拿來選字的向量） | ❌ 選完字就丟掉 |
| 選出的 token `,` | ✅ 當作 decode 的輸入 |
| 位置 0–5 在 30 層的 K、V | ✅ 存在 cache |

- 前後兩步之間只靠兩條線連著：**選出的那個字**，和 **cache**。
- 位置 5 每層的 K、V 是從 h₅^(l) 投影出來的，所以 h₅ 的資訊有一部分透過 cache 間接留下（**推論**）。

> 下一步拿到的不是上一步的「想法」，而是它選出的字，加上整份 cache。

---
## 3. Prefill 和 decode 對照

| | prefill | decode |
| --- | --- | --- |
| 輸入 | 整段 prompt（例子：6 個 token） | 每步 1 個 token |
| 做幾次 | 1 次 | 每個輸出 token 1 次 |
| 能否平行 | 能，token 都已知 | 不能，要等上一步 |
| 對 cache 做什麼 | 從空寫到 6 個位置 | 讀全部，再加 1 個位置 |
| 選字 | 位置 5 的 logits → `,` | 自己那格的 logits |

這個分工就是 [03-kv-cache.md](03-kv-cache.md) <u>Section 1.4</u> 實測的原因：

- 有 cache 時 prompt 從 180 變 720 tokens，生成 64 個 token 只多 0.42 s。
- 因為 prompt 只在 prefill 算過一次，之後 64 步 decode 每步只算 1 個 token。

兩個階段在 API 上各自花多少時間（TTFT 對應 prefill），見 [02-latency.md](../02-api-cost-and-limits/02-latency.md)。
