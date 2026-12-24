---
title: Latency 組成（prefill / TTFT 與 decode、前綴重用）
aliases: [latency, TTFT, time to first token, prefill, decode, 首字延遲]
tags: [context-engineering, latency, inference, ollama, prompt-caching]
created: 2026-10-19
related:
  - "[[02-attention]]"
  - "[[03-kv-cache]]"
  - "[[01-token-counting]]"
  - "[[01-radix-tries-and-caching]]"
  - "[[05-misc-concepts]]"
---
# Latency 組成

> [!summary] TL;DR
> - **回應時間 = TTFT + 輸出 token 數 × 每個 token 的 decode 時間**。TTFT（Time To First Token）幾乎全花在 **prefill**：把整段 prompt 算過一次、建好 KV cache。
> - **Prompt 越長，TTFT 增加得比長度還快**。實測 `qwen2.5:1.5b`（CPU）：582 tokens 的 TTFT 2.05 s → 15,476 tokens 128.67 s。Prompt 長 26.6 倍，TTFT 慢 62.8 倍；prefill 速度從 312 降到 121 tok/s。
> - **Context 越長，decode 也越慢**：每個新 token 都要讀整份 KV cache。實測從 45.8 降到 16.9 tok/s。
> - **前綴重用是最大的槓桿**：同一個 7,783 tokens 的 prompt 第二次送出，TTFT 從 48.39 s 變 **0.27 s**；同一份文件換一個問題 0.52 s；但只在**最前面多加 1 個字元**，就完全不能重用（48.06 s）。這就是 prompt caching 的本機版本。
> - **輸出長度不影響 TTFT，只影響總時間**：2k-token prompt 下 TTFT 都約 9 s；輸出 16 tokens 花 0.40 s、64 tokens 花 1.69 s。
> - Claude API 的 TTFT 量的是第一個 `content_block_delta`；新模型預設開 thinking、而且不顯示 thinking 內容，看起來就像文字出來前有一段停頓（引自官方文件，未實測）。

> [!info] 查證
> - 查證日期：2026-10-19；Ollama 0.32.4 + `qwen2.5:1.5b`（Q4_K_M），**CPU only**，`num_ctx 20480`、`temperature 0`。Prompt 是程式產生的小鎮句子（同 [04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md)），用 streaming API 量時間。
> - 絕對秒數只代表這台 CPU。GPU server 會快一到兩個數量級；要看的是**比例與趨勢**。
> - TTFT 是 client 端 wall-clock（收到第一個非空 chunk）；prefill / decode 時間取自 Ollama 最後一個 chunk 的 `prompt_eval_duration` / `eval_duration`。
> - Claude streaming 的部分引自官方文件，未實測（沒有 API key）。
> - 已有筆記不重複：TTFT vs throughput 的定義見 [05-misc-concepts.md](../../rag/code/langchain/tokens-and-context/05-misc-concepts.md) <u>Section 4</u>；prompt caching 的機制與 LangChain 用法見 [rag_techniques/prompt-caching/](../../rag/concept/advanced/rag_techniques/prompt-caching/)。

---
## 0. 回應為什麼要等

### 0.1 一個 request 分成兩段

- **Prefill**：把整段 prompt 算過一次、建好 KV cache
- **Decode**：一次產生 1 個 token，直到結束
- **TTFT（Time To First Token）**：從送出到第一個 token 出現的時間，`幾乎都花在 prefill`

> Prompt 越長，prefill 越久；輸出越多，decode 越久。

---
### 0.2 一步一步看：一個 7,775 tokens 的 request

`qwen2.5:1.5b`，CPU（<u>Section 2.2</u> 實測 `L=8000` 那一筆）：

```text
t = 0 s       送出 prompt 7,775 tokens
              prefill 49.01 s：整段 prompt 算一次（159 tok/s）
t = 49.26 s   第一個 token 出現 ← TTFT
              decode 2.54 s：一次 1 個 token，共 64 個（25.2 tok/s）
t = 51.81 s   最後一個 token
```

