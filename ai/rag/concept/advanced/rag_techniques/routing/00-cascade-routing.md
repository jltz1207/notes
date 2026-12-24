---
title: Cascade Routing（便宜的 router 先判斷，沒把握才往下傳）
aliases: [cascade routing, tiered routing, router cascade, fallback routing]
tags: [rag, routing, orchestration, cascade]
created: 2026-10-19
related: ["[[01-rule-based-routing]]", "[[02-semantic-routing]]", "[[ai/rag/concept/advanced/rag_techniques/routing/03-agentic-routing]]"]
---
# Cascade Routing

> [!summary] TL;DR
> - Cascade routing（串接式路由）把幾個成本不同的 router 排成一列：**① rule-based → ② semantic → ③ LLM**。每一層只對有把握的 query 下決定，沒把握就**棄權（abstain）**、交給下一層；最後一層一定要給答案。
> - 它解決的是「沒有一種 router 單獨夠用」：規則接不住改寫句，embedding 分不出 `INC-7731` 這種 ID，LLM 每次都要多等 100–500 ms（原筆記估，未實測）。
> - 實測 17 個 query：**① 規則決定 11 個、② semantic 決定 3 個、③ LLM 3 個**。只用 semantic（不先跑規則）的話，有 **8 個**要送去 LLM。
> - 實測延遲（① + ②，③ 用 stub）：cascade 平均 **2.30–2.58 ms / query**，只跑 semantic 是 **5.22–7.41 ms / query**（3 次執行的範圍）。
> - 實測的負面結果：**前面的層判錯，後面的層救不回來**。`COVID-19 leave policy` 在 ① 被誤判成 ID 送去 `SPARSE_ONLY`；semantic 對這句只有 0.301，本來會棄權交給 LLM，但 cascade 根本沒走到那裡。
> - 實測：把 ① ② 順序對調，這 17 個 query 的**路由結果完全一樣**，差別只在成本。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6、fastembed 0.9.0（`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`）、numpy 2.5.4，在拋棄式 venv 執行（Windows 筆電 CPU）。
> - ① 用 [01-rule-based-routing.md](01-rule-based-routing.md) <u>Section 3.1</u> 的 `rule_route`；② 用 [02-semantic-routing.md](02-semantic-routing.md) <u>Section 2.1</u> 的範例句與 multilingual model，threshold 0.75。
> - ③ LLM router **沒有實測**（沒有 API key），用 stub 代替，只記錄「走到這一層」。所以延遲數字只含 ① + ②。
> - 單次呼叫的毫秒數抖動很大（<u>Section 3.2</u> 有一句跑出 27.5 ms），比較延遲時看 <u>Section 3.3</u> 的平均值。

---
## 1. 概念

### 1.1 為什麼要串起來

三種 router 各自擅長的 query 不一樣，單獨用哪一種都有一塊接不住：

| Router | 擅長 | 單獨用會出事的例子（實測） | 延遲 |
| :-- | :-- | :-- | :-- |
| ① Rule-based | 精確 ID、固定問候語 | `如何重設密碼？`、`how do I reset my credentials?` 都沒命中，只能回「不知道」 | 約 0.85 µs |
| ② Semantic | 意思相同、用詞不同 | `INC-7731 root cause` 最高分是錯的 `FULL_PIPELINE`（0.446） | 約 3.2 ms |
| ③ LLM | 模糊、需要對話歷史 | 不會接不住，但**每個** query 都付延遲和 token | 100–500 ms（未實測） |

Cascade 的想法：讓每一層只處理自己擅長的，其他往下傳。大部分 query 在便宜的層就解決，只有真正難的才付 LLM 的成本。

---
### 1.2 圖解：17 個 query 各停在哪一層

數字和例子都是 <u>Section 3.2</u> 的實測：

