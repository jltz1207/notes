---
title: Multiple Schema
aliases: [input schema, output schema, private state]
tags: [langgraph, agent, python, state]
created: 2026-08-17
related: ["[[02-state-schema]]", "[[04-reducers]]"]
updated: 2026-10-28
---
# Multiple Schema

## 1. 一個 graph，三份 schema

- **之前的專案**：所有東西都用同一個 `TypedDict`。
- **專業的 agent**：同一個 graph 用三份不同的 schema。

---
## 2. Input / Output Schema

三份 schema 各自負責：
1. **Internal State**：node 之間互相溝通用的所有雜亂「草稿」變數。
2. **Input Schema**：只包含 *user* 可以提供的欄位（例如只有第一則訊息）。
3. **Output Schema**：只包含 *user* 可以看到的欄位（例如最終答案，把內部邏輯藏起來）。

```python
class InputState(TypedDict):
    question: str

class OutputState(TypedDict):
    answer: str

class OverallState(TypedDict):
    question: str
    answer: str
    notes: str

def thinking_node(state: InputState):
    return {"answer": "bye", "notes": "... his is name is Lance"}

def answer_node(state: OverallState) -> OutputState:
    return {"answer": "bye Lance"}

graph = StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)
graph.add_node("answer_node", answer_node)
graph.add_node("thinking_node", thinking_node)
graph.add_edge(START, "thinking_node")
graph.add_edge("thinking_node", "answer_node")
graph.add_edge("answer_node", END)

graph = graph.compile()

# View
display(Image(graph.get_graph().draw_mermaid_png()))

graph.invoke({"question":"hi"})
```

---
## 3. 為什麼重要

假設你的 Salary Assistant 會依照 payroll database 的可靠程度算出一個「Confidence Score」：

- 內部**需要**這個分數，Manager Node 才能決定要不要找人類幫忙。
- 但你**不想**讓 user 看到「Confidence: 0.62」，可能會讓人困惑，或看起來不專業。

用一份排除 `confidence_score` 的 **Output Schema**，LangGraph 會在把最終 JSON 回傳給 frontend 之前，自動把那個變數「剪掉」。

> API 保持乾淨，內部邏輯保持私密。
