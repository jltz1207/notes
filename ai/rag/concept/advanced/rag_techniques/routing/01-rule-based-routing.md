---
title: Rule-based Routing（用 deterministic 規則決定 RAG 策略）
aliases: [rule-based routing, regex routing, keyword routing, deterministic router]
tags: [rag, routing, orchestration, regex]
created: 2026-10-19
related: ["[[02-semantic-routing]]", "[[ai/rag/concept/advanced/rag_techniques/routing/03-agentic-routing]]", "[[01-cjk-basics]]"]
---
# Rule-based Routing

> [!summary] TL;DR
> - Router [cascade](00-cascade-routing.md) 的第一層：用 regex、allowlist、keyword 這類 deterministic 規則，把「一看就知道該走哪條路」的 query 直接分派，**沒命中才交給下一層**（[semantic routing](02-semantic-routing.md) 或 [LLM router](03-agentic-routing.md)）。
> - 實測成本：15 個 query 平均 **約 0.85 µs / query**；semantic routing 約 3.2 ms，LLM router 原筆記估 100–500 ms（未實測）。
> - 規則只該處理**字面訊號**：精確 ID（`JIRA-4802`、`0x80070005`）、固定的問候語、明確的比較關鍵字。靠「意思」判斷的交給下一層。
> - 實測：把舊的「`split()` 後少於 2 個詞 → `DIRECT_LLM`」換成**問候語 allowlist**，「如何重設密碼？」和英文單字 `password` 都不再被誤判成問候語。
> - 實測的負面結果：ID regex 把 `COVID-19 leave policy` 當成 ID；關鍵字「比較」把「我**比較**想知道怎麼重設密碼」送進 `FULL_PIPELINE`。規則錯了**不會報錯**，只會靜靜走錯路。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6，只用標準庫 `re`、`time`，在拋棄式 venv 執行。
> - <u>Section 3</u> 的輸出與延遲是實測（Windows 筆電 CPU，`time.perf_counter()` 跑 100,000 輪取平均）。
> - 四個策略名稱（`DIRECT_LLM` / `SPARSE_ONLY` / `HYBRID_SEARCH` / `FULL_PIPELINE`）沿用 [03-agentic-routing.md](03-agentic-routing.md) <u>Section 2.3</u> 的定義。
> - Regex 與 allowlist 內容是本篇自己設計的範例，不是某個 library 的預設值。

---
## 1. 這一層在決定什麼

### 1.1 為什麼要先跑規則

不是每個 query 都需要 LLM 才分得出來。`JIRA-4802 status?` 裡有精確 ID，該走 BM25（sparse）；`hi` 是問候語，根本不用檢索。這些 query 如果也送進 LLM router，每次都白付一次 LLM 呼叫的延遲和 token。

Routing 的三種做法差在「用什麼判斷」，成本差了好幾個數量級：

| 層 | 判斷依據 | 延遲 | 會錯在哪 | 筆記 |
| :-- | :-- | :-- | :-- | :-- |
| Rule-based | 字面：regex、allowlist、keyword | **約 0.85 µs**（實測） | 規則寫太寬或太窄，誤判時不報錯 | 本篇 |
| Semantic | Embedding 與範例句的 cosine similarity | **約 3.2 ms**（實測，CPU） | 模型不懂該語言、threshold 跨模型不能沿用 | [02-semantic-routing.md](02-semantic-routing.md) |
| LLM（agentic） | LLM 讀完 query（和對話歷史）後分類 | 100–500 ms+（原筆記估，未實測） | 輸出不確定、每個 request 花 token | [03-agentic-routing.md](03-agentic-routing.md) |

---
### 1.2 圖解：規則層在 cascade 裡的位置

Cascade routing（串接式路由）是把幾個 router 依成本排成一列、沒把握就往下傳的設計，完整說明與實測見 [00-cascade-routing.md](00-cascade-routing.md)。

邊上的 query 和結果都是 <u>Section 3.2</u> 的實測：

