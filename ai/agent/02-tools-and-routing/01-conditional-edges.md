---
title: Conditional Edges
aliases: [conditional edge, add_conditional_edges, routing function]
tags: [langgraph, agent, python, routing, react]
created: 2026-08-17
related: ["[[02-tools]]"]
updated: 2026-10-28
---
# Conditional Edges

## 1. Conditional Edge 是什麼

Conditional edge 是 graph 裡的「決策者」。

- Edge 會呼叫一個 **Routing Function**，查看目前的 `State` 然後決定：*「AI 說了 X，就去 Tools；說了 Y，就去 End。」*

---
## 2. Code

```python
from typing import Annotated, Literal
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

# 1. Define the State
class State(TypedDict):
    # Annotated ensures messages are appended, not overwritten
    messages: Annotated[list, add_messages]

# 2. Define the Router Function
# This function decides the 'Next Step' based on the AI's output
def router(state: State) -> Literal["tools", "__end__"]:
    # Retrieve the very last message from the conversation history
    last_message = state["messages"][-1]

    # Check if the LLM generated any 'tool_calls'
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        # If the AI wants to use a tool, return the string matching our node name
        return "tools"

    # Otherwise, tell LangGraph to finish the conversation
    return END
```

```python
# 3. Setup the Graph Builder
builder = StateGraph(State)

# 4. Add the Nodes (The workers)
# 'assistant' is usually your LLM node, 'tool_node' executes the Python code
builder.add_node("assistant", call_model_node)
builder.add_node("tool_node", execute_tools_node)

# 5. Connect the Dots
builder.add_edge(START, "assistant")

# Add the Conditional Logic (The Router)
builder.add_conditional_edges(
    "assistant",  # The decision starts AFTER the assistant finishes
    router,       # The logic function we wrote above
    {
        "tools": "tool_node",  # If router returns "tools", go to tool_node
        "__end__": END         # If router returns "__end__", stop
    }
)

# Remember: If we go to tools, we MUST loop back to the assistant to summarize
builder.add_edge("tool_node", "assistant")

# 6. Compile
graph = builder.compile()
```

---
### 2.1 說明

- **`Literal["tools", "__end__"]`**：type hint，告訴編輯器（和 LangGraph）哪些 string 是合法選項。
  - 避免你不小心回傳 `"tool"` 這種 typo。
- **出口的內部名稱是 `"__end__"`**：
  - code 裡用常數 `END` 時，Python 實際上只是把 string `"__end__"` 傳給系統。
- **`hasattr(...)`**：LLM 有時會回傳純 string。
  - 用 `hasattr` 檢查（或檢查 message 是不是 `AIMessage`），確保找 `tool_calls` 時 code 不會 crash。

---
## 3. ReAct

ReAct 是 **Reasoning + Acting** 的縮寫，把一般 chatbot 變成自主的「Agent」。

---
### 3.1 一般 AI 的問題

以前 AI 有兩種各自獨立、混不太起來的模式：

- **純推理（Chain of Thought）**：AI 可以「一步一步想」解數學題，但不能在真實世界*做*任何事，被困在文字框裡。
- **純行動**：可以給 AI tools，但它會不經規劃就盲猜要用哪個 tool；tool 失敗時，AI 就直接 crash。

---
### 3.2 解法：ReAct

ReAct 的研究者發現：人類不會只行動，也不會只坐著想，而是兩者在一個連續 loop 裡交替。

ReAct 強迫 AI 遵守嚴格的三步循環：
1. **Thought**：分析目前狀況並擬定計畫。
2. **Action**：依照計畫執行一個 tool。
3. **Observation**：查看 tool 回傳的原始結果。

然後回到第 1 步（「既然我知道了 X，下一個想法是什麼？」）。

---
### 3.3 範例

問 AI：*「巴黎天氣如何？我該穿什麼？」*

**沒有 ReAct（AI 慌了）**：「我沒有即時網路，所以無法告訴你巴黎的天氣。」

**有 ReAct（AI 解題）**：
- **Thought 1**：user 想知道巴黎天氣。我不知道，需要先用 Weather Tool。
- **Action 1**：`call_weather_tool(location="Paris")`
- **Observation 1**：`Result: 15°C and Raining.`
- **Thought 2**：天氣拿到了。接下來回答第二部分：穿什麼。15°C 加下雨代表要外套和雨傘。資訊已經足夠回答 user。
- **Action 2**：`Final Answer to User.`

---
### 3.4 對應到 LangGraph 架構

| ReAct 概念 | LangGraph 元件 | 做什麼 |
| :---- | :---- | :---- |
| **Thought & Action** | `assistant_node` | LLM 查看 state，產生 `tool_call` |
| **循環檢查** | `tools_condition`（Router） | 檢查：「AI 有沒有採取行動？有就 route 到 Tools，沒有就 route 到 End。」 |
| **Observation** | `tool_node` | 執行 Python function，把結果加進 `MessagesState` |
| **Loop** | Tools → Assistant 的 edge | 強迫 AI 看 observation，產生下一個「Thought」 |