- 51.81 s 裡有 49.01 s（95%）在 prefill。
- Prompt 長 2 倍，prefill 不只慢 2 倍：582 tokens 的 TTFT 2.05 s，15,476 tokens 是 128.67 s（長 26.6 倍、慢 62.8 倍）。

> Prompt 很長時，要變快就得處理 prompt，縮短輸出幫助不大。

---
### 0.3 相同的前綴不用重算：前綴重用

同一份 7,783 tokens 文件送 4 次（<u>Section 3.3</u> 實測）：

```text
① 第一次送                 TTFT 48.39 s   ← 整段 prefill
② 完全相同再送一次          TTFT  0.27 s   ← 整段 KV cache 重用
③ 文件相同，只換結尾的問題   TTFT  0.52 s   ← 只 prefill 新問題那段
④ 最前面多加 1 個字元 X     TTFT 48.06 s   ← 從第一個 token 就對不上，全部重算
```

- ④ 文件一個字都沒改，只因為**開頭**不同，就等於沒有 cache。
- 這就是 `prompt caching` 的本機版本。

> 前綴一樣才能重用：固定的內容放前面，易變的內容（時間戳、request ID、使用者問題）放最後。

---
## 1. Latency 由兩段組成

### 1.1 為什麼要注意

使用者感受到的「慢」有兩種：

1. 按下送出後畫面空白多久（TTFT）
2. 文字吐完要多久（總時間）

> Context engineering 主要影響第一種：塞進 prompt 的每個 token 都要在 prefill 算一次，而且 attention 讓成本隨長度超線性增加（[02-attention.md](../01-fundamentals/02-attention.md) <u>Section 4</u>）。輸出長度則主要影響第二種。

---
### 1.2 圖解：一個 7,775 tokens 的 request

<u>Section 2</u> 實測 `L=8000` 那一筆：

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Ollama qwen2.5:1.5b
    C->>S: t=0 s 送出 prompt 7,775 tokens
    Note over S: prefill 49.01 s（159 tok/s）<br>算出整段的 KV cache
    S-->>C: t=49.26 s 第一個 token（TTFT）
    Note over S: decode 64 tokens 2.54 s（25.2 tok/s）<br>每步 1 個 token
    S-->>C: t=51.81 s 最後一個 token
```

- 51.81 s 裡有 49.01 s（95%）花在 prefill。這個長度下，要變快就得處理 prompt，縮短輸出幫助不大。
- Prefill 一次處理整段 prompt；decode 每一步只產生 1 個 token，但要讀整份 KV cache（[03-kv-cache.md](../01-fundamentals/03-kv-cache.md) <u>Section 1.2</u>）。

---
## 2. 實測：prompt 長度 vs TTFT 與 decode

### 2.1 Code

```python
import json, time, uuid, urllib.request

def stream(prompt, num_predict):
    body = json.dumps({"model": "qwen2.5:1.5b", "prompt": prompt, "stream": True,
                       "options": {"temperature": 0, "seed": 0, "num_ctx": 20480,
                                   "num_predict": num_predict}}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body,
                                 {"Content-Type": "application/json"})
    t0 = time.perf_counter(); ttft = None
    with urllib.request.urlopen(req, timeout=1800) as r:
        for line in r:                                  # one JSON object per chunk
            ev = json.loads(line)
            if ttft is None and ev.get("response"):     # first non-empty text chunk
                ttft = time.perf_counter() - t0
            if ev.get("done"):
                last = ev                               # final chunk carries the stats
    return ttft, time.perf_counter() - t0, last

ASK = "\n\nList the names of the towns mentioned above, one per line, as many as you can."
stream("Hello", 4)                                      # warm-up: load the model once
for L in [500, 2000, 4000, 8000, 16000]:
    p = f"Request {uuid.uuid4()}.\n" + haystack(L, seed=L) + ASK   # unique first line -> no prefix reuse
    ttft, total, last = stream(p, 64)
