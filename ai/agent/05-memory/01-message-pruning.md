---
title: Message Pruning
aliases: [trim_messages, RemoveMessage, message pruning]
tags: [langgraph, agent, python, context-window, pruning, summarization]
created: 2026-08-17
related: ["[[02-memory-store]]", "[[02-langgraph-json-and-agent]]", "[[03-context-budget-in-apps]]"]
updated: 2026-10-28
---
# Message Pruning

## 1. 為什麼要管理 state 大小

需要實作一個「維護」策略，否則 state 會一直變大：
- token 成本增加
- AI 忘記對話的開頭

---
## 2. 三種主要做法

### 2.1 RemoveMessage（推薦）

LangGraph 提供一個內建 helper 叫 **`RemoveMessage`**。

- 不用自己手動管理 list，而是對 state 歷史送出一個「刪除」指令。
- state 用 `add_messages` 時，它預期收到一個 list。
  - 如果你給它一個 **`RemoveMessage` instance**，而且 `id` 和歷史裡某則 message 相符，LangGraph 就會把那則 message 從 state 刪掉。

實作步驟：
1. 在 graph 加一個「Cleanup」node。
2. 在那個 node 裡檢查 `messages` list 的長度。
3. 超過上限，就回傳指向最舊 message 的 `RemoveMessage` object。

```python
from langchain_core.messages import RemoveMessage

def cleanup_node(state):
    messages = state["messages"]
    # If we have more than 10 messages, delete the oldest ones
    if len(messages) > 10:
        # Create a list of deletion instructions for the oldest messages
        delete_instructions = [
            RemoveMessage(id=m.id) for m in messages[:-10]
        ]
        return {"messages": delete_instructions}
    return {"messages": []}  # Do nothing
```

完整的 graph（agent → 超過 10 則才 route 到 cleanup，保留最後 5 則）：

```python
from typing import Annotated, TypedDict
from operator import add

from langchain_core.messages import BaseMessage, HumanMessage, RemoveMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

# 1. Define your State with the 'add_messages' reducer
class State(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# 2. Define the main worker node (e.g., an LLM interaction)
def agent_node(state: State):
    # Simulate an AI response
    response = "This is a dummy response."
    return {"messages": [response]}

# 3. Define the cleanup node
# This node doesn't need to "know" the limit, it just receives
# the removal instructions if the conditional edge routes here.
def cleanup_node(state: State):
    messages = state["messages"]

    # We want to keep the last 5 messages
    messages_to_keep = 5

    if len(messages) > messages_to_keep:
        # Create RemoveMessage objects for every message we want to delete
        # We slice the list to target everything except the last 5
        delete_instructions = [
            RemoveMessage(id=m.id) for m in messages[:-messages_to_keep]
        ]
        return {"messages": delete_instructions}

    return {"messages": []}

# 4. Define the conditional edge logic
def should_prune(state: State):
    # If messages exceed 10, route to cleanup, otherwise go to END
    if len(state["messages"]) > 10:
        return "cleanup"
    return END

# 5. Build the graph
builder = StateGraph(State)

builder.add_node("agent", agent_node)
builder.add_node("cleanup", cleanup_node)

builder.add_edge(START, "agent")

# The conditional edge decides where to go after the agent finishes
builder.add_conditional_edges(
    "agent",
    should_prune,
    {
        "cleanup": "cleanup",
        END: END
    }
)

# After cleanup is done, move to END
builder.add_edge("cleanup", END)

graph = builder.compile()

# Example usage:
# config = {"configurable": {"thread_id": "1"}}
# graph.invoke({"messages": [HumanMessage(content="Hello")]}, config=config)
```

---
### 2.2 Summarization Pattern

對話更長時，單純刪 message（如上）代表 AI 完全失去那段 context。

- 比較好的架構是在 state 裡保留一個 `summary` 欄位。

流程：
1. **Node A（對話）**：負責聊天。
2. **Node B（Summarizer）**：*定期*執行（例如每 5 輪）。
   - 拿目前的 `messages`。
   - 請 LLM「summarize this conversation」。
   - 把摘要存進 state 新的 `summary` key。
   - 再送出 `RemoveMessage` 指令，刪掉所有已被摘要的 message，只留下摘要和最近幾輪。

```python
# 1. Update State to include a summary field
class State(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    summary: str

# 2. Define the Summarizer Node
def summarize_conversation(state: State):
    # Retrieve messages
    messages = state["messages"]

    # If we have a summary, we incorporate it into the prompt
    summary = state.get("summary", "")

    # Logic to build a summary (simplified for example)
    # You would typically call an LLM here: model.invoke(prompt)
    new_summary = f"Summary of previous conversation: {summary} + [New interactions]"

    # Create deletion instructions for all messages except the last 2
    # (We keep the last 2 so the agent has recent context)
    delete_instructions = [
        RemoveMessage(id=m.id) for m in messages[:-2]
    ]

    return {"summary": new_summary, "messages": delete_instructions}

# 3. Define the routing logic
def should_continue_or_summarize(state: State):
    # If messages are > 10, go to summarizer
    if len(state["messages"]) > 10:
        return "summarize"
    return "agent"
```

