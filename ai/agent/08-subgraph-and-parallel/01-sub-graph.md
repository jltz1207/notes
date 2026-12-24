---
title: Sub-Graph
aliases: [subgraph, sub-graph, output schema]
tags: [langgraph, agent, python, subgraph, multi-agent]
created: 2026-08-17
related: ["[[03-multiple-schema]]", "[[02-map-reduce]]"]
updated: 2026-10-28
---
# Sub-Graph

處理複雜問題時，用 Sub-Graph 把較小、專門的 graph 放進 main graph 裡。

---
## 1. 概念：Manager 與 Workers

假設你想讓 AI 寫一份競爭對手薪資的完整報告。

- 交給一個通用的「Agent」，它很可能會搞混、混淆資料，或寫出很糟的報告。
- 改成建一個 **Manager Graph**：
  - Manager 不做事，只看 request，把它 route 給專門的 **Worker Graph**（例如「Researcher Sub-Graph」和「Writer Sub-Graph」）。

> Sub-Graph 就是一個完整 compile 好的 LangGraph，把它當成一般 Node 放進另一個 graph 裡。

---
## 2. Code：巢狀 graph

把 compile 好的 graph 直接 `add_node` 進另一個 graph：

```python
from langgraph.graph import StateGraph, MessagesState, START, END

# ================================================
# 1. BUILD THE SUB-GRAPH (The Worker)
# ================================================
class ResearcherState(MessagesState):
    sources_found: list[str]

research_builder = StateGraph(ResearcherState)
research_builder.add_node("web_search", web_search_node)
research_builder.add_node("database_search", db_search_node)
# ... add edges ...
research_graph = research_builder.compile()  # This is now a fully functioning agent


# ================================================
# 2. BUILD THE PARENT GRAPH (The Manager)
# ================================================
class ManagerState(MessagesState):
    final_report: str

parent_builder = StateGraph(ManagerState)

# THE MAGIC TRICK: We add the entire compiled research_graph as a single node!
parent_builder.add_node("research_department", research_graph)
parent_builder.add_node("writer", writing_node)

parent_builder.add_edge(START, "research_department")
parent_builder.add_edge("research_department", "writer")
parent_builder.add_edge("writer", END)

app = parent_builder.compile()
```

---
## 3. Parent vs Child

- **Child（Sub-Graph）**：任何完整 compile 好、然後被當成另一個 graph 裡的 tool 或 node 使用的 `StateGraph`。
- **Parent（Manager）**：呼叫 `builder.add_node("name", child_graph)` 的那個 `StateGraph`。

> 設計 multi-agent 系統時，Parent 和 Child 必須給完全不同的指示（System Prompt）和 tools。

---
## 4. State 怎麼翻譯

Sub-graph 讓你在 graph 的不同部分建立、管理不同的 state。

- 適合 multi-agent 系統：每個 agent 團隊各有自己的 state。
- 溝通只透過**重疊的 key** 進行。

---
### 4.1 規則一：同一個 graph 內（共用白板）

建一個標準 graph 時，你只定義**一份** State Schema（例如 `ManagerState`）。

- 那個 graph 裡的每一個 node 都共用同一塊白板：
  - **Node A** 執行，在白板寫上 `"is_authorized": True`。
  - **Node B** 醒來，完全看得到 `"is_authorized": True`。
  - **Node C** 醒來，也看得到。

> 同一個 graph 裡，**沒有任何東西會被藏起來或丟掉**。state 只會累積，像一個越長越大的 dict 從頭傳到尾。

---
### 4.2 規則二：跨越邊界（Parent Graph → Sub-Graph）

「丟掉 key」的邏輯**只有**在某個 Node 剛好是一整個 **compile 好的 Sub-Graph** 時才會啟動。

- **Manager Graph** 在 Room 1，有自己的白板（`ManagerState`）。
- **Researcher Sub-Graph** 在 Room 2，有自己的白板（`ResearcherState`）。

確切流程：
1. Manager 在 Room 1，白板上有 `messages` 和 `budget`。
2. Manager 想讓 Researcher 做事。
3. Manager 從門縫塞一張紙到 Room 2。
   - 因為 Researcher 的房間只接受 `messages`，Manager **只**把 `messages` 寫在紙上。
   - `budget` 安全地留在 Manager 的白板上。
4. Researcher 在 Room 2 工作，在自己的白板寫了一堆東西（`sources_found`）。
5. Researcher 做完，要把答案送回 Manager。
6. Researcher 從門縫塞回一張紙，上面只寫 `messages`。
7. Researcher 的房間關閉，白板（連同上面的 `sources_found`）被擦乾淨、銷毀。
8. Manager 讀那張紙，更新自己的主白板。

---
## 5. 專案範例：Log 分析

### 5.1 設計

- 系統接收 log。
- 由不同 agent **同時**執行兩個獨立的子任務：
  - 摘要 log
  - 找出 failure mode
