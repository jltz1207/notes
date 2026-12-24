---
title: Semantic Routing（用 embedding 相似度決定 RAG 策略）
aliases: [semantic routing, embedding router, utterance routing, intent routing]
tags: [rag, routing, orchestration, embedding]
created: 2026-10-19
related: ["[[01-rule-based-routing]]", "[[ai/rag/concept/advanced/rag_techniques/routing/03-agentic-routing]]", "[[01-hyde]]"]
---
# Semantic Routing

> [!summary] TL;DR
> - 每個路由（`DIRECT_LLM` / `SPARSE_ONLY` / `HYBRID_SEARCH` / `FULL_PIPELINE`）先寫幾句**範例句（utterance）**，事先 embed 好；query 進來時 embed 一次，和每個路由的範例句算 cosine similarity，取最高分的路由，**低於 threshold 就交給 LLM router**。
> - 實測延遲約 **3.2 ms / query**（CPU，bge-small 和 multilingual MiniLM 都是），比 rule-based 的 0.85 µs 慢，但比 LLM router 的 100–500 ms（原筆記估，未實測）快 30–150 倍。
> - 它補的是 rule-based 接不住的「意思相同、用詞不同」：`how do I reset my credentials?` 沒有任何範例句含 `credentials`，仍以 **0.915** 對到 `HYBRID_SEARCH`（範例句是 `how do I reset my password?`）。
> - 實測：**英文模型 bge-small 不懂中文**。「如何重設密碼？」四個分數擠在 0.570–0.649，最高分還是錯的 `FULL_PIPELINE`；換成 multilingual MiniLM 後 `HYBRID_SEARCH` 0.811，其他都低於 0.27。
> - 實測：**threshold 不能跨模型沿用**。無關問題 `what's the weather in Tokyo?` 的最高分在 bge-small 是 0.527、在 multilingual 是 0.191，兩個模型的「底線」差很多。
> - 精確 ID（`INC-7731`）兩個模型都分不出來，要靠前面的 [rule-based](01-rule-based-routing.md) 層。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6、fastembed 0.9.0、numpy 2.5.4，在拋棄式 venv 執行（Windows 筆電 CPU）。
> - 兩個 embedding model：`BAAI/bge-small-en-v1.5`（英文，和 [query-transformation/01-hyde.md](../query-transformation/01-hyde.md) 同一個）、`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`（多語）。
> - 範例句是本篇手寫的 14 句；threshold `0.75` 是隨手選的起點，**不是**調出來的最佳值（<u>Section 4</u> 說明為什麼它在兩個模型上意義不同）。
> - 延遲是同一個 query 跑 50 次取平均，不含第一次載入模型的時間。
> - [`semantic-router`](https://github.com/aurelio-labs/semantic-router)（aurelio-labs）是把這套做法包成 library 的實作；本篇自己用 numpy 寫，**沒有實測**該 library。

---
## 1. 概念

### 1.1 為什麼需要

[Rule-based routing](01-rule-based-routing.md) 只看字面：allowlist 裡有 `hi` 不代表抓得到 `hello there`，keyword 寫了 `password` 也抓不到 `credentials`。另一頭的 [LLM router](03-agentic-routing.md) 什麼都懂，但每個 request 都要多等一次 LLM。

Semantic routing 介於兩者之間：判斷依據是「這句話和哪一組範例句意思最近」，成本只有一次 embedding 加幾次向量內積。

---
### 1.2 圖解 ①：ingestion 時，事先 embed 範例句

```mermaid
flowchart LR
    subgraph U["14 句手寫範例句"]
        D["DIRECT_LLM × 5<br>hi / hello there / who are you? …"]
        S["SPARSE_ONLY × 4<br>JIRA-4802 status? / look up SKU-1193 …"]
        H["HYBRID_SEARCH × 3<br>how do I reset my password? / explain how SSO login works …"]
        F["FULL_PIPELINE × 2<br>compare the Q3 and Q4 incident reports … / analyze which services had the most outages …"]
    end
    U -->|"embed 一次，L2 normalize"| V[("route_vecs<br>每個路由一個矩陣")]
```

- 這一步只在啟動時做一次；之後加路由 = 加範例句再 embed，不必改 code。

---
### 1.3 圖解 ②：query 時，對到最近的路由

用 bge-small 跑 `how do I reset my credentials?`，分數是 <u>Section 2.2</u> 的實測：

```mermaid
flowchart TD
    Q["how do I reset my credentials?"] -->|"embed（約 3.2 ms 含後續計算）"| QV["query 向量"]
    QV --> SC["每個路由取「和自己範例句的最高 cosine」<br>DIRECT 0.503 / SPARSE 0.629<br>HYBRID 0.915 / FULL 0.474"]
    SC --> T{"最高分 0.915 ≥ threshold 0.75？"}
    T ==>|"是"| H["HYBRID_SEARCH<br>（最像 how do I reset my password?）"]
    T -->|"否"| L["交給 LLM router"]
```

- 每個路由的分數是「max over 範例句」，不是平均；只要有一句很像就夠。
- `credentials` 和 `password` 字面完全不同，但 embedding 認為兩句意思接近，這正是規則做不到的。

---
## 2. 實測

### 2.1 code

```python
import sys, time
import numpy as np
from fastembed import TextEmbedding

ROUTES = {
    "DIRECT_LLM":    ["hi", "hello there", "thanks for the help", "who are you?", "what can you do?"],
    "SPARSE_ONLY":   ["JIRA-4802 status?", "what does ERR_404_AUTH mean", "look up SKU-1193", "error code 0x80070005"],
    "HYBRID_SEARCH": ["how do I reset my password?", "explain how SSO login works", "what is our refund policy?"],
    "FULL_PIPELINE": ["compare the Q3 and Q4 incident reports and summarize the root causes",
                      "analyze which services had the most outages and why"],
}
QUERIES = ["how do I reset my credentials?", "你好", "如何重設密碼？", "hi, how do I reset my credentials?",
           "INC-7731 root cause", "why did checkout fail more often in Q4 than Q3?", "what's the weather in Tokyo?"]

model_name = sys.argv[1]
THRESHOLD = float(sys.argv[2])
m = TextEmbedding(model_name)
def emb(xs):
    v = np.array(list(m.embed(xs)))
    return v / np.linalg.norm(v, axis=1, keepdims=True)

route_vecs = {r: emb(u) for r, u in ROUTES.items()}   # ingestion 時算一次

def semantic_route(q):
    qv = emb([q])[0]
    scores = {r: float((vecs @ qv).max()) for r, vecs in route_vecs.items()}
    best = max(scores, key=scores.get)
    return (best if scores[best] >= THRESHOLD else None), scores

print(model_name, "threshold", THRESHOLD)
for q in QUERIES:
    route, s = semantic_route(q)
    ss = "  ".join(f"{k[:6]}={v:.3f}" for k, v in s.items())
    print(f"{q!r:52} -> {route or 'LLM router':14} {ss}")

emb(["warmup"])
t = time.perf_counter()
for _ in range(50): semantic_route("how do I reset my credentials?")
print(f"avg {(time.perf_counter()-t)/50*1000:.1f} ms / query (CPU)")
```

- 向量先 L2 normalize，所以 `vecs @ qv`（矩陣乘向量）算出來的就是 cosine similarity。
- 執行：`python -X utf8 sem.py BAAI/bge-small-en-v1.5 0.75`，第二個參數是 threshold。

---
### 2.2 輸出：`BAAI/bge-small-en-v1.5`

```text
BAAI/bge-small-en-v1.5 threshold 0.75
'how do I reset my credentials?'                     -> HYBRID_SEARCH  DIRECT=0.503  SPARSE=0.629  HYBRID=0.915  FULL_P=0.474
'你好'                                                 -> LLM router     DIRECT=0.671  SPARSE=0.614  HYBRID=0.517  FULL_P=0.582
'如何重設密碼？'                                            -> LLM router     DIRECT=0.638  SPARSE=0.618  HYBRID=0.570  FULL_P=0.649
'hi, how do I reset my credentials?'                 -> HYBRID_SEARCH  DIRECT=0.523  SPARSE=0.616  HYBRID=0.908  FULL_P=0.473
'INC-7731 root cause'                                -> LLM router     DIRECT=0.505  SPARSE=0.611  HYBRID=0.513  FULL_P=0.674
'why did checkout fail more often in Q4 than Q3?'    -> FULL_PIPELINE  DIRECT=0.497  SPARSE=0.559  HYBRID=0.596  FULL_P=0.779
"what's the weather in Tokyo?"                       -> LLM router     DIRECT=0.527  SPARSE=0.483  HYBRID=0.417  FULL_P=0.470
avg 3.2 ms / query (CPU)
```

---
### 2.3 輸出：`paraphrase-multilingual-MiniLM-L12-v2`

```text
sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 threshold 0.75
'how do I reset my credentials?'                     -> HYBRID_SEARCH  DIRECT=0.136  SPARSE=0.268  HYBRID=0.836  FULL_P=0.009
'你好'                                                 -> DIRECT_LLM     DIRECT=0.927  SPARSE=0.224  HYBRID=0.153  FULL_P=0.063
'如何重設密碼？'                                            -> HYBRID_SEARCH  DIRECT=0.174  SPARSE=0.268  HYBRID=0.811  FULL_P=0.022
'hi, how do I reset my credentials?'                 -> HYBRID_SEARCH  DIRECT=0.275  SPARSE=0.297  HYBRID=0.798  FULL_P=0.014
'INC-7731 root cause'                                -> LLM router     DIRECT=0.238  SPARSE=0.431  HYBRID=0.233  FULL_P=0.446
'why did checkout fail more often in Q4 than Q3?'    -> LLM router     DIRECT=0.088  SPARSE=0.167  HYBRID=0.191  FULL_P=0.509
"what's the weather in Tokyo?"                       -> LLM router     DIRECT=0.191  SPARSE=0.129  HYBRID=0.067  FULL_P=0.027
avg 3.2 ms / query (CPU)
```

---
### 2.4 對照表

同一個 threshold 0.75，✅ = 路由合理、⚠️ = 不合理或靠 fallback 才沒出錯：

| Query | bge-small | multilingual | 說明 |
| :-- | :-- | :-- | :-- |
| `how do I reset my credentials?` | ✅ HYBRID 0.915 | ✅ HYBRID 0.836 | 改寫句兩個模型都抓得到 |
| `你好` | ⚠️ LLM router（最高 DIRECT 0.671） | ✅ DIRECT 0.927 | 見 <u>Section 3</u> |
| `如何重設密碼？` | ⚠️ LLM router（最高是錯的 FULL 0.649） | ✅ HYBRID 0.811 | 見 <u>Section 3</u> |
| `hi, how do I reset my credentials?` | ✅ HYBRID 0.908 | ✅ HYBRID 0.798 | 開頭的 `hi` 沒有把它拉去 DIRECT |
| `INC-7731 root cause` | ⚠️ LLM router（最高 FULL 0.674） | ⚠️ LLM router（最高 FULL 0.446） | 見 <u>Section 5.1</u> |
| `why did checkout fail more often in Q4 than Q3?` | ✅ FULL 0.779 | ⚠️ LLM router（FULL 0.509） | 見 <u>Section 4</u> |
| `what's the weather in Tokyo?` | ✅ LLM router 0.527 | ✅ LLM router 0.191 | 不屬於任何路由，fallback 正確 |

---
## 3. 中文：embedding model 決定一切

### 3.1 為什麼要注意

Router 的範例句是英文，query 是中文時，embedding model 必須把兩種語言放進同一個語意空間，「如何重設密碼？」才會靠近 `how do I reset my password?`。英文模型做不到這件事，而且**不會報錯**，只會給出一組看起來正常的分數。

---
### 3.2 圖解：同一句「如何重設密碼？」，兩個模型

```mermaid
flowchart LR
    Q["如何重設密碼？"]
    Q -->|"bge-small-en-v1.5"| B["DIRECT 0.638<br>SPARSE 0.618<br>HYBRID 0.570<br>FULL 0.649 ← 最高，但錯"]
    B -->|"0.649 低於 0.75"| BL["LLM router<br>⚠️ threshold 救回來的"]
    Q -->|"multilingual MiniLM"| M["DIRECT 0.174<br>SPARSE 0.268<br>HYBRID 0.811 ← 最高<br>FULL 0.022"]
    M ==>|"0.811 ≥ 0.75（差距 +0.543）"| MH["HYBRID_SEARCH ✅"]
```

- bge-small 的四個分數只差 0.079（0.570–0.649），代表它根本分不出這句屬於哪一類；正確答案 `HYBRID` 反而是**最低分**。
- 如果拿掉 threshold、直接取最高分，bge-small 會把這句送進 `FULL_PIPELINE`。threshold 在這裡是安全網，不是調校參數。
- multilingual 的最高分和第二名差 0.543，分得很開。

> [!warning] 範例句和 query 語言不同時，先確認 embedding model 是多語的
> 英文模型對中文 query 會給出「看起來合理」的 0.6 左右分數，沒有任何錯誤訊息。用戶有中文時，要嘛換 multilingual model，要嘛每個路由也寫中文範例句（**推論**；後者本篇沒有實測）。

---
## 4. Threshold 不能跨模型沿用

### 4.1 為什麼要注意

Threshold 決定「多像才算命中」。但不同 embedding model 的 cosine 分佈不同，同一個 0.75 在兩個模型上意思完全不一樣。

---
### 4.2 實測：兩個模型的「底線」

每個 query 裡，和它**無關**的路由拿到幾分（取自 <u>Section 2.2</u>、<u>Section 2.3</u>）：

| | bge-small | multilingual |
| :-- | :-- | :-- |
| `what's the weather in Tokyo?` 的最高分（完全無關） | 0.527 | 0.191 |
| `how do I reset my credentials?` 的非 HYBRID 分數 | 0.474–0.629 | 0.009–0.268 |
| 正確路由的分數（英文改寫句） | 0.915 | 0.836 |

- bge-small 對無關的句子也給 0.4–0.6，所以「有點像」和「無關」的距離很窄；multilingual 的無關分數接近 0。
- 結果是 `why did checkout fail more often in Q4 than Q3?`：bge-small 給 FULL 0.779 過關，multilingual 給 0.509 沒過。兩個模型的排名一樣（FULL 都是第一），差的只是絕對分數。

---
### 4.3 怎麼設定

- **每換一個 embedding model 就重新校準 threshold**。做法：拿一批已標好路由的真實 query（包含「不屬於任何路由」的），掃 threshold，看誤路由率和 fallback 率的取捨（**推論**；本篇只有 7 個 query，不足以校準）。
- 用 <u>Section 2.3</u> 的分數推算：multilingual 如果把 threshold 降到 0.5，checkout 那句（0.509）會進 `FULL_PIPELINE`，天氣（0.191）和 `INC-7731`（0.446）仍然 fallback（**推論**，依實測分數計算，沒有重跑）。
- Threshold 也可以每個路由各設一個；例如 `DIRECT_LLM` 設高一點，避免真問題被誤判成閒聊而跳過檢索（**推論**）。

---
## 5. 限制

### 5.1 精確 ID 分不出來

`INC-7731 root cause` 兩個模型都沒對到 `SPARSE_ONLY`（bge-small 0.611、multilingual 0.431），最高分反而是 `FULL_PIPELINE`，因為 `root cause` 和範例句 `summarize the root causes` 字面接近。Embedding 看的是語意，`INC-7731` 和 `JIRA-4802` 在它眼裡沒有「同樣是 ticket ID」的關係。

這句在 [01-rule-based-routing.md](01-rule-based-routing.md) <u>Section 3.2</u> 被 `ID_PATTERN` 以 0.85 µs 直接送去 `SPARSE_ONLY`。規則放前面主要是省下這一次 embedding：就算 semantic 先跑，0.446 也低於 threshold 會棄權、再落到規則，結果一樣（實測見 [00-cascade-routing.md](00-cascade-routing.md) <u>Section 3.4</u>）。

---
### 5.2 範例句的品質就是 router 的品質

- `FULL_PIPELINE` 只有 2 句範例，而且都含 `Q3 / Q4`、`root causes` 這類具體字眼；`INC-7731 root cause` 被拉向它就是範例句太窄的副作用（**推論**）。
- 加範例句的時機：看 fallback 到 LLM router 的 query log，把 LLM 判出來、而且判對的句子補進對應路由（**推論**）。

---
### 5.3 看不到對話歷史

和規則一樣，semantic router 只看當前這一句。「那第二個呢？」這種追問要靠上一輪才知道在問什麼，只能交給 [LLM router](03-agentic-routing.md)。

---
## 6. 圖解：三層 cascade，同一組 query 各停在哪

Cascade 的設計原則（每層要能棄權、依成本排序、最後一層一定給答案）和 17 個 query 的完整實測見 [00-cascade-routing.md](00-cascade-routing.md)；這裡只畫本篇幾句的位置。

把 [01](01-rule-based-routing.md) <u>Section 3.2</u> 的規則層和本篇 multilingual 的結果（threshold 0.75）接起來：

```mermaid
flowchart TD
    Q["User query"] --> R{"① Rule-based<br>約 0.85 µs"}
    R ==>|"INC-7731 root cause"| SP["SPARSE_ONLY"]
    R ==>|"你好"| DL["DIRECT_LLM"]
    R -->|"沒命中"| S{"② Semantic（multilingual）<br>約 3.2 ms"}
    S ==>|"如何重設密碼？ 0.811<br>how do I reset my credentials? 0.836"| HY["HYBRID_SEARCH"]
    S -->|"低於 0.75：<br>what's the weather in Tokyo? 0.191<br>why did checkout fail … 0.509"| L["③ LLM router<br>100–500 ms，未實測"]
```

- `INC-7731` 在 ① 就被攔下，不會走到 semantic 那層被誤判。
- ② 的 fallback 不一定是壞事：天氣那句本來就該讓 LLM 決定要不要直接回答。
- 延遲：① → ② 約多 3,800 倍（0.85 µs → 3.2 ms），② → ③ 約多 30–150 倍（③ 是原筆記估計）；能在越前面決定越好。