```mermaid
flowchart TD
    Q["17 個 query"] --> R{"① Rule-based<br>約 0.85 µs"}
    R ==>|"決定 11 個：hi、你好、Thanks!<br>JIRA-4802、INC-7731、0x80070005<br>compare SSO vs LDAP login"| OUT1["SPARSE_ONLY / DIRECT_LLM / FULL_PIPELINE"]
    R -->|"棄權 6 個"| S{"② Semantic（multilingual）<br>threshold 0.75"}
    S ==>|"決定 3 個：<br>如何重設密碼？ 0.811<br>how do I reset my credentials? 0.836"| OUT2["HYBRID_SEARCH"]
    S -->|"棄權 3 個：<br>password 0.746（差 0.004）<br>checkout … Q4 than Q3? 0.509<br>weather in Tokyo? 0.191"| L["③ LLM router<br>未實測，stub"]
```

- 越往下，到達的 query 越少（17 → 6 → 3），而每一層的單價越高。
- `password` 只差 0.004 就會在 ② 被接走；threshold 就是兩層之間的閥門（<u>Section 4.2</u>）。

---
## 2. 設計原則

### 2.1 每一層都要能「棄權」

Cascade 成立的前提是每一層都能說「我不確定」。三層的棄權條件：

| 層 | 回傳決定 | 棄權條件 | code 裡的寫法 |
| :-- | :-- | :-- | :-- |
| ① Rule-based | 第一條命中的規則 | 四條規則都沒命中 | `return None` |
| ② Semantic | 最高分的路由 | 最高分低於 threshold | `best if score >= THRESHOLD else None` |
| ③ LLM | LLM 的分類 | **不能棄權** | structured output 驗證失敗時，退回預設 `HYBRID_SEARCH`（[03](03-agentic-routing.md) <u>Section 2.2</u>） |

只會「硬給答案」的 router（例如 semantic 拿掉 threshold、直接取最高分）放進 cascade 就會把後面的層架空。[02](02-semantic-routing.md) <u>Section 3.2</u> 的 bge-small 就是例子：拿掉 threshold，「如何重設密碼？」會被直接送進錯的 `FULL_PIPELINE`。

---
### 2.2 依成本排序，最便宜的放最前面

① 到 ② 單價差約 3,800 倍（0.85 µs → 3.2 ms），② 到 ③ 約 30–150 倍（③ 是原筆記估計）。把便宜的放前面，被它接走的 query 就完全不用付後面的成本。

<u>Section 3.4</u> 的實測顯示，這 17 個 query 對調 ① ② 順序，結果一樣，所以這裡的排序**主要是為了成本，不是為了準確度**。

---
### 2.3 最後一層一定要給答案

Cascade 的出口必須是「保證有輸出」的那一層。LLM router 本身也可能失敗（timeout、輸出格式不合法），所以它後面還要有一個寫死的 default route；選 `HYBRID_SEARCH` 而不是 `DIRECT_LLM`，因為多檢索一次只浪費延遲，跳過檢索則可能答錯（**推論**）。

---
### 2.4 記錄是哪一層做的決定

每個 request 都記下 `(route, layer, score)`，例如 `(HYBRID_SEARCH, ② semantic, 0.811)`。之後才查得出：

- ① 的誤判（像 `COVID-19`）是哪條規則造成的；
- ② 有多少 query 卡在 threshold 邊緣（像 `password` 0.746）；
- ③ 被呼叫的比例有沒有上升，要不要補範例句或規則（**推論**）。

---
## 3. 實測

### 3.1 code

`rule_route` 同 [01](01-rule-based-routing.md) <u>Section 3.1</u>；`ROUTES` 和 `emb` 同 [02](02-semantic-routing.md) <u>Section 2.1</u>（改用 multilingual model），`semantic_route` 改成多回傳最高分的路由和分數，方便記錄：

