---
title: Prompt Caching 機制（KV cache、Radix Trie、block 重用）
aliases: [prompt caching, KV cache, radix trie, radix tree, prefix caching, RadixAttention]
tags: [llm, prompt-caching, inference, kv-cache]
created: 2026-08-17
related:
  - "[[02-langchain-example]]"
  - "[[01-context-window-management]]"
  - "[[02-code-example]]"
---
# Prompt Caching 機制

> [!summary] TL;DR
> - Prompt caching 由 **LLM server** 執行，存的是 transformer attention 算出來的 **KV（Key-Value）tensor**，放在 GPU 記憶體（VRAM / HBM）。prefix 命中時，那些 token 的 Q/K/V 投影和 attention 都不必重算，只算新的 suffix。
> - **Radix trie** 是壓縮過的 prefix tree：只有一個 child 的節點會被合併成一條邊。Inference engine 用它（或 block hash）把「token ID 序列」對應到 GPU 上的 KV block。
> - 只有**完全一樣的 prefix** 才會命中：模擬實測中只改第 1 個 token，後面 31 個相同的 token 也全部 miss。
> - 以 16 tokens / block 為例：34 tokens 的 request 用 3 個 block，只有填滿的 2 個會被登記重用；第二個 request 重用 32 tokens、只配置 1 個新 block（**模擬實測**）。
> - 省下的是 prefill 的運算、TTFT（time to first token）和耗電。讀 cache 不是原筆記說的 O(1)：新 token 仍要對所有快取的 K/V 做 attention，讀取量和 prefix 長度成正比。
> - Cache 不一定「所有人共用」：開源 engine 在同一台 server 內共用；Claude API 依 workspace 隔離、不跨 organization（引自官方文件）。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4。
> - <u>Section 2.3</u> 的 radix trie 和 <u>Section 4</u> 的 block 重用是用 Python 寫的**模擬**（模仿 vLLM 的 automatic prefix caching 與 SGLang 的 RadixAttention 設計），驗證的是例子裡的數字和邏輯，不是真實 engine 的行為。沒有在 GPU inference server 上實測。
> - 商用 API（Claude、OpenAI）內部的實作沒有公開，「用 radix tree 管理 KV block」對它們而言是**推論**。Claude 的 TTL、隔離範圍、最低 token 數引自 Anthropic 官方 API 文件。

---
## 1. Prompt caching 是什麼

### 1.1 為什麼需要

把一份大文件連同問題送給 LLM 時，模型要先處理（prefill）文件的每一個 token 才能開始生成。Prompt caching 讓 provider 把這些 token 的計算結果暫存一段時間：模型只讀**一次**、存下狀態，之後重用，不必每問一次就重讀整份文件。

---
### 1.2 四個問題

| 問題 | 答案 |
| :-- | :-- |
| 誰做？ | LLM inference server |
| 存什麼？ | 模型的中間 attention 狀態，也就是 transformer 每一層算出的 KV tensor |
| 存哪裡？ | Inference server 的 GPU 記憶體（原筆記寫 RAM；部分 engine 也會把冷的 block 移到 CPU RAM / 磁碟，**未查證**各家做法） |
| 怎麼運作？ | 請求到達時，engine 對 token prefix 做 hash，比對 block pool / radix tree，把命中的 KV tensor 直接載入 attention 層，只對新的 suffix token 計算 |

---
## 2. Radix trie

### 2.1 定義

- 一種節省空間的樹狀資料結構，用來儲存和搜尋序列（字串、數字、token ID）。
- 是標準 **trie（prefix tree）** 的變體，關鍵差別：**只有一個 child 的節點會被合併（壓縮）成一條邊**。

---
### 2.2 例子 1：`cat`、`car`、`cart`