```mermaid
flowchart TD
    Q["User query"] --> R{"Rule-based（約 0.85 µs）"}
    R ==>|"JIRA-4802 status?<br>INC-7731 root cause"| SP["SPARSE_ONLY"]
    R ==>|"hi、Thanks!、你好"| DL["DIRECT_LLM<br>不檢索"]
    R ==>|"compare SSO vs LDAP login<br>比較 Q3 和 Q4 的事故報告"| FP["FULL_PIPELINE"]
    R -->|"沒命中：如何重設密碼？<br>how do I reset my credentials?"| N["下一層<br>semantic router（約 3.2 ms）<br>或 LLM router（未實測）"]
```

- 粗箭頭是規則直接決定、不必再付任何模型成本的路徑。
- 規則層的目標不是「分對所有 query」，而是「只對有把握的 query 下決定」，其他一律往下傳。

---
## 2. 規則設計

### 2.1 四條規則

依序檢查，第一條命中就回傳：

| 順序 | 規則 | 寫法 | 路由 | 例子 |
| :-- | :-- | :-- | :-- | :-- |
| ① | 空字串 | `not q.strip()` | `DIRECT_LLM` | `""` |
| ② | 含精確 ID | `ID_PATTERN.search(q)` | `SPARSE_ONLY` | `JIRA-4802`、`ERR_404_AUTH`、`0x80070005`、`SKU-1193` |
| ③ | 整句就是問候語 | 去掉結尾標點、轉小寫後 `in GREETINGS` | `DIRECT_LLM` | `hi`、`Thanks!`、`你好` |
| ④ | 含比較關鍵字 | `COMPARE.search(q)` | `FULL_PIPELINE` | `compare`、`vs`、`比較`、`差異` |
| — | 都沒命中 | `return None` | 下一層 | `如何重設密碼？` |

`ID_PATTERN` 各段的意思：

| 片段 | 抓什麼 | 例子 |
| :-- | :-- | :-- |
| `[A-Z]{2,}[-_]\d+` | 2 個以上大寫字母 + `-` 或 `_` + 數字 | `JIRA-4802`、`INC-7731` |
| `ERR_\w+` | `ERR_` 開頭的錯誤碼 | `ERR_404_AUTH` |
| `0x[0-9A-Fa-f]{4,}` | 4 位以上的 hex 錯誤碼 | `0x80070005` |
| `SKU-\d+` | 產品編號 | `SKU-1193` |
| 前後的 `\b` | 必須是完整的詞邊界，避免抓到詞中間的片段 | — |

---
### 2.2 為什麼用 allowlist 取代「詞數」

舊規則「`split()` 後少於 2 個詞 → `DIRECT_LLM`」想表達的是「很短的輸入大概是問候語」，但它量的是**空白數**，不是語意：

- 中文沒有空白，整句「如何重設密碼？」`split()` 後只有 1 個「詞」。
- 英文單字查詢 `password` 也只有 1 個詞，但它是要查文件的。

Allowlist 反過來：只有**明確列出**的問候語才短路，其他一律往下傳。寫錯的代價從「真問題被跳過檢索」變成「少數問候語多跑一層 router」，後者便宜得多（**推論**，依 <u>Section 1.1</u> 的延遲對照）。

---
### 2.3 為什麼 ID 規則排在問候語前面

ID 出現在句子任何位置都代表「要查精確字串」，dense embedding 對 `0x80070005` 這種字串幾乎沒有語意可抓（見 [hybrid-search/01](../hybrid-search/01-dense-vs-sparse-bm25.md)）。所以 ID 規則優先，就算整句很短也先送 sparse（**推論**；本篇沒有測「問候語 + ID」混合的句子）。

---
## 3. 實測

### 3.1 code

`old_route` 是 [03-agentic-routing.md](03-agentic-routing.md) <u>Section 4</u> 的舊規則，`rule_route` 是本篇的版本，兩者跑同一組 query：

