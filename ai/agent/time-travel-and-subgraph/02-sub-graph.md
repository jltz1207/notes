# Sub-Graph

## To handle complex problem

- Sub-Graphs to put smaller, specialized graphs inside your main graph.

## The Concept: The Manager and the Workers

Imagine you want your AI to write a comprehensive report on competitor salaries.

- If you give this to one generic "Agent," it will likely get confused, mix up data, or just write a terrible report.
- Instead, you build a **Manager Graph**. The Manager doesn't do the work. It looks at the request and routes it to specialized **Worker Graphs** (e.g., a "Researcher Sub-Graph" and a "Writer Sub-Graph").

A Sub-Graph is simply a fully compiled LangGraph that you drop into another graph as if it were just a standard Node.

## Code: Nesting Graphs

- dropped the compiled graph to a graph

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

## Parent vs Child

**The Child (Sub-Graph):** Any `StateGraph` that is fully compiled and then used as a tool or a node inside another graph.

**The Parent (Manager):** The `StateGraph` that calls `builder.add_node("name", child_graph)`.

When you design a multi-agent system, you must give the Parent and the Child completely different instructions (System Prompts) and tools.   
---

## "State" Translates

- shared common key only

**Golden Rule of "State" passing**

**Rule 1: Inside a Single Graph (The Master Whiteboard)**

When you build a standard graph, you define **one** State Schema (e.g., `ManagerState`).

Every single node in that graph shares the exact same "Master Whiteboard."

- **Node A** runs and writes `"is_authorized": True` to the whiteboard.
- **Node B** wakes up. It can see `"is_authorized": True` perfectly.
- **Node C** wakes up. It can also see it.

Inside a single graph, **nothing is ever hidden or disposed of.** The state just accumulates and travels from start to finish as one giant, growing dictionary.

**Rule 2: Crossing the Border (Parent Graph → Sub-Graph)**

The "disposing of keys" logic **only** activates when a Node happens to be an entire **Compiled Sub-Graph**.

Think of it like two different rooms:

- The **Manager Graph** is in Room 1. It has its own whiteboard (`ManagerState`).
- The **Researcher Sub-Graph** is in Room 2. It has its own whiteboard (`ResearcherState`).

Here is the exact flow of what happens:

1. The Manager is in Room 1. Its whiteboard has `messages` and `budget`.
2. The Manager wants the Researcher to do a job.
3. The Manager slides a piece of paper under the door to Room 2. Because the Researcher's room only accepts `messages`, the Manager **only** writes the `messages` on the paper. (The `budget` stays safe on the Manager's whiteboard).
4. The Researcher goes to work in Room 2. It writes a bunch of stuff on its own whiteboard (`sources_found`).
5. When the Researcher is done, it needs to send the answer back to the Manager.
6. The Researcher slides a piece of paper back under the door. It only writes `messages` on it.
7. The Researcher's room is closed, and its whiteboard (with `sources_found` on it) is wiped clean and destroyed.
8. The Manager reads the paper and updates its master whiteboard.

# Advanced

# State

- Sub-graphs allow you to create and manage different states in different parts of your graph.   
- useful for multi-agent systems, with teams of agents that each have their own state. 

\=\> communication is done with over-lapping keys  
---

# Project 

## Design

* I have a system that accepts logs  
* It performs two separate sub-tasks by different agents **(do at the same time)**  
- summarize logs  
- find failure modes  
* I want to perform these two operations in two different sub-graphs.

* overlapped key \=\> **docs**

![graph diagram: __start__ → clean_logs, which branches into failure_analysis (get_failures → generate_summary) and question_summarization (generate_summary → send_to_slack) subgraphs, both converging on __end__][image156]

---

## Implementation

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

[image156]: ../images/image156.png