- 這兩個操作分別放在兩個不同的 sub-graph。
- 重疊的 key：`cleaned_logs`（輸入）和 `processed_logs`（兩個 sub-graph 都會寫）。

![Log 分析專案的 graph：__start__ → clean_logs，接著分岔到兩個 subgraph：failure_analysis（get_failures → generate_summary）和 question_summarization（generate_summary → send_to_slack），兩者最後都匯合到 __end__](images/log-analysis-subgraphs.png)

---
### 5.2 實作

Entry graph：

```python
# Entry Graph
class EntryGraphState(TypedDict):
    raw_logs: List[Log]
    cleaned_logs: List[Log]
    fa_summary: str  # This will only be generated in the FA sub-graph
    report: str      # This will only be generated in the QS sub-graph
    processed_logs: Annotated[List[int], add]  # This will be generated in BOTH sub-graphs

def clean_logs(state):
    # Get logs
    raw_logs = state["raw_logs"]
    # Data cleaning raw_logs -> docs
    cleaned_logs = raw_logs
    return {"cleaned_logs": cleaned_logs}

entry_builder = StateGraph(EntryGraphState)
entry_builder.add_node("clean_logs", clean_logs)
entry_builder.add_node("question_summarization", qs_builder.compile())
entry_builder.add_node("failure_analysis", fa_builder.compile())

entry_builder.add_edge(START, "clean_logs")
entry_builder.add_edge("clean_logs", "failure_analysis")
entry_builder.add_edge("clean_logs", "question_summarization")
entry_builder.add_edge("failure_analysis", END)
entry_builder.add_edge("question_summarization", END)

graph = entry_builder.compile()

from IPython.display import Image, display

# Setting xray to 1 will show the internal structure of the nested graph
display(Image(graph.get_graph(xray=1).draw_mermaid_png()))
```

- `processed_logs` 兩個 sub-graph 都會寫，所以要用 `add` reducer，否則平行寫入會衝突。

Summarization sub-graph：

```python
# Summarization subgraph
class QuestionSummarizationState(TypedDict):
    cleaned_logs: List[Log]
    qs_summary: str
    report: str
    processed_logs: List[str]

class QuestionSummarizationOutputState(TypedDict):
    report: str
    processed_logs: List[str]

def generate_summary(state):
    cleaned_logs = state["cleaned_logs"]
    # Add fxn: summary = summarize(generate_summary)
    summary = "Questions focused on usage of ChatOllama and Chroma vector store."
    return {"qs_summary": summary, "processed_logs": [f"summary-on-log-{log['id']}" for log in cleaned_logs]}

def send_to_slack(state):
    qs_summary = state["qs_summary"]
    # Add fxn: report = report_generation(qs_summary)
    report = "foo bar baz"
    return {"report": report}

qs_builder = StateGraph(QuestionSummarizationState, output_schema=QuestionSummarizationOutputState)
qs_builder.add_node("generate_summary", generate_summary)
qs_builder.add_node("send_to_slack", send_to_slack)
qs_builder.add_edge(START, "generate_summary")
qs_builder.add_edge("generate_summary", "send_to_slack")
qs_builder.add_edge("send_to_slack", END)

graph = qs_builder.compile()
display(Image(graph.get_graph().draw_mermaid_png()))
```

Failure Analysis sub-graph：

```python
from IPython.display import Image, display
from langgraph.graph import StateGraph, START, END

# Failure Analysis Sub-graph
class FailureAnalysisState(TypedDict):
    cleaned_logs: List[Log]
    failures: List[Log]
    fa_summary: str
    processed_logs: List[str]

class FailureAnalysisOutputState(TypedDict):
    fa_summary: str
    processed_logs: List[str]

def get_failures(state):
    """ Get logs that contain a failure """
    cleaned_logs = state["cleaned_logs"]
    failures = [log for log in cleaned_logs if "grade" in log]
    return {"failures": failures}

def generate_summary(state):
    """ Generate summary of failures """
    failures = state["failures"]
    # Add fxn: fa_summary = summarize(failures)
    fa_summary = "Poor quality retrieval of Chroma documentation."
    return {"fa_summary": fa_summary, "processed_logs": [f"failure-analysis-on-log-{failure['id']}" for failure in failures]}

fa_builder = StateGraph(state_schema=FailureAnalysisState, output_schema=FailureAnalysisOutputState)
fa_builder.add_node("get_failures", get_failures)
fa_builder.add_node("generate_summary", generate_summary)
fa_builder.add_edge(START, "get_failures")
fa_builder.add_edge("get_failures", "generate_summary")
fa_builder.add_edge("generate_summary", END)

graph = fa_builder.compile()
display(Image(graph.get_graph().draw_mermaid_png()))
```

- 兩個 sub-graph 都用 `output_schema` 限制只回傳 parent 需要的 key（`report` / `fa_summary` + `processed_logs`），內部的 `qs_summary`、`failures` 不會流回 parent。
- output schema 的概念見 [03-multiple-schema.md](../01-graph-basics/03-multiple-schema.md)。
