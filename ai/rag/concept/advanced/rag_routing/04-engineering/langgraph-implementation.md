---
title: Part 6：Routing 的 LangGraph 工程實作
aliases: [BaseRouter, NoOpRouter, Query Resolver]
tags: [rag, routing, langgraph, implementation]
created: 2026-08-04
related: ["[[routing-methods]]", "[[00-evaluation-and-metrics]]"]
---

# Part 6 — 工程實作

## 6.1 介面設計

Router 應該可替換，用 ABC pattern（和你做 vectorstore backend 一樣的思路）：

```python
from abc import ABC, abstractmethod

class BaseRouter(ABC):
    @abstractmethod
    async def route(self, query: str, ctx: RouterContext) -> RouteResult: ...

class RuleRouter(BaseRouter): ...
class EmbeddingRouter(BaseRouter): ...
class LLMRouter(BaseRouter): ...
class CascadeRouter(BaseRouter):        # 組合上述三者
    def __init__(self, routers: list[BaseRouter]): ...
class NoOpRouter(BaseRouter):           # ← 關鍵
    async def route(self, query, ctx):
        return RouteResult(route="LOOKUP", confidence=1.0)
```

`RouteResult` 的定義見 [routing-methods.md](../02-implementation/routing-methods.md) <u>Section 4.5</u>。

**`NoOpRouter` 很關鍵。** 有了它，「關掉 router」和「開啟 router」走的是同一條程式碼路徑，不會有 `if router is not None` 散落各處，ablation 實驗才不會被汙染。

---
## 6.2 Pre-router：對話歷史處理

解決 `FOLLOW_UP` 的雞生蛋問題：

這段的解法是把這個決策從 router 裡整個拆出去，變成上游一個無條件的階段。這樣 router 就得到一條乾淨的不變式：進到 router 的永遠是完整問句。它不再需要 FOLLOW_UP 這個類別，taxonomy 也回到「每一類都對應真實 pipeline」的乾淨狀態。

```text
原始 query + 對話歷史
    ↓
[Query Resolver] 需要改寫嗎？→ 產生 standalone query
    ↓
[Router] 分類（永遠只看完整問句）
```

省錢技巧：先用啟發式過濾，只有「問句 < 15 字 且 含指代詞」才呼叫 LLM 改寫，能擋掉 70%+ 的呼叫。

---
## 6.3 LangGraph 骨架

```python
from typing import Literal, TypedDict
from langgraph.graph import StateGraph, START, END

class RAGState(TypedDict):
    query: str
    resolved_query: str
    route: str
    confidence: float | None      # None：L3 LLM 決定的，沒有可信的分數
    filters: dict
    documents: list
    answer: str
    trace: list

async def resolve_query(state): ...
async def route_query(state):
    d = await router.route(state["resolved_query"], ctx)
    conf = "n/a" if d.confidence is None else f"{d.confidence:.2f}"
    return {
        "route": d.route, "confidence": d.confidence, "filters": d.filters,
        "trace": state["trace"] + [f"route={d.route} conf={conf}"],
    }

THRESHOLD = 0.70

def select_branch(state) -> Literal["lookup", "global", "metadata", "multi_hop", "refuse"]:
    conf = state["confidence"]
    if conf is not None and conf < THRESHOLD:
        return "lookup"                      # 保底
    return {
        "LOOKUP": "lookup", "GLOBAL": "global", "METADATA": "metadata",
        "MULTI_HOP": "multi_hop", "OUT_OF_SCOPE": "refuse",
    }[state["route"]]

g = StateGraph(RAGState)
g.add_node("resolve", resolve_query)
g.add_node("route", route_query)
g.add_node("lookup", standard_rag_node)
g.add_node("global", global_summary_node)
g.add_node("metadata", sql_query_node)
g.add_node("multi_hop", agentic_subgraph)      # 唯一帶迴圈的分支
g.add_node("refuse", refuse_node)

g.add_edge(START, "resolve")
g.add_edge("resolve", "route")
g.add_conditional_edges("route", select_branch)
for leaf in ["lookup", "global", "metadata", "multi_hop", "refuse"]:
    g.add_edge(leaf, END)

app = g.compile(checkpointer=checkpointer)
```

---
### 四個設計要點

1. **Static 分派用 `add_conditional_edges`，agentic 只存在於 subgraph 內。** 不要讓整張圖都是迴圈
2. **各分支輸出 schema 必須一致**（都寫 `documents` + `answer`），下游 citation / streaming 才能共用
3. **`trace` 從頭累積到尾。** 事後 debug 爛答案，第一件事就是看它走了哪條路
4. **`multi_hop` subgraph 必設 `recursion_limit`**

---
## 6.4 各路徑的下游處理

### `GLOBAL` — 三種做法

| 文件量 | 策略 |
|---|---|
| 1–3 份、總長 < context window | 直接全文塞入 |
| 中等 | **Document summary index**：ingestion 時預先生成每份文件的摘要存 DB |
| 大量 | Map-reduce：分批摘要 → 摘要的摘要 |

**Document summary index 是最划算的投資** —— 在 ingestion（Celery worker）階段順手生成，查詢時延遲極低。
⚠️ 摘要要跟著文件版本更新，schema 加 `summary_version` + `source_content_hash`。

---
### `METADATA` — 不要用 text-to-SQL

在多租戶系統讓 LLM 生成 SQL 是不必要的風險面。改用**受限的參數化查詢**：

```python
METADATA_QUERIES = {
    "list_documents": lambda kb_id, f: (
        select(Document)
        .where(Document.knowledge_base_id == kb_id)
        .where(Document.created_at >= f.get("since", MIN_DATE))
    ),
    "count_documents": ...,
    "latest_document": ...,
}
```

犧牲彈性換安全與可預測性，多租戶值得這個交換。

---
### `MULTI_HOP`

```text
decompose → retrieve(sub_q1) → 檢查是否足夠
    ↓ 不足（依已得結果生成 next sub_q）
retrieve → 檢查 … → 達 max_steps 或足夠
    ↓
synthesize
```

---
## 6.5 Streaming 與延遲體感

Router 落在 TTFT（Time To First Token）之前，使用者體感是「空白等待」。
```text
送出 → [resolver] → [router] → [retrieve] → [rerank] → [LLM 生成] → 第一個 token
       ~300ms      ~200ms     ~400ms      ~300ms
       └──────────── 全部發生在使用者看到任何東西之前 ────────────┘
```

**緩解**：router 決策完成後立即 emit status event：

```python
yield {"type": "routing", "route": "GLOBAL", "message": "正在整理全文摘要…"}
```

這同時提升透明度 —— 使用者知道系統理解了他要的是摘要而非查詢。配合 `astream_events()` 模式，多一種 event type 即可。

---
## 6.6 多tenant安全（極重要）

> **tenant隔離永遠不能依賴 router。**

Router 是概率性元件，隔離必須是確定性的。做法：

- 每個 leaf node **強制注入** `knowledge_base_id` filter，不管 router 說了什麼
- 這包含 vector 路徑、SQL 路徑、summary index 路徑
- Router 的 `filters` 輸出只能**收窄**範圍，永遠與tenant條件做 AND，不能取代它

---

⬅ [進階技術](../03-advanced-techniques/README.md) ｜ [回索引](../README.md) ｜ 下一篇 → [評估](../05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md)