```

- 每個 prompt 第一行放一個隨機 UUID，**故意讓每次的前綴都不同**，量到的才是「沒有重用」的 TTFT（原因見 <u>Section 3</u>）。
- 先送一個 `Hello` 暖機，讓模型載入時間不算進第一筆。

---
### 2.2 結果

```text
== ① prompt length vs TTFT and decode speed (64 output tokens, fresh prefix each time)
L=  500: TTFT   2.05s | prefill   582 tok in   1.87s (  312 tok/s) | decode  46 tok in  1.00s (45.8 tok/s) | total   3.06s
L= 2000: TTFT   9.52s | prefill  2004 tok in   9.32s (  215 tok/s) | decode  47 tok in  1.25s (37.6 tok/s) | total  10.77s
L= 4000: TTFT  21.14s | prefill  3929 tok in  20.91s (  188 tok/s) | decode  62 tok in  1.88s (33.0 tok/s) | total  23.03s
L= 8000: TTFT  49.26s | prefill  7775 tok in  49.01s (  159 tok/s) | decode  64 tok in  2.54s (25.2 tok/s) | total  51.81s
L=16000: TTFT 128.67s | prefill 15476 tok in 128.36s (  121 tok/s) | decode  15 tok in  0.89s (16.9 tok/s) | total 129.58s
```

```mermaid
xychart-beta
    title "TTFT vs prompt 長度（qwen2.5:1.5b，CPU）"
    x-axis "prompt tokens" ["582", "2004", "3929", "7775", "15476"]
    y-axis "TTFT（秒）" 0 --> 140
    line [2.05, 9.52, 21.14, 49.26, 128.67]
```

- 曲線往上彎：之後每次長度約加倍，TTFT 分別慢 2.2、2.3、2.6 倍，倍數越來越大，不是一條直線。
- x 軸是實際 prefill 的 token 數，間距不均等：第一段 582 → 2,004 長度變 3.4 倍、TTFT 慢 4.6 倍；其餘每段長度約 2 倍。

---
### 2.3 怎麼讀

| Prompt tokens | TTFT | Prefill 速度 | Decode 速度 |
| --: | --: | --: | --: |
| 582 | 2.05 s | 312 tok/s | 45.8 tok/s |
| 2,004 | 9.52 s | 215 tok/s | 37.6 tok/s |
| 3,929 | 21.14 s | 188 tok/s | 33.0 tok/s |
| 7,775 | 49.26 s | 159 tok/s | 25.2 tok/s |
| 15,476 | 128.67 s | 121 tok/s | 16.9 tok/s |

- **Prefill 速度一直下降**（312 → 121 tok/s）：越後面的 token 要對越多前面的 token 做 attention，平均每個 token 越貴。這就是 [02-attention.md](../01-fundamentals/02-attention.md) <u>Section 4</u> 的 O(n²) 在真模型上的樣子。
- **Decode 也變慢**（45.8 → 16.9 tok/s）：每產生一個 token，都要讀一次整份 KV cache，context 越長讀得越多。
- 輸出沒有每次都到 64 tokens：`eval_count` 46、47、15 是模型自己結束了。16k 那筆只有 15 tokens，decode 速度的樣本比較少，參考價值較低。

---
## 3. 前綴重用：TTFT 從 48 秒變 0.27 秒

### 3.1 為什麼要注意

Server 算完一個 prompt 後，KV cache 還留在記憶體裡。下一個 request 如果**開頭完全一樣**，那一段就不必重算，直接跳到新的部分。這就是 prompt caching。Claude、OpenAI 等 API 會在伺服器端做，本機 Ollama 也會。Context engineering 的含義是：**prompt 的排列順序會決定能不能重用**。

---
### 3.2 圖解：同一份 7,783 tokens 文件，四個 request

```mermaid
flowchart TD
    R1["① 新前綴<br>TTFT 48.39 s"]
    R1 -->|"完全相同的 prompt 再送一次"| R2["② TTFT 0.27 s<br>prefill 0.04 s"]
    R1 -->|"文件相同，只換結尾的問題"| R3["③ TTFT 0.52 s<br>只算新問題那段"]
    R1 -->|"⚠️ 最前面多加 1 個字元 X"| R4["④ TTFT 48.06 s<br>整段重算"]
    classDef good fill:#e8f5e9,stroke:#43a047
    classDef bad fill:#ffebee,stroke:#e53935
    class R2,R3 good
    class R4 bad
