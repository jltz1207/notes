---
title: Budget class：agent 的 token 預算
aliases: [Budget, token budget, agent budget]
tags: [llm, token, langgraph, cost]
created: 2026-08-31
related: ["[[02-usage-metadata]]", "[[04-context-window]]"]
---

## 完整骨架

```python
import operator, time
from typing import Annotated, TypedDict
from pydantic import BaseModel
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages


def now_ms() -> int:
    return int(time.monotonic() * 1000)


# ── 1. Limits：放 config，唯讀，一次 run 不變 ──────────────
class BudgetLimits(BaseModel):
    max_tool_calls: int = 3
    max_tokens: int = 20_000
    max_wall_ms: int = 15_000


def _limits(config: RunnableConfig) -> BudgetLimits:
    raw = config.get("configurable", {}).get("budget_limits")
    return BudgetLimits.model_validate(raw) if raw else BudgetLimits()


# ── 2. State：counters 放這裡，增量寫法 + operator.add ──────
class GraphState(TypedDict):
    messages: Annotated[list, add_messages]
    started_at_ms: int                          # entry 設一次，之後不動
    tool_calls: Annotated[int, operator.add]    # 各 node 回傳增量
    tokens: Annotated[int, operator.add]


# ── 3. Nodes：只回傳「我貢獻多少」 ────────────────────────
def entry(state: GraphState) -> dict:
    return {"started_at_ms": now_ms(), "tool_calls": 0, "tokens": 0}


async def agent(state: GraphState, config: RunnableConfig) -> dict:
    resp = await llm.ainvoke(state["messages"])
    return {"messages": [resp], "tokens": _tok(resp)}


async def tools(state: GraphState, config: RunnableConfig) -> dict:
    results = await tool_executor.ainvoke(state["messages"][-1].tool_calls)
    return {"messages": results, "tool_calls": 1, "tokens": _tok(results)}


def force_answer(state: GraphState) -> dict:
    return {"messages": [SystemMessage(
        content="Budget exhausted. Answer with what you have and state "
                "explicitly what could not be verified."
    )]}


# ── 4. Decider：讀 config 上限，比對 state 累積值 ──────────
def route_after_tools(state: GraphState, config: RunnableConfig) -> str:
    lim = _limits(config)
    over = (
        state["tool_calls"] >= lim.max_tool_calls
        or state["tokens"] >= lim.max_tokens
        or now_ms() - state["started_at_ms"] >= lim.max_wall_ms
    )
    if over:
        return "force_answer"
    return "agent"


def route_after_agent(state: GraphState) -> str:
    return "tools" if state["messages"][-1].tool_calls else END


# ── 5. 接線 ──────────────────────────────────────────────
builder = StateGraph(GraphState)
builder.add_node("entry", entry)
builder.add_node("agent", agent)
builder.add_node("tools", tools)
builder.add_node("force_answer", force_answer)

builder.add_edge(START, "entry")
builder.add_edge("entry", "agent")
builder.add_conditional_edges("agent", route_after_agent, {"tools": "tools", END: END})
builder.add_conditional_edges("tools", route_after_tools,
                              {"agent": "agent", "force_answer": "force_answer"})
builder.add_edge("force_answer", END)

graph = builder.compile()
```

---
## 執行

```python
result = await graph.ainvoke(
    {"messages": [HumanMessage(content="...")]},
    config={
        "configurable": {
            "thread_id": tid,
            "budget_limits": route_config.budget.model_dump(),  # 每條 route 給不同預算
        },
        "recursion_limit": 25,     # L1 保險絲，不動
    },
)
```

---
## 流程圖

```text
START → entry (設 started_at_ms, 歸零 counters)
          ↓
        agent ──[有 tool_calls?]──否──→ END
          ↑              │是
          │              ↓
          │            tools (tool_calls +1, tokens +N)
          │              ↓
          └──[超預算?]──否──route_after_tools
                         │是
                         ↓
                   force_answer → END
```

---
## 三個對號入座（回顧）

| 東西 | 放哪 | 為什麼 |
|---|---|---|
| `budget_limits` | **config** | 不變、唯讀 |
| `tool_calls` / `tokens` | **state**，`operator.add` | 會累積，node 回傳增量 |
| `started_at_ms` | **state**，無 reducer | 記一次不動，時間現算不累加 |

---
### 各自的意義

| 欄位 | 值 | 意思 | 單位 |
|---|---|---|---|
| `max_tokens` | `20_000` | 整個 run 最多花 2 萬 token | token |
| `max_wall_ms` | `15_000` | 整個 run 最多跑 15 秒 | 毫秒(ms) |

`max_wall_ms` 的 `ms` = milliseconds(毫秒),`wall` = wall-clock time(牆上時鐘時間,即真實流逝的時間,對比 CPU time)。`15_000` ms = 15 秒。

---
## 為什麼護欄放 `route_after_tools` 而非 node 內

在 conditional edge 判斷,而不是在 tool node 裡 `if over: return`,有兩個好處:

1. **node 保持單純** — tool node 只管執行 tool + 記帳,不摻路由邏輯
2. **force_answer 是獨立節點** — 它能注入那句 "state what could not be verified",而且在 LangSmith 上看得到一個清楚的 `force_answer` span,你一眼知道這次是降級收場

---
## 三個容易漏的點

**`_tok()` 要真的算 token**,不是 `len(str)`。用你 LLM provider 的 usage metadata:

```python
def _tok(resp) -> int:
    # OpenAI/Anthropic 回應通常帶 usage_metadata
    return getattr(resp, "usage_metadata", {}).get("total_tokens", 0)
```