```python
import re, time

ID_PATTERN = re.compile(r"\b(?:[A-Z]{2,}[-_]\d+|ERR_\w+|0x[0-9A-Fa-f]{4,}|SKU-\d+)\b")
GREETINGS = {"hi", "hello", "hey", "thanks", "thank you", "你好", "哈囉", "謝謝"}
COMPARE = re.compile(r"\b(?:compare|vs\.?|versus)\b|比較|差異|對比", re.I)

def old_route(q):
    if ID_PATTERN.search(q): return "SPARSE_ONLY"
    if len(q.split()) < 2: return "DIRECT_LLM"
    return None

def norm(q):
    return re.sub(r"[\s!?.,！？。，~]+$", "", q.strip().lower())

def rule_route(q):
    if not q.strip(): return "DIRECT_LLM"
    if ID_PATTERN.search(q): return "SPARSE_ONLY"
    if norm(q) in GREETINGS: return "DIRECT_LLM"
    if COMPARE.search(q): return "FULL_PIPELINE"
    return None

qs = ["hi", "JIRA-4802 status?", "what does ERR_404_AUTH mean", "Error 0x80070005 on install",
      "how do I reset my credentials?", "你好", "如何重設密碼？", "Thanks!",
      "hi, how do I reset my credentials?", "compare SSO vs LDAP login", "比較 Q3 和 Q4 的事故報告",
      "COVID-19 leave policy", "password", "INC-7731 root cause", "我比較想知道怎麼重設密碼"]
print(f"{'query':38}  {'old':14} new")
for q in qs:
    print(f"{q!r:38}  {old_route(q) or 'LLM router':14} {rule_route(q) or '下一層'}")

N = 100_000
t = time.perf_counter()
for _ in range(N):
    for q in qs: rule_route(q)
print(f"avg {(time.perf_counter()-t)/(N*len(qs))*1e6:.2f} us / query")
```

Windows console 預設是 cp1252，印中文會丟 `UnicodeEncodeError`；用 `python -X utf8 rule.py` 執行。

---
### 3.2 輸出

```text
query                                   old            new
'hi'                                    DIRECT_LLM     DIRECT_LLM
'JIRA-4802 status?'                     SPARSE_ONLY    SPARSE_ONLY
'what does ERR_404_AUTH mean'           SPARSE_ONLY    SPARSE_ONLY
'Error 0x80070005 on install'           SPARSE_ONLY    SPARSE_ONLY
'how do I reset my credentials?'        LLM router     下一層
'你好'                                    DIRECT_LLM     DIRECT_LLM
'如何重設密碼？'                               DIRECT_LLM     下一層
'Thanks!'                               DIRECT_LLM     DIRECT_LLM
'hi, how do I reset my credentials?'    LLM router     下一層
'compare SSO vs LDAP login'             LLM router     FULL_PIPELINE
'比較 Q3 和 Q4 的事故報告'                      LLM router     FULL_PIPELINE
'COVID-19 leave policy'                 SPARSE_ONLY    SPARSE_ONLY
'password'                              DIRECT_LLM     下一層
'INC-7731 root cause'                   SPARSE_ONLY    SPARSE_ONLY
'我比較想知道怎麼重設密碼'                          DIRECT_LLM     FULL_PIPELINE
avg 0.85 us / query
```

（中文欄位沒對齊是因為 CJK 字在 console 佔兩格寬，不影響結果。）

---
### 3.3 圖解：舊規則 vs 新規則，同一組輸入

先看舊規則出錯的地方：

```mermaid
flowchart LR
    subgraph OLD["舊規則：split() 少於 2 個詞"]
        A1["如何重設密碼？<br>split() = 1 個詞"] -->|"⚠️ 被當成問候語"| D1["DIRECT_LLM<br>跳過檢索"]
        A2["password<br>split() = 1 個詞"] -->|"⚠️ 被當成問候語"| D1
    end
    subgraph NEW["新規則：問候語 allowlist"]
        B1["如何重設密碼？<br>不在 GREETINGS"] -->|"沒命中"| N1["下一層 router"]
        B2["password<br>不在 GREETINGS"] -->|"沒命中"| N1
        B3["你好、Thanks!<br>在 GREETINGS"] -->|"命中"| D2["DIRECT_LLM"]
    end
```