```python
m = TextEmbedding("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

def semantic_route(q, threshold=0.75):
    qv = emb([q])[0]
    scores = {r: float((v @ qv).max()) for r, v in route_vecs.items()}
    best = max(scores, key=scores.get)
    return (best if scores[best] >= threshold else None), best, scores[best]

# ③ LLM layer：沒有 API key，用 stub 代替，只記錄「走到這層」
def llm_route(q): return "LLM?"

def cascade(q):
    t0 = time.perf_counter()
    r = rule_route(q)
    if r: return r, "① rule", (time.perf_counter()-t0)*1000
    r, best, s = semantic_route(q)
    if r: return r, f"② semantic {s:.3f}", (time.perf_counter()-t0)*1000
    return llm_route(q), f"③ llm（semantic 最高 {best[:6]} {s:.3f}）", (time.perf_counter()-t0)*1000

def semantic_first(q):          # §3.4：① ② 對調
    r, best, s = semantic_route(q)
    if r: return r, f"② semantic {s:.3f}"
    r = rule_route(q)
    if r: return r, "① rule"
    return "LLM?", f"③ llm（{best[:6]} {s:.3f}）"

QS = ["hi", "JIRA-4802 status?", "what does ERR_404_AUTH mean", "Error 0x80070005 on install",
      "how do I reset my credentials?", "你好", "如何重設密碼？", "Thanks!",
      "hi, how do I reset my credentials?", "compare SSO vs LDAP login", "比較 Q3 和 Q4 的事故報告",
      "COVID-19 leave policy", "password", "INC-7731 root cause", "我比較想知道怎麼重設密碼",
      "why did checkout fail more often in Q4 than Q3?", "what's the weather in Tokyo?"]
emb(["warmup"])
counts = {}
for q in QS:
    route, layer, ms = cascade(q)
    counts[layer[:1]] = counts.get(layer[:1], 0) + 1
    print(f"{q!r:52} {route:14} {layer:34} {ms:7.3f} ms")
print("resolved per layer:", counts)
for q in QS:
    a = cascade(q); b = semantic_first(q)
    if a[0] != b[0]: print(f"{q!r:52} cascade={a[0]:14} semantic_first={b[0]:14} {b[1]}")

N = 30
t = time.perf_counter()
for _ in range(N):
    for q in QS: cascade(q)
c = (time.perf_counter()-t)/(N*len(QS))*1000
t = time.perf_counter()
for _ in range(N):
    for q in QS: semantic_route(q)
s = (time.perf_counter()-t)/(N*len(QS))*1000
print(f"avg cascade(①+②, ③ stub) {c:.2f} ms/query vs semantic-only {s:.2f} ms/query over {len(QS)} queries")
```

---
### 3.2 輸出

```text
=== cascade: rule -> semantic -> llm ===
'hi'                                                 DIRECT_LLM     ① rule                               0.287 ms
'JIRA-4802 status?'                                  SPARSE_ONLY    ① rule                               0.005 ms
'what does ERR_404_AUTH mean'                        SPARSE_ONLY    ① rule                               0.003 ms
'Error 0x80070005 on install'                        SPARSE_ONLY    ① rule                               0.001 ms
'how do I reset my credentials?'                     HYBRID_SEARCH  ② semantic 0.836                     4.635 ms
'你好'                                                 DIRECT_LLM     ① rule                               0.019 ms
'如何重設密碼？'                                            HYBRID_SEARCH  ② semantic 0.811                     3.735 ms
'Thanks!'                                            DIRECT_LLM     ① rule                               0.015 ms
'hi, how do I reset my credentials?'                 HYBRID_SEARCH  ② semantic 0.798                    27.521 ms
'compare SSO vs LDAP login'                          FULL_PIPELINE  ① rule                               0.021 ms
'比較 Q3 和 Q4 的事故報告'                                   FULL_PIPELINE  ① rule                               0.009 ms
'COVID-19 leave policy'                              SPARSE_ONLY    ① rule                               0.001 ms
'password'                                           LLM?           ③ llm（semantic 最高 HYBRID 0.746）      4.326 ms
'INC-7731 root cause'                                SPARSE_ONLY    ① rule                               0.007 ms
'我比較想知道怎麼重設密碼'                                       FULL_PIPELINE  ① rule                               0.015 ms
'why did checkout fail more often in Q4 than Q3?'    LLM?           ③ llm（semantic 最高 FULL_P 0.509）      4.059 ms
"what's the weather in Tokyo?"                       LLM?           ③ llm（semantic 最高 DIRECT 0.191）      5.527 ms
resolved per layer: {'①': 11, '②': 3, '③': 3}
=== semantic first (only rows that differ) ===
avg cascade(①+②, ③ stub) 2.58 ms/query vs semantic-only 5.33 ms/query over 17 queries
```