```mermaid
flowchart LR
    subgraph T["Standard trie：每個字元一個節點"]
        r1(("root")) --> c1["c"] --> a1["a"]
        a1 --> t1["t ✓"]
        a1 --> r2["r ✓"] --> t2["t ✓"]
    end
    subgraph R["Radix trie：不分岔的鏈合併成一條邊"]
        r3(("root")) -->|"ca"| n1(("·"))
        n1 -->|"t"| e1["cat ✓"]
        n1 -->|"r"| e2["car ✓"]
        e2 -->|"t"| e3["cart ✓"]
    end
```

✓ 代表「到這裡是一個完整的詞」。

---
### 2.3 模擬實測

```python
def insert(node, w):
    for edge in list(node):
        p = 0
        while p < min(len(edge), len(w)) and edge[p] == w[p]:
            p += 1
        if p == 0:
            continue
        if p < len(edge):                          # 共同前綴比邊短 → 拆邊
            child = node.pop(edge); node[edge[:p]] = {edge[p:]: child}
            if p == len(w):
                node[edge[:p]]["$"] = {}; return
            edge = edge[:p]
        if p == len(w):
            node[edge]["$"] = {}; return
        return insert(node[edge], w[p:])
    node[w] = {"$": {}}                            # "$" 標記詞尾

def show(node, d=0):
    for e, c in node.items():
        if e != "$":
            print("  " * d + repr(e) + (" (word end)" if "$" in c else "")); show(c, d + 1)

root = {}
for w in ["cat", "car", "cart"]:
    insert(root, w)
show(root)
```

```text
'ca'
  't' (word end)
  'r' (word end)
    't' (word end)
```

> [!note] 和原筆記的差異
> 原筆記寫 `"r" → "t"`「或合併成 `"rt"`」。實測不能合併：`car` 本身是一個詞，`r` 節點必須存在來標記詞尾。只有在 `car` 不是詞的情況下，`r` 才只有一個 child 而可以和 `t` 合併成 `rt`。

---
### 2.4 例子 2：token ID

三個 prompt：

- P1：`System: You are an AI assistant. User: Explain AI.` → `[101, 400, 500, 200, 888]`
- P2：`System: You are an AI assistant. User: Explain ML.` → `[101, 400, 500, 200, 999]`
- P3：`System: You are an AI agent. User: Write code.` → `[101, 400, 600, 300, 777]`

```mermaid
flowchart TD
    ROOT(("ROOT")) -->|"[101, 400]<br>System: You are an AI"| A["Node A<br>P1、P2、P3 共用"]
    A -->|"[500, 200]<br>assistant. User: Explain"| B["Node B<br>P1、P2 共用"]
    A -->|"[600, 300, 777]<br>agent. User: Write code."| D["Node D<br>只屬於 P3"]
    B -->|"[888]<br>AI."| C["Node C<br>只屬於 P1"]
    B -->|"[999]<br>ML."| E["Node E<br>只屬於 P2"]
```

用 <u>Section 2.3</u> 的 `insert` / `show` 直接插入 token ID tuple（**模擬實測**）：

```python
root = {}
for p in [(101, 400, 500, 200, 888), (101, 400, 500, 200, 999), (101, 400, 600, 300, 777)]:
    insert(root, p)
show(root)
```

```text
(101, 400)
  (500, 200)
    (888,) (word end)
    (999,) (word end)
  (600, 300, 777) (word end)
```

- P1、P2 共用 `[101, 400, 500, 200]`，只存一次；P3 只和它們共用 `[101, 400]`。
- 和原筆記的差異：原筆記把 `[500]` 單獨畫成一條邊、`200` 重複畫在 C、E 兩條邊上。實測 `500` 後面只有一個 child `200`，兩者會合併成 `[500, 200]` 一條邊。
- 原筆記在每個節點標了 GPU block 編號，這裡拿掉：實際 engine 是用固定大小的 block（<u>Section 3</u>）存 KV，不是一個節點一個 block。

---
## 3. Inference server 的記憶體配置

### 3.1 圖解

<u>Section 4</u> 的 Request 1 跑完之後，記憶體裡長這樣：