```python
# 4. Building the Graph
builder = StateGraph(State)
builder.add_node("agent", lambda state: {"messages": ["AI response"]})
builder.add_node("summarize", summarize_conversation)

builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", should_continue_or_summarize)
builder.add_edge("summarize", "agent")  # Return to agent after summarizing

graph = builder.compile()
```

---
### 2.3 trim_messages

`trim_messages` 是一個「過濾器」，放在 LLM 呼叫的正前方，確保只送出歷史裡最相關、最近的部分。

- 這段 code **不會**刪掉你的歷史。
- `trim_messages` 只是為那一次 LLM 呼叫建立一個**暫時的** list。

```python
from langchain_core.messages import trim_messages

# Node
def chat_model_node(state: MessagesState):
    messages = trim_messages(
                state["messages"],
                max_tokens=100,
                strategy="last",
                token_counter=ChatOpenAI(model="gpt-4o"),
                allow_partial=False,
        )
    return {"messages": [llm.invoke(messages)]}

# Build graph
builder = StateGraph(MessagesState)
builder.add_node("chat_model", chat_model_node)
builder.add_edge(START, "chat_model")
builder.add_edge("chat_model", END)
graph = builder.compile()

# View
display(Image(graph.get_graph().draw_mermaid_png()))
```

參數拆解：
- **`state["messages"]`**：graph state 裡原始的「唯一真實來源」，包含 thread 開始以來的每一則 message。
- **`max_tokens=100`**：你的「預算」。trimmer 會一直砍 message，直到總 token 數 ≤ 100。
- **`strategy="last"`**：保留**最近**的 message。從 list 尾端往前算，直到預算用完。
- **`token_counter=ChatOpenAI(...)`**：不同 model 算 token 的方式不同（例如 GPT-4o vs. Claude）。
  - 傳入 model instance，LangChain 就能用那個 model 專屬的 encoder 準確計算 message 大小。
- **`allow_partial=False`**：安全設定。
  - `False`：只放**完整**的 message。一則 message 20 tokens、預算只剩 10 tokens 時，會丟掉*整則* message。
  - `True`：可能會把一則長 message 切一半，塞進預算。

---
## 3. 該選哪一個

| Feature | `RemoveMessage`（Windowing） | Summarization |
| :---- | :---- | :---- |
| **複雜度** | 簡單 | 複雜（需要 summarizer node） |
| **Context** | 只保留最近的歷史 | 透過摘要保留長期 context |
| **用途** | 短期任務 | 長期 chatbot / Agent |

更廣義的 context window 處理策略比較：

| 指標 | A. Sliding Window（FIFO） | B. Dynamic Summarization | C. Context Pruning | D. RAG / Vector Retrieval |
| :---- | :---- | :---- | :---- | :---- |
| **實作工作量** | 非常低 | 中等 | 中到高 | 高 |
| **Token / API 成本** | **最低**（可預測） | **較高**（多了摘要呼叫） | 低到中 | **中等**（Embedding + Vector DB） |
| **Latency 影響** | 零額外 latency | 摘要時增加 latency | 處理 overhead 極小 | 增加 retrieval latency（~50–300ms） |
| **資訊保留** | 差（硬性丟掉舊輪次） | 好（保留高層概念） | 選擇性（規則保留、細節砍掉） | **最高**（保留相關細節） |
| **Context drift 風險** | 高（忘記規則 / system context） | 中（摘要隨時間偏移） | 低（system prompt 固定） | 低到中 |
| **最適合** | 短暫的 chat session | 多輪任務執行 | Agentic workflow / 重度使用 tool 的 app | 知識庫與巨量文件 |

---
## 4. Pruning 的架構 best practice

- **不要每一步都 prune**：在每次 node 轉換都跑檢查或 summarizer 很貴。
  - 用 **Conditional Edge**，只在 `len(state['messages']) > N` 時才跑 cleanup node。
- **保留 system prompt**：prune message 時，絕對不要刪掉第一則 system message，AI 需要保留它的指示。
  - 一律確認 slice 邏輯或 `RemoveMessage` 邏輯會略過 message list 的 index `0`。
- **可見性**：用 **LangSmith** 視覺化 pruning node 執行後的 state。
  - code 是真的在刪 message，還是不小心把刪除指令 append 進歷史，常常不容易看出來。
  - 檢查 Studio trace 裡的 `messages` list，就能確認大小是不是真的在變小。