- `hi` 的 0.287 ms 是第一次呼叫 regex 的暖機成本；`hi, how do I reset…` 的 27.5 ms 是單次抖動，同類 query 都在 4–5 ms。
- 「semantic first」底下沒有任何一行，代表對調順序後沒有 query 的路由改變（<u>Section 3.4</u>）。

---
### 3.3 cascade vs 只用 semantic

另外只跑 ②（不先跑規則）的實測，同樣 17 個 query、threshold 0.75：

```text
'hi'                                                 DIRECT_LLM     DIRECT 1.000
'JIRA-4802 status?'                                  SPARSE_ONLY    SPARSE 1.000
'what does ERR_404_AUTH mean'                        SPARSE_ONLY    SPARSE 1.000
'Error 0x80070005 on install'                        SPARSE_ONLY    SPARSE 0.764
'how do I reset my credentials?'                     HYBRID_SEARCH  HYBRID 0.836
'你好'                                                 DIRECT_LLM     DIRECT 0.927
'如何重設密碼？'                                            HYBRID_SEARCH  HYBRID 0.811
'Thanks!'                                            LLM?           DIRECT 0.687
'hi, how do I reset my credentials?'                 HYBRID_SEARCH  HYBRID 0.798
'compare SSO vs LDAP login'                          LLM?           HYBRID 0.713
'比較 Q3 和 Q4 的事故報告'                                   FULL_PIPELINE  FULL_P 0.785
'COVID-19 leave policy'                              LLM?           SPARSE 0.301
'password'                                           LLM?           HYBRID 0.746
'INC-7731 root cause'                                LLM?           FULL_P 0.446
'我比較想知道怎麼重設密碼'                                       LLM?           HYBRID 0.702
'why did checkout fail more often in Q4 than Q3?'    LLM?           FULL_P 0.509
"what's the weather in Tokyo?"                       LLM?           DIRECT 0.191
reach LLM with semantic-only: 8 / 17
```

```mermaid
flowchart LR
    subgraph SO["只用 ② semantic"]
        A["17 個 query"] -->|"9 個過 0.75"| A2["直接分派"]
        A -->|"8 個棄權：Thanks! 0.687<br>compare SSO vs LDAP login 0.713<br>INC-7731 root cause 0.446 …"| A3["③ LLM × 8"]
    end
    subgraph CA["cascade ① → ②"]
        B["17 個 query"] -->|"① 接走 11 個"| B1["直接分派"]
        B -->|"6 個"| B2["② semantic"]
        B2 -->|"3 個過 0.75"| B1
        B2 -->|"3 個棄權"| B3["③ LLM × 3"]
    end
```

- 同樣 17 個 query：只用 semantic 時有 8 個要送 LLM，前面加上規則層後只剩 3 個。
- 規則層 ① 先接走 11 個，② 只需要處理剩下的 6 個。

| | 只用 semantic | cascade ① → ② | 差 |
| :-- | :-- | :-- | :-- |
| 送到 ③ LLM 的 query | 8 / 17 | 3 / 17 | **少 5 次 LLM 呼叫** |
| ① + ② 平均延遲（3 次執行） | 5.22–7.41 ms | 2.30–2.58 ms | 約一半以下 |

- 省下的 5 次是 `Thanks!`、`compare SSO vs LDAP login`、`INC-7731 root cause`、`COVID-19 leave policy`、`我比較想知道怎麼重設密碼`，全部是被 ① 接走的。
- 但其中 `COVID-19` 和「我比較想知道…」是 ① **判錯**的（見 <u>Section 4.1</u>）。省下的 LLM 呼叫有一部分是用準確度換的。
- `hi`、`JIRA-4802 status?`、`ERR_404_AUTH` 在只用 semantic 時拿到 1.000，因為它們**本身就是範例句**；這三句的分數不代表 semantic 的真實能力。

---
### 3.4 對調 ① ② 順序：結果相同

<u>Section 3.2</u> 的「semantic first」區塊是空的：17 個 query 不管先跑哪一層，最後的路由都一樣。原因是兩層棄權的範圍剛好互補：