```mermaid
flowchart TB
    subgraph VRAM["GPU VRAM（Request 1 跑完後）"]
        subgraph POOL["1. Paged KV memory pool（實體 CUDA tensor）"]
            B0["Block 0<br>token 0–15 的 KV<br>system prompt 前半"]
            B1["Block 1<br>token 16–31 的 KV<br>system prompt 後半"]
            B2["Block 2<br>token 32–33 的 KV<br>What is AI?（沒填滿）"]
        end
        subgraph IDX["2. Hash index（token → block 對應表）"]
            H0["hash(token 0–15)"]
            H1["hash(Block 0 的 hash + token 16–31)"]
        end
    end
    H0 -.->|"指向"| B0
    H1 -.->|"指向"| B1
```

- Block 2 沒填滿，**沒有登記進索引**，下一個 request 找不到它。
- H1 的 hash 包含 Block 0 的 hash，所以「前面任何一個 token 不同」就會連帶對不上（<u>Section 4</u> 的 Request 3）。

- Server 把 GPU 記憶體切成**固定大小的 block**（例如每 block 16 tokens）。
- 索引存的不是原始文字，而是**數字 token ID** 對應到實體 GPU 記憶體位址。

---
## 4. 模擬實測：兩個 request 的 block 重用

### 4.1 情境

- Request 1：32 tokens 的 system prompt + 2 tokens 的 user query（「What is AI?」），共 34 tokens。
- Request 2：**完全相同**的 32 tokens system prompt + 新的 2 tokens query（「What is ML?」）。
- Request 3（本篇加的對照組）：只把 system prompt 的**第 1 個 token** 換掉。

---
### 4.2 code

```python
BLOCK = 16
cache: dict[int, int] = {}     # block hash -> 實體 block id
next_block = 0

def run(tokens: list[int], name: str):
    global next_block
    hits, allocated, parent = 0, [], None
    for i in range(0, len(tokens), BLOCK):
        chunk = tuple(tokens[i:i + BLOCK])
        full = len(chunk) == BLOCK
        h = hash((parent, chunk))       # 雜湊鏈：等於對「整段 prefix」做 hash
        if full and h in cache:
            hits += len(chunk); blk = cache[h]; status = "HIT"
        else:
            blk = next_block; next_block += 1; allocated.append(blk); status = "MISS"
            if full:
                cache[h] = blk          # 只有填滿的 block 會被登記成可重用
        print(f"  {name} tokens[{i}..{i+len(chunk)-1}] -> block #{blk} {status}{'' if full else ' (partial, not cached)'}")
        parent = h
    print(f"  {name}: {hits}/{len(tokens)} prefix tokens reused, new blocks={allocated}")

system = list(range(1000, 1032))          # 32-token system prompt
run(system + [7, 8], "req1")              # "What is AI?"
run(system + [7, 9], "req2")              # "What is ML?"
run([1] + system[1:] + [7, 9], "req3")    # 只改第一個 token
```

---
### 4.3 輸出

```text
  req1 tokens[0..15] -> block #0 MISS
  req1 tokens[16..31] -> block #1 MISS
  req1 tokens[32..33] -> block #2 MISS (partial, not cached)
  req1: 0/34 prefix tokens reused, new blocks=[0, 1, 2]
  req2 tokens[0..15] -> block #0 HIT
  req2 tokens[16..31] -> block #1 HIT
  req2 tokens[32..33] -> block #3 MISS (partial, not cached)
  req2: 32/34 prefix tokens reused, new blocks=[3]
  req3 tokens[0..15] -> block #4 MISS
  req3 tokens[16..31] -> block #5 MISS
  req3 tokens[32..33] -> block #6 MISS (partial, not cached)
  req3: 0/34 prefix tokens reused, new blocks=[4, 5, 6]
```

---
### 4.4 怎麼讀