- 同樣兩個真問題，舊規則直接跳過檢索；新規則交給下一層判斷。
- `hi` / `你好` / `Thanks!` 在兩個版本都走 `DIRECT_LLM`，改版沒有讓問候語變慢。
- 新規則多抓到兩句比較型問題（`compare SSO vs LDAP login`、`比較 Q3 和 Q4 的事故報告`），舊規則會把它們交給 LLM router。

---
## 4. 限制

### 4.1 規則寫太寬：實測的兩個誤判

```mermaid
flowchart LR
    C1["COVID-19 leave policy"] -->|"[A-Z]{2,}-\d+ 命中 COVID-19"| S["SPARSE_ONLY ⚠️<br>其實是要找請假政策的語意問題"]
    C2["我比較想知道怎麼重設密碼"] -->|"「比較」命中 COMPARE"| F["FULL_PIPELINE ⚠️<br>其實是單純的 how-to"]
```

- `COVID-19` 符合「大寫字母 + `-` + 數字」的 ID 格式，但它是一般名詞。只走 BM25 的話，用詞不同的政策文件（例如寫成「pandemic leave」）就找不到（**推論**）。
- 中文「比較」同時是「compare」和副詞「rather」。這個誤判的代價是多跑一次 full pipeline（多花延遲，但答案不會變差）；`COVID-19` 那個誤判的代價是**漏抓文件**，比較嚴重。

> [!warning] 規則誤判不會報錯
> 兩個例子都沒有任何 exception 或 log，query 就這樣走了錯的路。上線後要記錄每個 query 命中哪一條規則，才查得出是規則寫歪還是檢索本身的問題（**推論**）。

---
### 4.2 規則寫太窄：該短路卻沒短路

- `hi, how do I reset my credentials?` 不等於 allowlist 裡的 `hi`，所以往下傳。**這是對的**：句子後半是真問題。
- 不在 allowlist 的問候變體（`hiya`、`早安`、`嗨`）也會往下傳。這種漏網只多花一層 router 的時間，不會答錯（**推論**；這三句沒有實測）。

---
### 4.3 維護成本

- 每多一種 ID 格式（新的 ticket 系統、新的產品編號）都要改 `ID_PATTERN`；改之前要拿現有 query log 跑一次，確認沒有新增像 `COVID-19` 這種誤判（**推論**）。
- 規則只看字面，看不到對話歷史。「那第二個呢？」這種要靠上一輪才知道意思的追問，規則永遠接不住，只能交給 [LLM router](03-agentic-routing.md)。

---
## 5. 判斷流程：一個訊號該不該寫成規則

```mermaid
flowchart TD
    S["想加一條路由規則"] --> Q1{"訊號是字面上就看得出來的嗎？"}
    Q1 -->|"是：JIRA-4802、0x80070005、hi"| Q2{"拿現有 query log 跑，誤判少嗎？"}
    Q2 -->|"是"| RULE["寫成規則<br>放在 cascade 最前面"]
    Q2 -->|"否：⚠️ COVID-19、我比較想知道"| TIGHT["收窄 pattern<br>或改用 semantic"]
    Q1 -->|"否，要看意思：<br>reset my credentials 和 password 是同一件事"| SEM["semantic routing<br>02-semantic-routing.md"]
    Q1 -->|"否，要看對話歷史：<br>那第二個呢？"| LLM["LLM router<br>03-agentic-routing.md"]
```

- 能用規則的前提是「字面訊號 + 誤判率可接受」，兩個條件都要成立。
- 「意思相同但用詞不同」是 semantic routing 的工作；「需要上下文」才值得付 LLM 的成本。