- ① 誤判的兩句，② 本來就會棄權（`COVID-19` 0.301、「我比較想知道…」0.702），所以先跑 ② 之後還是落到 ①，得到同樣的錯誤答案。
- 先跑 ② 時，它有把握的 9 句（例如 `hi` 1.000、`Error 0x80070005 on install` 0.764、`比較 Q3 和 Q4 的事故報告` 0.785）給出的路由，和 ① 對同一句的判斷一致，或 ① 本來就棄權。

所以順序在這組資料上只影響成本：先跑 ② 的話，① 能接走的 11 個也要先付一次 embedding。這個結論只在這 17 句成立；如果某句兩層**都有把握但答案不同**，順序就會決定結果（**推論**，本組資料沒有出現這種句子）。

---
## 4. 限制

### 4.1 前面的層判錯，後面救不回來

```mermaid
flowchart LR
    C["COVID-19 leave policy"] -->|"① ID regex 命中 COVID-19"| W["SPARSE_ONLY ⚠️<br>結束，不會再往下走"]
    C -.->|"如果 ① 棄權：② 只有 0.301，也會棄權"| L["③ LLM<br>有機會判成 HYBRID_SEARCH（未實測）"]
```

- Cascade 沒有回頭機制：某一層下了決定，後面的層就看不到這個 query。
- 所以**越前面的層，規則要越保守**。① 寧可多棄權（多花 3 ms 給 ②），也不要誤判；誤判的代價是整個 request 走錯路。

> [!warning] 早停的錯誤不會留下痕跡
> `COVID-19 leave policy` 在 ① 用 0.001 ms 就「成功」路由了，沒有任何錯誤或低分訊號。不記錄 <u>Section 2.4</u> 的 `(route, layer, score)`，事後很難發現是哪一層、哪一條規則造成的（**推論**）。

---
### 4.2 Threshold 是兩層之間的閥門

② 的 threshold 決定多少 query 往 ③ 流：

- 拉高 → ② 更保守，送到 LLM 的變多，成本上升、誤判下降。
- 降低 → 反過來。`password` 0.746 只差 0.004，threshold 設 0.74 就會在 ② 被接到 `HYBRID_SEARCH`（**推論**，依實測分數計算，沒有重跑）。

Threshold 要跟著 embedding model 校準，同一個 0.75 在不同模型上意思不同，見 [02](02-semantic-routing.md) <u>Section 4</u>。

---
### 4.3 這份實測沒有涵蓋的

- ③ 是 stub，沒有量到 LLM 的真實延遲和判斷結果；「③ 判成什麼」都是未實測。
- 17 句是手寫的，比例（11 / 3 / 3）**不代表**真實流量的比例；真實流量裡問候語和 ID 查詢佔多少，決定 ① 能省下多少（**推論**）。
- 沒有測多輪對話：需要上一輪 context 的追問（「那第二個呢？」）① ② 都看不到，一定落到 ③。

---
## 5. 判斷流程：要串幾層

```mermaid
flowchart TD
    S["設計 router"] --> Q1{"有大量字面就能判斷的 query 嗎？<br>JIRA-4802、hi、0x80070005"}
    Q1 -->|"有"| R["加 ① rule-based<br>規則寫保守：COVID-19 這種誤判寧可棄權"]
    Q1 -->|"沒有"| Q2
    R --> Q2{"有很多改寫句嗎？<br>reset my credentials ≈ reset my password"}
    Q2 -->|"有"| SEM["加 ② semantic<br>用戶有中文 → multilingual model"]
    Q2 -->|"沒有"| Q3
    SEM --> Q3{"有需要對話歷史或很模糊的 query 嗎？<br>那第二個呢？"}
    Q3 -->|"有"| LLM["加 ③ LLM router"]
    Q3 -->|"沒有"| DEF["最後一層接寫死的 default<br>HYBRID_SEARCH"]
    LLM --> DEF
```

- 不是每個系統都要三層；但不管幾層，出口一定要接一個 default route（<u>Section 2.3</u>）。
- 只有 ③ 一層也是合法的 cascade，只是每個 query 都要付 LLM 的成本，就是 [03](03-agentic-routing.md) <u>Section 1.1</u> 列的缺點。