```mermaid
flowchart LR
    subgraph R1["req1：system + What is AI?"]
        r1a["token 0–15"]
        r1b["token 16–31"]
        r1c["token 32–33"]
    end
    subgraph R2["req2：system + What is ML?"]
        r2a["token 0–15"]
        r2b["token 16–31"]
        r2c["token 32–33"]
    end
    subgraph R3["req3：只改第 1 個 token"]
        r3a["token 0–15"]
        r3b["token 16–31"]
        r3c["token 32–33"]
    end
    r1a -->|"MISS，新配置"| K0[("block 0<br>登記")]
    r1b -->|"MISS，新配置"| K1[("block 1<br>登記")]
    r1c -->|"MISS，沒填滿"| K2[("block 2<br>不登記")]
    r2a ==>|"HIT"| K0
    r2b ==>|"HIT"| K1
    r2c -->|"MISS，沒填滿"| K3[("block 3<br>不登記")]
    r3a -->|"MISS，hash 不同"| K4[("block 4")]
    r3b -->|"MISS，hash 不同"| K5[("block 5")]
    r3c -->|"MISS"| K6[("block 6")]
```

粗箭頭（`==>`）是 cache hit。整張圖只有 req2 的前兩段命中。

- **Request 1**：tree 是空的，全部 miss，配置 3 個 block。只有填滿的 block 0、1 被登記（原筆記這一節的圖把 Request 2 的狀態畫進 Request 1，而且把 token 16–31 標成 user query，和「32 tokens system prompt」矛盾；這裡已修正）。
- **Request 2**：重用 32 tokens，只配置 1 個新 block。
- **Request 3**：只改第 1 個 token，後面 31 個 token 完全相同也**全部 miss**。因為每個 block 的 hash 包含前面所有 block，KV 值本身也依賴前面所有 token。這就是為什麼 system prompt 裡放時間戳、request ID 會讓 cache 全部失效。

---
## 5. 細節

### 5.1 System prompt 需要幾個 block

```text
Blocks required = ⌈ system prompt tokens / 16 ⌉
```

這是**無條件進位**（ceiling），不是原筆記說的整數除法。例：2,500 tokens → ⌈156.25⌉ = 157 個 block（實測）。最後一個 block 沒填滿時，依 <u>Section 4</u> 的規則不會被重用。block 依 context 順序排列。

---
### 5.2 誰共用 cache

- 開源 engine（SGLang、vLLM）：同一台 server 上的所有 request 共用同一個 radix tree / block pool。
- Claude API：cache 依 **workspace** 隔離，從不跨 organization 共用（Amazon Bedrock、Google Cloud 上依 organization）。同一個 prompt 分散在不同 workspace，會各自寫入、各自讀取。

---
### 5.3 Cache 能存多久

取決於 inference server 的 **eviction policy** 和流量：

- **LRU（Least Recently Used）**：記憶體不夠時先淘汰最久沒用的 block。
- **TTL（Time-To-Live）**：固定存活時間。Claude API 預設 5 分鐘、可選 1 小時，每次 cache read 會重設計時（引自官方文件）。

---
### 5.4 省下了什麼

1. **運算（GPU FLOPs）**：prefill 時，對 *N* 個 prompt token 計算 attention 的成本隨 *N²* 成長（每層還有和 *N* 成正比的 Q/K/V 投影與 MLP）。命中時直接載入快取的 KV tensor，跳過這些 token 的投影和矩陣乘法。

   > [!note] 和原筆記的差異
   > 原筆記寫「改為 O(1) 記憶體讀取」。這不正確：快取的 K/V 要整段讀進來，新 token 的 attention 仍要和所有快取 token 計算，讀取量和 prefix 長度 *N* 成正比。省下的是重算 prefix 的部分，不是把成本變成常數（依 transformer attention 結構**推論**）。

2. **TTFT 延遲**：prefill 延遲隨 prompt 長度大幅增加。跳過長 system prompt、tool schema、檢索文件的 prefill，可以把 TTFT 從秒級降到毫秒級（原筆記的說法，未實測）。
3. **耗電**：Tensor Core 上的矩陣乘法很耗電；從 HBM 讀快取 tensor 每個 token 的耗能比重算 self-attention 低（原筆記的說法，未實測）。

---
## 6. 為什麼 cache hit 很常發生

