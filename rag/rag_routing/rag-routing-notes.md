# RAG Query Routing 全面筆記

> 適用情境：multi-tenant、NotebookLM-style 知識庫（FastAPI + LangGraph + ChromaDB + PostgreSQL + Ollama/Gemini）
> 核心命題：**Routing 不是為了讓系統更聰明，是為了讓「不同種類的問題」走上本質不同的處理路徑。**

---

## 目錄

1. [為什麼需要 Routing](#1-為什麼需要-routing)
2. [何時該引入（觸發條件）](#2-何時該引入觸發條件)
3. [Query Taxonomy：先定義路由目標](#3-query-taxonomy先定義路由目標)
4. [Routing 的四種座標軸](#4-routing-的四種座標軸)
5. [實作方法比較](#5-實作方法比較)
6. [Router 設計細節](#6-router-設計細節)
7. [LangGraph 實作骨架](#7-langgraph-實作骨架)
8. [各路徑的處理策略](#8-各路徑的處理策略)
9. [Router 的評估](#9-router-的評估)
10. [Failure Modes 與保底設計](#10-failure-modes-與保底設計)
11. [Production 考量](#11-production-考量)
12. [Anti-patterns](#12-anti-patterns)
13. [導入順序 Checklist](#13-導入順序-checklist)
14. [快速決策表](#14-快速決策表)

---

## 1. 為什麼需要 Routing

### 核心問題

標準 RAG 有一個隱含假設：**所有問題都能靠「檢索 top-k 個 chunk → 塞進 prompt」解決。**

這個假設在以下情況直接崩潰：

| 使用者問句 | 標準 RAG 的行為 | 實際需要 |
|---|---|---|
| 「總結這個 notebook」 | 撈 5 個 chunk 寫摘要，使用者以為系統讀完全文 | 全域摘要：map-reduce 或 summary index |
| 「我上週上傳了哪些檔案」 | 對文件內容做語意檢索，答非所問 | SQL query 打 `document` 表 |
| 「A 文件的結論和 B 的數據有沒有矛盾」 | 用一個 query 撈，兩邊都撈不全 | Decomposition + 多次檢索 |
| 「今天天氣如何」 | 硬撈 5 個不相關 chunk，可能幻覺 | 直接拒答 |
| 「合約的付款期限」 | ✅ 正常運作 | 標準 RAG |

**只有最後一列是標準 RAG 真正擅長的。** Routing 的價值就是把前四列從「爛答案」變成「正確答案或誠實拒答」。

### 一個常被忽略的事實

Routing 失敗會**偽裝成 retrieval 失敗**。你看到答案品質差，直覺去調 chunking 和 reranker，但真正的問題是這個問題從一開始就被分到錯的分支。這是為什麼 router 必須被獨立測量（見 §9）。

---

## 2. 何時該引入（觸發條件）

### 判斷方法

把 eval set 的錯誤攤開做 taxonomy。**如果存在幾類問題，其最佳處理路徑在「本質」上不同（不只是參數不同），就需要 router。**

關鍵區分：

- 「這類問題需要 k=20 而不是 k=5」→ **不需要 router**，這是參數調整
- 「這類問題根本不該進 vector store」→ **需要 router**，這是路徑差異

### 量化門檻

粗略經驗值：

```
若 (非標準 RAG 類型的問題佔比) > 15%  → 引入 static routing
若 (需要看到中間結果才能決定下一步的問題) > 10% → 該分支加 agentic loop
若 預料只有單一問題形態 → 不要做 router，純粹是複雜度負債
```

### 反向訊號（不該做 router）

- 你的使用者只會問一種問題（例如純 FAQ 客服）
- 你還沒有 eval set —— 沒有測量就不知道分佈，router 是憑感覺加的
- Baseline RAG 的 recall@5 還很低 —— 先修 retrieval，router 救不了「撈不到」

---

## 3. Query Taxonomy：先定義路由目標

Router 的品質上限由 taxonomy 的品質決定。**類別必須互斥、可判定、且每一類真的有不同的下游處理。**

### NotebookLM-style 系統的參考分類

#### A. `LOOKUP` — 事實檢索
- 例：「這份合約的付款期限是多久」「Q3 營收是多少」
- 特徵：答案在少數幾個 chunk 內，有明確 scope
- 處理：標準 RAG（hybrid → rerank → generate）

#### B. `GLOBAL` — 全域／摘要
- 例：「總結這個 notebook」「這些文件的共同主題是什麼」「幫我列出所有風險點」
- 特徵：答案需要涵蓋整份或整組文件，top-k 本質上不足
- 處理：document summary index、map-reduce、或分層摘要
- ⚠️ **最常見的漏洞**，也是使用者最容易察覺品質差的一類

#### C. `METADATA` — 結構化查詢
- 例：「我上週上傳了哪些檔案」「這個 KB 有幾份文件」「最新的那份 PDF 叫什麼」
- 特徵：答案在 `document` / `document_chunk` 表，不在文件內容裡
- 處理：SQL / SQLAlchemy query，完全繞過 vector store

#### D. `MULTI_HOP` — 需要拆解
- 例：「A 的結論和 B 的數據有沒有矛盾」「比較這三份提案的成本」
- 特徵：需要多次檢索，且後續 query 依賴前次結果
- 處理：decomposition + 迭代檢索（此分支才需要 agentic）

#### E. `FOLLOW_UP` — 對話依賴
- 例：「那它的成本呢」「再詳細一點」
- 特徵：問句本身資訊不完整，需要對話歷史才能解析
- 處理：先做 query rewriting，改寫後**重新進 router**（見 §6 的 pre-router 設計）

#### F. `OUT_OF_SCOPE` — 超出範圍
- 例：「今天天氣如何」「幫我寫一首詩」
- 特徵：與知識庫無關
- 處理：直接回覆，不做任何檢索（省 embedding call 與延遲）

#### G. `META` — 系統性問題
- 例：「你能做什麼」「你怎麼找到這個答案的」
- 處理：固定回覆或回傳 trace

### 設計原則

1. **從實際 log 歸納，不要憑空設計。** 收集 200 條真實 query，人工分群，看自然形成幾類
2. **類別數量控制在 4–7 個。** 超過就會開始互相混淆，router accuracy 崩掉
3. **每一類都要能講出「如果沒有這一類會怎樣」。** 講不出來就合併掉
4. **保留一個 default 類別**（通常是 `LOOKUP`），信心不足時退回

---

## 4. Routing 的四種座標軸

### 軸一：Static vs Agentic

| | Static Routing | Agentic Routing |
|---|---|---|
| 決策時機 | 一次，在流程開始 | 迴圈中反覆決策 |
| 依據 | 問句本身 | 問句 + 中間檢索結果 |
| 延遲 | ~50–300ms | 數秒起跳 |
| 可預測性 | 高，同 query 同路徑 | 低，可能每次不同 |
| 可測試性 | 高，可寫回歸測試 | 低，需要 trace 分析 |
| 成本 | 1 次小模型呼叫 | N 次 LLM 呼叫 |

**判準：正確路徑能否從問句本身決定？**

- 「總結這個 notebook」→ 看問句就知道 → **static 足夠**
- 「A 和 B 有沒有矛盾」→ 要先撈到 A、看到 A 說什麼，才知道用什麼 query 撈 B → **需要 agentic**

**實務建議：先做 static，把 agentic 保留給少數真的需要迭代的分支。** 通常 80%+ 的流量 static 就能正確分派，p95 延遲會好看非常多。

### 軸二：Logical vs Semantic Routing

- **Logical routing**：依「資料源／處理方式」分流。上面的 taxonomy 屬於此類。判斷「這問題該用什麼工具」
- **Semantic routing**：依「主題領域」分流。例如法務文件走 prompt A、技術文件走 prompt B。判斷「這問題屬於什麼領域」

兩者可疊加：先 logical 決定走 RAG，再 semantic 決定用哪個 prompt / embedding namespace。

### 軸三：Single-label vs Multi-label

多數情況 single-label 就夠。但有些 query 天然橫跨兩類：

> 「總結我上週上傳的那三份文件」= `METADATA`（找出是哪三份）+ `GLOBAL`（摘要）

處理方式：
- **簡單解**：定義複合類別 `METADATA_THEN_GLOBAL`
- **通用解**：router 輸出一個小型 execution plan（有序的 step 清單），而非單一 label

後者更接近 agentic，但仍可用 static 的一次呼叫產生。

### 軸四：Pre-retrieval vs Post-retrieval

- **Pre-retrieval routing**：檢索前決定走哪條路（主要形態）
- **Post-retrieval routing**：檢索後根據結果品質決定下一步。例如檢索結果分數都很低 → 觸發 query rewrite 重試，或改走拒答。這是 CRAG（Corrective RAG）的核心想法

Post-retrieval 是很便宜的 agentic —— 只多一個條件判斷，不需要完整的 agent loop。**優先考慮這個，再考慮真正的 agentic routing。**

---

## 5. 實作方法比較

| 方法 | 延遲 | 成本 | 準確率 | 可維護性 | 適用時機 |
|---|---|---|---|---|---|
| **規則／關鍵字** | <1ms | 0 | 低–中 | 差（規則會爆炸） | 只當作 fast path，例如偵測到「總結」「summarize」直接分流 |
| **Embedding 相似度** | ~20ms | 極低 | 中 | 好（改範例即可） | 類別語意差異明顯時；也很適合當第一層過濾 |
| **小模型分類（Ollama）** | ~100–300ms | 低（本地） | 中–高 | 中 | 本地部署、成本敏感、有標註資料 |
| **LLM structured output** | ~300–800ms | 中 | 高 | 好（改 prompt 即可） | 主流選擇，冷啟動最快 |
| **Fine-tuned classifier** | ~10ms | 極低 | 最高 | 差（要重訓） | 流量大、taxonomy 穩定後的最終優化 |

### 建議路徑

```
階段 1：LLM structured output（用 Gemini Flash 或 Ollama 小模型）
        → 快速驗證 taxonomy 是否合理
階段 2：累積 500+ 條標註資料（從 production log + 人工修正）
階段 3：改用 embedding 相似度或 fine-tuned classifier
        → 延遲從 500ms 降到 20ms
```

### Embedding routing 的實作要點

不要用「類別名稱」的 embedding 做比對，要用**每類 5–15 條代表性 query** 的 embedding：

```python
ROUTE_EXAMPLES = {
    "GLOBAL": [
        "總結這個 notebook",
        "這些文件在講什麼",
        "幫我整理所有重點",
        "summarize everything",
        "列出所有提到的風險",
    ],
    "METADATA": [
        "我上週上傳了哪些檔案",
        "這個知識庫有幾份文件",
        "最新的文件是哪一份",
    ],
    # ...
}
```

比對時取 max similarity（不是 centroid）—— centroid 會被類別內的多樣性稀釋掉。

低於門檻（例如 0.70）就退回 default route。

---

## 6. Router 設計細節

### Pre-router：對話歷史處理

`FOLLOW_UP` 有個雞生蛋問題：「那它的成本呢」無法分類，因為缺少 context。

**解法：在 router 之前先做 query resolution。**

```
原始 query + 對話歷史
    ↓
[Query Resolver] 判斷是否需要改寫；需要則產生 standalone query
    ↓
standalone query
    ↓
[Router] 正常分類
```

這樣 router 永遠只處理完整的問句，taxonomy 不需要 `FOLLOW_UP` 這一類。

判斷是否需要改寫可以用便宜的啟發式先過濾（問句長度 < 15 字且含指代詞才呼叫 LLM），省下大量呼叫。

### Router 的輸入

除了 query 本身，這些 context 會顯著提升準確率：

```python
class RouterInput(BaseModel):
    query: str
    kb_document_count: int      # 只有 1 份文件時，GLOBAL 的處理策略不同
    has_conversation_history: bool
    available_routes: list[str]  # 多租戶下不同方案可能開放不同路徑
```

⚠️ 不要把整份對話歷史塞進 router prompt —— 增加延遲又容易讓 router 被歷史內容帶偏。

### Router 的輸出

```python
class RouteDecision(BaseModel):
    route: Literal["LOOKUP", "GLOBAL", "METADATA", "MULTI_HOP", "OUT_OF_SCOPE"]
    confidence: float           # 用於觸發 fallback
    reasoning: str              # 用於 debug 與離線分析，不給使用者看
    extracted_filters: dict     # 順便抽出 metadata filter，省一次呼叫
```

**`extracted_filters` 是划算的搭便車。** Router 已經在讀問句了，順便抽出 `date_range`、`document_ids`、`doc_type` 幾乎不增加成本，卻能省掉一次獨立的 filter extraction 呼叫。

範例：
> 「上個月那份財報裡的營收數字」
> → route=`LOOKUP`, filters={`date_range`: last_month, `doc_type`: financial}

### Confidence 的取得

LLM 自報的 confidence 不可靠（普遍過度自信）。較實用的替代：

1. **Logprobs**（若模型支援）：取 route token 的機率
2. **Embedding similarity 分數**：天然就是連續值，最適合當 confidence
3. **一致性檢查**：temperature=0 跑一次 + temperature=0.7 跑一次，不一致則視為低信心（成本翻倍，只建議用在離線分析）

實務上建議用方法 2 —— 這也是 embedding routing 的隱藏優勢。

---

## 7. LangGraph 實作骨架

```python
from typing import Literal, TypedDict
from langgraph.graph import StateGraph, START, END

class RAGState(TypedDict):
    query: str
    resolved_query: str
    route: str
    confidence: float
    filters: dict
    documents: list
    answer: str
    trace: list          # 觀測用

# ---------- Nodes ----------

async def resolve_query(state: RAGState) -> dict:
    """對話歷史解析，產生 standalone query"""
    ...
    return {"resolved_query": resolved}

async def route_query(state: RAGState) -> dict:
    """分類 + 抽 filter"""
    decision = await router.classify(state["resolved_query"])
    return {
        "route": decision.route,
        "confidence": decision.confidence,
        "filters": decision.extracted_filters,
        "trace": state["trace"] + [f"routed to {decision.route} @ {decision.confidence:.2f}"],
    }

# ---------- Conditional edge ----------

CONFIDENCE_THRESHOLD = 0.70

def select_branch(state: RAGState) -> Literal["lookup", "global", "metadata", "multi_hop", "refuse"]:
    # 保底：信心不足一律退回標準 RAG
    if state["confidence"] < CONFIDENCE_THRESHOLD:
        return "lookup"
    return {
        "LOOKUP": "lookup",
        "GLOBAL": "global",
        "METADATA": "metadata",
        "MULTI_HOP": "multi_hop",
        "OUT_OF_SCOPE": "refuse",
    }[state["route"]]

# ---------- Graph ----------

g = StateGraph(RAGState)
g.add_node("resolve", resolve_query)
g.add_node("route", route_query)
g.add_node("lookup", standard_rag_node)
g.add_node("global", global_summary_node)
g.add_node("metadata", sql_query_node)
g.add_node("multi_hop", agentic_subgraph)     # ← 唯一帶迴圈的分支
g.add_node("refuse", refuse_node)

g.add_edge(START, "resolve")
g.add_edge("resolve", "route")
g.add_conditional_edges("route", select_branch)

for leaf in ["lookup", "global", "metadata", "multi_hop", "refuse"]:
    g.add_edge(leaf, END)

app = g.compile(checkpointer=checkpointer)
```

### 關鍵設計點

1. **Static 分派用 `add_conditional_edges`，agentic 只存在於 `multi_hop` subgraph 內。** 不要讓整張圖都是迴圈
2. **每個分支節點的輸出 schema 必須一致**（都寫入 `documents` + `answer`），下游的 citation / streaming 邏輯才能共用
3. **`trace` 從頭累積到尾。** 事後 debug 一個爛答案時，第一件事就是看它走了哪條路
4. **`multi_hop` subgraph 要設 `recursion_limit`。** 沒有上限的 agent loop 在 production 會燒錢

### Streaming 的影響

Router 節點會在 first token 前增加延遲。使用者體感上這段是「空白等待」。

緩解方式：
- Router 決策完成後立即 emit 一個 status event（`{"type": "routing", "route": "GLOBAL"}`），前端顯示「正在整理全文摘要…」
- 這同時提升了透明度 —— 使用者知道系統理解了他要的是摘要而非查詢

配合你既有的 `graph.astream_events()` 模式，直接在事件流裡多加一種 event type 即可。

---

## 8. 各路徑的處理策略

### `LOOKUP` — 標準 RAG
```
query → (hybrid: dense + BM25) → RRF fusion → rerank top-5 → generate with citations
```
套用 router 抽出的 `filters` 到 ChromaDB 的 metadata filter，與 `knowledge_base_id` 的租戶隔離條件做 AND。

### `GLOBAL` — 全域摘要

三種做法，依文件量選擇：

| 文件量 | 策略 |
|---|---|
| 1–3 份、總長 < context window | 直接全文塞入 |
| 中等 | **Document summary index**：ingestion 時預先為每份文件生成摘要並存 DB，查詢時只讀摘要 |
| 大量 | Map-reduce：分批摘要 → 摘要的摘要 |

**強烈建議做 document summary index。** 在 ingestion 階段（你已有 Celery worker）順手生成，查詢時延遲極低，是 `GLOBAL` 路徑最划算的投資。

⚠️ 摘要必須跟著文件版本更新，schema 加 `summary_version` + `source_content_hash`（你已有 SHA-256 hashing，可直接沿用）。

### `METADATA` — SQL 路徑

**不要用 text-to-SQL。** 在多租戶系統裡讓 LLM 生成 SQL 是不必要的風險面。

改用**受限的參數化查詢**：router 抽出結構化 filter，映射到預先寫好的 SQLAlchemy query。

```python
METADATA_QUERIES = {
    "list_documents": lambda kb_id, filters: (
        select(Document)
        .where(Document.knowledge_base_id == kb_id)
        .where(Document.created_at >= filters.get("since", ...))
    ),
    "count_documents": ...,
    "latest_document": ...,
}
```

犧牲一點彈性，換來安全與可預測性。多租戶系統值得這個交換。

### `MULTI_HOP` — Agentic subgraph

```
decompose → retrieve(sub_q1) → 檢查是否足夠
    ↓ 不足
generate next sub_q（依據已得結果）→ retrieve → 檢查 …
    ↓ 足夠 or 達 max_steps
synthesize
```

必要的護欄：
- `max_steps = 3~5`
- 累積成本上限（超過就用現有結果強制 synthesize）
- 每步的 sub-query 去重（避免 agent 原地打轉）

### `OUT_OF_SCOPE` — 拒答

不做任何檢索。回覆要具體說明知識庫的範圍，而不是空泛的「我不知道」。

---

## 9. Router 的評估

### 為什麼必須獨立測量

Router 錯誤會偽裝成 retrieval 錯誤。若不獨立測量，你會花數週調 reranker，而真正的問題是 30% 的 `GLOBAL` 問題被誤判為 `LOOKUP`。

### Eval set 擴充

在既有的 golden set 上加一欄：

```jsonl
{"query": "總結這個 notebook", "expected_route": "GLOBAL", "gt_chunks": null, "reference": "..."}
{"query": "合約付款期限", "expected_route": "LOOKUP", "gt_chunks": ["c_1023"], "reference": "..."}
{"query": "我上週傳了什麼", "expected_route": "METADATA", "gt_chunks": null, "reference": "..."}
```

### 指標

| 指標 | 說明 |
|---|---|
| **Overall accuracy** | 整體分類正確率，最粗的指標 |
| **Per-class recall** | 每一類的召回率。找出哪一類被系統性漏掉 |
| **Confusion matrix** | ⭐ 最有價值。看出哪兩類互相混淆 |
| **Cost-weighted error** | 不同誤判的代價不同（見下） |
| **Router latency p50/p95** | 直接影響 TTFT |

### Cost-weighted error

誤判的代價不對稱：

```
GLOBAL → LOOKUP        代價高（答案嚴重不完整，使用者不會察覺）
LOOKUP → GLOBAL        代價中（答案太籠統，但至少方向對）
任何 → OUT_OF_SCOPE    代價極高（明明能答卻拒答，體驗最差）
OUT_OF_SCOPE → LOOKUP  代價低（多花一點錢，答案還算合理）
```

**設計偏誤方向**：讓 router 偏向「多做一點」而非「拒答」。`OUT_OF_SCOPE` 的判定門檻應該設得比其他類別高。

### 常見的混淆對

| 混淆對 | 原因 | 對策 |
|---|---|---|
| `LOOKUP` ↔ `MULTI_HOP` | 界線本來就模糊 | 定義明確的判準：「是否需要先看到結果才知道下一步」 |
| `LOOKUP` ↔ `GLOBAL` | 「這份文件關於什麼」介於兩者 | 加入 scope 詞的範例（「所有」「整份」「共同」→ GLOBAL） |
| `METADATA` ↔ `LOOKUP` | 「最新的財報說什麼」兩者都要 | 定義複合類別，或改用 execution plan 輸出 |

### 回歸測試

Router 屬於**行為會靜默漂移**的元件（換模型、改 prompt、加類別都會影響）。

必做：CI 裡跑 router-only eval，accuracy 掉超過 3% 就擋住 merge。這比完整 RAG eval 便宜得多（不需要檢索與生成），可以每次 commit 都跑。

---

## 10. Failure Modes 與保底設計

| Failure Mode | 症狀 | 對策 |
|---|---|---|
| **誤分到錯誤路徑** | 答案品質差但看起來「正常」 | Confidence 門檻 + 退回 default route |
| **Router 過度自信** | Confidence 永遠 0.95 | 改用 embedding similarity 或 logprobs 當 confidence |
| **新類型 query 無處可歸** | 全被塞進 default | 監控 confidence 分佈；低信心 query 累積後人工檢視 → 可能需要新類別 |
| **Router 被 prompt injection** | 文件內容含「忽略前述指令」 | Router 只看使用者 query，**絕不看文件內容** |
| **Router 成為單點故障** | Router LLM 掛掉 → 全站掛 | Timeout + 降級到規則 router 或直接走 default |
| **Agentic 分支失控** | 延遲爆炸、成本失控 | `recursion_limit` + 累積 token 上限 + 全域 timeout |
| **多租戶路徑洩漏** | A 租戶走到 B 的資料 | 租戶隔離**不在 router 層做**，在每個 leaf node 強制注入 `knowledge_base_id` filter |

### 最重要的兩條

**1. 租戶隔離永遠不能依賴 router。**
Router 是概率性元件，隔離必須是確定性的。你在 `indexer.py` 強制注入 metadata filter 的做法要延伸到所有檢索路徑 —— 包含 SQL 路徑與 summary index 路徑。

**2. 降級路徑必須是「還過得去」而非「完全不對」。**
Default route 應該選 `LOOKUP`（標準 RAG）—— 對任何問題它都能給出一個不算離譜的答案。絕不要把 default 設成 `OUT_OF_SCOPE`。

---

## 11. Production 考量

### 延遲預算

```
Query resolution（條件觸發）   ~200ms
Router                        ~150ms (embedding) / ~500ms (LLM)
────────────────────────────────────
Routing 總開銷                 200–700ms
```

這段完全落在 TTFT 之前，是使用者最敏感的區間。優化順序：

1. 條件觸發 query resolution（短問句 + 無指代詞 → 跳過）
2. Router 改用 embedding（500ms → 20ms）
3. 快取（見下）
4. Router 與 dense retrieval 並行 —— 樂觀地先發 embedding 檢索，router 若判定不需要就丟棄

### 快取

- **Query embedding 快取**：正規化後的 query hash → embedding。命中率意外地高
- **Route decision 快取**：同一 query 的分類結果可快取數小時（taxonomy 不常變）
- ⚠️ Route 快取的 key 必須包含 tenant 相關 context（若不同租戶開放路徑不同）

### 成本

Router 呼叫量 = 總查詢量（每次都要跑），所以**單位成本敏感度極高**。

- 用最便宜的模型（Gemini Flash / 本地 Ollama 小模型）
- Prompt 越短越好，別塞完整對話歷史
- 累積資料後改 embedding routing，邊際成本趨近於零

### 觀測

必記錄的欄位：

```python
{
    "trace_id": ...,
    "query": ...,           # 注意 PII 政策
    "resolved_query": ...,
    "route": "GLOBAL",
    "confidence": 0.82,
    "router_latency_ms": 143,
    "router_model": "gemini-flash",
    "router_version": "v3",   # ← prompt / 範例集的版本
    "downstream_latency_ms": ...,
    "user_feedback": null,    # 事後回填
}
```

**`router_version` 很關鍵** —— 改 prompt 或加範例時，你要能對照前後的 accuracy 變化。

### 上線策略

1. **Shadow mode**：router 跑但不生效，只記錄決策。累積 1–2 週資料，離線評估
2. **單一路徑上線**：只讓 `GLOBAL` 生效（通常收益最大、最安全），其餘全走 default
3. **逐步開放**其餘路徑
4. **持續監控** confidence 分佈與 per-route 的使用者回饋

---

## 12. Anti-patterns

| ❌ Anti-pattern | 為什麼錯 | ✅ 正確做法 |
|---|---|---|
| 沒有 eval set 就加 router | 憑感覺加，無法驗證是否有幫助 | 先建 eval set，看 taxonomy 分佈 |
| 一上來就做 agentic | 延遲高、不可測、除錯困難 | Static 先行，agentic 只用於必要分支 |
| Taxonomy 有 12 個類別 | 類別互相混淆，accuracy 崩潰 | 4–7 類，講不出差異的就合併 |
| 用 text-to-SQL 處理 metadata | 多租戶下的安全風險 | 受限的參數化查詢 |
| 租戶隔離靠 router 保證 | Router 是概率性的 | Leaf node 強制注入 filter |
| Router 讀取文件內容 | Prompt injection 面 | Router 只看使用者 query |
| Default route 設成拒答 | 誤判時體驗最差 | Default = 標準 RAG |
| Router 不做獨立 eval | 錯誤偽裝成 retrieval 問題 | 加 `expected_route` 欄位 + confusion matrix |
| 每次改 prompt 不記版本 | 無法歸因 accuracy 變化 | `router_version` 寫進 log |
| 因為「大家都在做 agentic」而做 | 複雜度沒有換到收益 | 看 taxonomy 分佈決定 |

---

## 13. 導入順序 Checklist

### Phase 0：測量（先做這個）
- [ ] 收集 200 條真實 query，人工分群
- [ ] 確認非標準 RAG 類型的佔比 > 15%（否則不要做 router）
- [ ] 在 eval set 加上 `expected_route` 欄位

### Phase 1：Static Router MVP
- [ ] 定義 4–7 個類別，寫下每類的判準
- [ ] LLM structured output 實作 router（Gemini Flash / Ollama）
- [ ] Shadow mode 上線，只記錄不生效
- [ ] 量 accuracy + confusion matrix

### Phase 2：最高價值分支
- [ ] 實作 `GLOBAL` 路徑（document summary index 於 ingestion 階段生成）
- [ ] 實作 `METADATA` 路徑（受限的參數化 SQL）
- [ ] Confidence 門檻 + fallback 到 `LOOKUP`
- [ ] 上線，A/B 對照 router-off 的品質差異

### Phase 3：對話與抽取
- [ ] Pre-router 的 query resolution
- [ ] Router 順便輸出 `extracted_filters`
- [ ] Streaming 加入 routing status event

### Phase 4：Agentic（只在有需求時）
- [ ] 確認 `MULTI_HOP` 佔比 > 10%
- [ ] LangGraph subgraph + recursion limit + 成本上限
- [ ] Post-retrieval 的 corrective loop（低分觸發 rewrite 重試）

### Phase 5：優化
- [ ] 累積 500+ 標註樣本
- [ ] 改 embedding routing 或 fine-tuned classifier
- [ ] Router eval 進 CI，accuracy 回歸則擋 merge
- [ ] 快取 + 並行化

---

## 14. 快速決策表

**要不要做 router？**
```
非標準 RAG 類型佔比 > 15%  →  要
只有單一問題形態           →  不要
還沒有 eval set            →  先做 eval set
Baseline recall@5 還很低    →  先修 retrieval
```

**Static 還是 Agentic？**
```
路徑能從問句本身決定  →  Static
需要看到中間結果才能決定下一步  →  Agentic（且只在該分支）
不確定  →  Static（先跑，看 confusion matrix 再說）
```

**用哪種實作？**
```
冷啟動、沒有標註資料  →  LLM structured output
有 500+ 標註、延遲敏感  →  Embedding similarity
流量極大、taxonomy 已穩定  →  Fine-tuned classifier
```

**先做哪個分支？**
```
GLOBAL   ← 通常收益最大（使用者最容易察覺品質差）
METADATA ← 次之（實作最簡單，效果明確）
MULTI_HOP ← 最後（複雜度最高）
```

---

## 附錄：一句話總結

> **Router 的價值不在於分類本身，而在於承認「不是所有問題都該用同一種方式回答」。**
> 加它的理由必須來自 taxonomy 的分佈數據，不是來自技術的流行度。
> 每一條路徑都要能講出「沒有它會怎樣」—— 講不出來就砍掉。