```

- ③ 是真實系統最常見的情況：system prompt 和文件固定，只有使用者問題在變，所以只算最後那一小段。
- ④ 文件內容一個字都沒改，只因為**開頭**多了一個字元，後面所有 token 都對不上，等於沒有 cache。

---
### 3.3 實測

```python
doc = f"Request {uuid.uuid4()}.\n" + haystack(8000, seed=42)
r1 = stream(doc + ASK, 32)                                            # ① new prefix
r2 = stream(doc + ASK, 32)                                            # ② identical prompt
r3 = stream(doc + "\n\nWhich town has the clock tower? Answer briefly.", 32)   # ③ same doc, new ask
r4 = stream("X" + doc + ASK, 32)                                      # ④ one char added at the top
```

```text
== ② prefix reuse at 8000 tokens
1st, new prefix          : TTFT  48.39s | prefill  7783 tok in  47.99s (  162 tok/s) | decode  32 tok in  1.28s (25.0 tok/s) | total  49.68s
2nd, identical prompt    : TTFT   0.27s | prefill  7783 tok in   0.04s (193597 tok/s) | decode  32 tok in  1.25s (25.6 tok/s) | total   1.53s
3rd, same doc, new ask   : TTFT   0.52s | prefill  7774 tok in   0.28s (27874 tok/s) | decode   8 tok in  0.29s (28.0 tok/s) | total   0.81s
4th, 1 char added at top : TTFT  48.06s | prefill  7784 tok in  47.77s (  163 tok/s) | decode  32 tok in  1.30s (24.5 tok/s) | total  49.38s
```

---
### 3.4 怎麼讀

- **`prompt_eval_count` 不會因為重用而變小**：② 仍然回報 7,783，要看 `prompt_eval_duration`（47.99 → 0.04 s）才看得出有重用。193,597 tok/s 不是真的算這麼快，而是用「沒重算的 token 數 ÷ 很短的時間」得到的假數字。
- **重用是嚴格的前綴比對**：④ 在開頭加了 `X`，token 序列從第一個位置就不同，KV cache 全部作廢（47.77 s，和 ① 一樣）。和 [01-radix-tries-and-caching.md](../../rag/concept/advanced/rag_techniques/prompt-caching/01-radix-tries-and-caching.md) 的模擬結論一致：只改第 1 個 token，後面全部 miss。
- **<u>Section 2</u> 的 UUID 就是一個反例**：我故意把 `Request <uuid>` 放在第一行來**阻止**重用。真實系統把時間戳、request ID 放在 system prompt 開頭，效果一模一樣：每個 request 都要整段重算（**推論**）。易變的內容要放在最後。
- Claude 的 prompt caching 也是前綴比對：前綴裡任何一個 byte 改變，之後的 cache 全部失效；渲染順序是 `tools` → `system` → `messages`（引自 Anthropic 官方 claude-api skill，未實測）。用法見 [02-langchain-example.md](../../rag/concept/advanced/rag_techniques/prompt-caching/02-langchain-example.md)，Claude Code 裡的失效條件見 [00-prompt-cache-invalidation.md](../../../claude-code/2_context-and-cost/00-prompt-cache-invalidation.md)。

---
### 3.5 限制

- 只測了「連續兩個 request」的重用。Ollama 能同時保留多少份 cache、多久會被清掉，這次沒有測（未實測）。
- Claude API 的 cache 有 TTL（預設 5 分鐘）和最低可快取長度；細節見 [01-radix-tries-and-caching.md](../../rag/concept/advanced/rag_techniques/prompt-caching/01-radix-tries-and-caching.md) <u>Section 5</u>（引自官方文件）。

---
## 4. 輸出長度

### 4.1 實測

2,004 tokens 左右的 prompt，每次都用新前綴，輸出上限 16 / 64 / 256：

```text
== ③ output length at 2000-token prompt
num_predict= 16: TTFT   8.99s | prefill  2021 tok in   8.69s (  233 tok/s) | decode  16 tok in  0.40s (40.0 tok/s) | total   9.40s
num_predict= 64: TTFT   9.60s | prefill  2023 tok in   9.38s (  216 tok/s) | decode  64 tok in  1.69s (37.9 tok/s) | total  11.30s
num_predict=256: TTFT   8.98s | prefill  2023 tok in   8.76s (  231 tok/s) | decode  61 tok in  1.59s (38.3 tok/s) | total  10.58s
```

- **TTFT 和輸出上限無關**（8.98–9.60 s）：prefill 只看輸入。
- **Decode 時間和輸出 token 數成正比**：16 tokens 0.40 s、64 tokens 1.69 s，約每 token 25 ms。照這個速度，1,000 tokens 的回答光 decode 就要約 26 s（**推論**）。
- `num_predict=256` 那次模型在第 61 個 token 就自己結束，所以總時間和 64 那次差不多。

---
### 4.2 細節

- **輸出 token 通常比輸入貴**：Claude Opus 5.5 是輸入 $4、輸出 $20 / 百萬 tokens（引自官方 claude-api skill 的價格表）。輸出又慢又貴，所以「要求精簡的回答」同時省時間和錢。
- **Thinking 也是輸出**：開了 thinking 的模型，在可見文字出現前會先生成 thinking tokens，這段時間算在使用者等待的時間裡，計價也算 output（引自官方文件，未實測）。

---
## 5. Claude API 的 TTFT

> 本節引自官方文件，未實測。

Streaming 回應的事件順序：

| 事件 | 什麼時候出現 | 和 latency 的關係 |
| :-- | :-- | :-- |
| `message_start` | 開頭一次，帶 message metadata | 連線建立、開始處理 |
| `content_block_start` | 每個 content block（text、tool_use、thinking）開始時 | |
| `content_block_delta` | 每一小段內容 | **第一個 text delta 的時間就是使用者看到的 TTFT** |
| `content_block_stop` | 一個 block 結束 | |
| `message_delta` | 接近結尾，帶 `stop_reason` 與 `usage` | 讀這裡的 usage 做 token 統計 |
| `message_stop` | 結尾一次 | 總時間 |

- **Thinking 造成的停頓**：Opus 5.5、Sonnet 5.5 等新模型預設開 adaptive thinking，而 thinking 的 `display` 預設是 `"omitted"`：thinking block 照樣串流，但文字是空的。畫面上看起來就是「很久都沒有字」。要讓使用者看到推理摘要，設 `thinking: {type: "adaptive", display: "summarized"}`。
- **Effort** 控制 thinking 的深度與整體 token 花費。調低 effort 會減少 thinking tokens，所以也會縮短 TTFT 與總時間（**推論**，依 thinking tokens 是在可見文字之前生成）。
- **Fast mode**（Opus 5 / 5.5 / 4.8、Claude API only）：同一個模型、每秒輸出 token 最多 2.5 倍，價格較高。
- **Prompt caching** 省下的就是 <u>Section 3</u> 的 prefill。

---
## 6. 判斷流程：回應太慢，先改哪裡

```mermaid
flowchart TD
    S["回應太慢"] --> Q1{"TTFT 佔總時間大部分？"}
    Q1 -->|"是：8k prompt 時 49.26 / 51.81 s"| Q2{"每次 request 的前綴都一樣？"}
    Q2 -->|"否：開頭有 timestamp 或 request ID"| F1["把易變內容移到最後<br>讓前綴可重用：48.39 → 0.27 s"]
    Q2 -->|"是，但還是慢"| F2["縮短 prompt<br>少放幾個 chunk、先 rerank<br>15,476 → 7,775 tokens：128.67 → 49.26 s"]
    Q1 -->|"否：TTFT 短、總時間長"| Q3{"輸出很長？"}
    Q3 -->|"是"| F3["要求精簡、調低 effort<br>約 25 ms / token"]
    Q3 -->|"否：decode 本身慢"| F4["context 太長拖慢 decode<br>45.8 → 16.9 tok/s"]
```

- 先看 TTFT 佔比，決定該改 prompt 還是改輸出。
- 箭頭上的數字都是本篇在 CPU 上的實測，用來看量級和比例；換成 GPU 或雲端 API，絕對值會差很多。