### 6.1 三種典型情境

每個情境的 prompt 拆成「命中的 prefix」和「要新算的部分」：

```mermaid
flowchart LR
    subgraph S1["① 固定 system prompt：第 2 個使用者"]
        A1["2,500 tokens 規則 / tools / persona<br>✅ 第 1 個使用者已算過"] --> A2["15 tokens user message<br>新算"]
    end
    subgraph S2["② 多輪對話：Turn 3"]
        B1["System + Q1 + A1 + Q2<br>✅ Turn 2 的 prompt 已算過"] --> B2["A2 + Q3<br>新算"]
    end
    subgraph S3["③ 文件 QA：User B"]
        C1["PDF context 10,000 tokens<br>✅ User A 已算過"] --> C2["Summarize Section 4.<br>新算"]
    end
```

- ② 的 A2 是 Turn 2 的輸出，engine 會不會把生成的 token 也留在 cache 裡，依實作而定（**未查證**）；這裡保守地算成新算。

1. **長且固定的 system prompt 和 tool 定義**：coding agent、客服 bot、文件分析器會在每個 request 前面附上大量指令、格式規則和 tool schema。例如 `[2,500 tokens 的規則 / tools / persona] + [15 tokens 的 user message]`：10,000 個不同使用者問完全不同的問題，前 2,500 tokens 仍然完全一樣。除了第一個 request，其他都會命中這段 prefix（原筆記寫「99% cache hit」；在 TTL 內持續有流量、且在同一個 cache 範圍內時，命中率趨近 9,999 / 10,000，**推論**）。
2. **多輪對話**：每一輪都重送完整歷史。
   - Turn 1：`[System] + [Q1] + [A1]` → 計算並快取
   - Turn 2：`[System] + [Q1] + [A1] + [Q2]` → 命中 Turn 1 的部分
   - Turn 3：`... + [A2] + [Q3]` → 命中 Turn 1–2 的部分

   只有最新的訊息需要 GPU 計算。
3. **RAG 與大型文件 QA**：把文件釘在 prompt 開頭：
   - User A：`[PDF context: 10,000 tokens] + ["What is the policy?"]`
   - User B：`[PDF context: 10,000 tokens] + ["Summarize Section 4."]`

   文件 prefix 完全一樣，User B 直接命中整份文件。注意：一般 RAG 每次撈到的 chunk 不同，**檢索 context 本身通常不會命中**；能命中的是放在它前面的固定部分（**推論**，依 <u>Section 4</u> 的 prefix 規則）。

---
## Self-Test

1. Prompt caching 存的是什麼？由誰執行？
2. Radix trie 和一般 trie 差在哪裡？為什麼 `cat / car / cart` 裡的 `r` 和 `t` 不能合併？
3. 34 tokens 的 request、block 大小 16：用幾個 block？幾個會被登記重用？
4. 只改 system prompt 的第一個 token，為什麼整段都 miss？
5. 原筆記說讀 cache 是 O(1)，錯在哪裡？
6. 一般 RAG 的「檢索 context」為什麼通常不會被快取命中？

<details>
<summary>答案</summary>

1. Transformer 各層的 KV tensor；由 LLM inference server 執行。
2. Radix trie 把只有一個 child 的節點鏈合併成一條邊。`car` 本身是一個詞，`r` 節點要標記詞尾，所以不能和 `t` 合併。
3. ⌈34/16⌉ = 3 個 block；只有填滿的 2 個（token 0–15、16–31）會被登記。
4. 每個 block 的 hash 包含前面所有 block（KV 值也依賴前面所有 token），第一個 block 不同，後面的 hash 全都不同。
5. 快取的 K/V 要整段讀進來，新 token 仍要對所有快取 token 做 attention，讀取量和 prefix 長度成正比；省下的是重算 prefix 的運算。
6. 每次撈到的 chunk 不同，prefix 從 chunk 開始就不一樣；只有放在它前面的固定部分（system prompt、tool schema）會命中。

</details>
