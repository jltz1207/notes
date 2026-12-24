---
title: Streaming 與 Invoke
aliases: [stream, astream, invoke, stream_mode]
tags: [langgraph, agent, python, streaming]
created: 2026-08-17
related: ["[[02-astream-events]]", "[[06-async-iterators-and-generators]]"]
updated: 2026-10-30
---
# Streaming 與 Invoke

LangGraph 的 streaming 不只是串流文字，還可以串流：
- graph 的執行步驟
- 內部的 state 更新
- model 的原始 token

---
## 1. 五種 streaming mode

| Mode | 輸出什麼 |
| :---- | :---- |
| **updates** | 每個 node 執行完後，只輸出 state 的變動（delta） |
| **values** | 每一步之後輸出*整個* graph state |
| **messages** | 串流 LLM 的原始 token（「打字」效果） |
| **custom** | 讓你在 node 裡寫出並送出自訂 event |
| **debug** | 串流完整的執行 trace，用於測試 |

---
## 2. updates vs values

```text
                mode="updates"           mode="values"
node 1  │    {"messages": ["a"]}      {"messages": ["a"]}
node 2  │    {"messages": ["b"]}      {"messages": ["a", "b"]}
node 3  ▼    {"messages": ["c"]}      {"messages": ["a", "b", "c"]}
```

**① updates mode**
- 只告訴你**剛剛改了什麼**，不重複你已經知道的東西。
- 每個 **node** 執行完就送出一次。
- **最適合**：debug，或顯示 agent 目前正在用哪個 tool 的「進度條」。
- **輸出**：像 `{"node_name": {"attribute": "new_value"}}` 這樣的 dict。

**② values mode（預設）**
- 每一步之後送出整個 graph state。
- **最適合**：讓 UI 和目前的歷史保持同步。
- **輸出**：完整的目前 state object。

---
### 2.1 範例

```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
import operator

# 1. Define the State
class State(TypedDict):
    # 'operator.add' allows us to append to the list rather than overwrite it
    count: int
    logs: Annotated[list[str], operator.add]

# 2. Define the Nodes
def increment_node(state: State):
    print("---Executing Increment---")
    return {"count": state["count"] + 1}

def logger_node(state: State):
    print("---Executing Logger---")
    return {"logs": ["Increment was performed"]}

# 3. Build the Graph
builder = StateGraph(State)
builder.add_node("counter", increment_node)
builder.add_node("logger", logger_node)

builder.add_edge(START, "counter")
builder.add_edge("counter", "logger")
builder.add_edge("logger", END)

graph = builder.compile()
```

`stream_mode="updates"`：

```python
initial_state = {"count": 0, "logs": []}

print("STREAMING UPDATES:")
for chunk in graph.stream(initial_state, stream_mode="updates"):
    print(chunk)

# --- OUTPUT ---
# ---Executing Increment---
# {'counter': {'count': 1}}
# ---Executing Logger---
# {'logger': {'logs': ['Increment was performed']}}
```

`stream_mode="values"`：

```python
print("\nSTREAMING VALUES:")
for chunk in graph.stream(initial_state, stream_mode="values"):
    print(chunk)

# --- OUTPUT ---
# {'count': 0, 'logs': []}  <-- Initial State (START)
# ---Executing Increment---
# {'count': 1, 'logs': []}  <-- State after 'counter'
# ---Executing Logger---
# {'count': 1, 'logs': ['Increment was performed']}  <-- State after 'logger'
```

- `values` 多了一筆 START 時的初始 state；`updates` 只有兩筆 node 的 delta。

---
## 3. Token streaming（messages mode）

類似「ChatGPT 打字」效果，是 LLM 和介面之間的一條**即時資料管線**。

- `messages` mode 在 node *還在執行時*就給你資料。

---
### 3.1 messages mode 怎麼運作

設 `stream_mode="messages"` 時，LangGraph 會 yield 一個 **tuple** 的 iterator。每個 tuple 有**兩部分**，結構是 `(BaseMessageChunk, Metadata)`：
1. **Chunk（`BaseMessageChunk`）**：message 的一小塊（通常只有幾個字元或一個字）。
2. **Metadata**：一個 dict，告訴你哪個 node 產生了這個 token，以及 run 的 ID。

```python
# Conceptual Sample of the tuple structure
(
    AIMessageChunk(content="Hello", id="run-abc-123", ...),
    {
        "langgraph_node": "agent",
        "langgraph_step": 2,
        "checkpoint_id": "...",
        "thread_id": "jason_codespace_01"
    }
)
```

---
### 3.2 Code（打字機效果）

```python
# Assuming 'graph' is compiled and 'inputs' is your starting message
for chunk, metadata in graph.stream(inputs, stream_mode="messages"):
    # Check if the chunk has content (some chunks only contain metadata)
    if chunk.content:
        # end="" prevents a newline, flush=True forces it to the screen
        print(chunk.content, end="|", flush=True)
```

輸出（示意，未實測；假設 `inputs = {"messages": [("user", "Hi!")]}`，`agent` node 回覆 "Hello! How can I help you today?"）：

```text
Hello|!| How| can| I| help| you| today|?|
```

- 每個 `|` 前面就是一個 chunk 的 `content`：通常是一個 token，像 `" How"` 連前面的空白一起送出。
- 整段是一行慢慢長出來，不是一次印出：`end="|"` 不換行，`flush=True` 讓每個 chunk 一收到就顯示。
- chunk 怎麼切由 model 的 tokenizer 決定，換 model 切法會不同；只有 tool call、沒有文字的 chunk 會被 `if chunk.content` 濾掉，不會印出空的 `|`。

- 上面 print 用 `|` 分隔，是為了肉眼看出每個「chunk」從哪裡開始、到哪裡結束。

---
## 4. 同時用多個 mode

通常不會*只*用 message streaming，而是組合多個 mode，掌握 graph 的完整狀況：

```python
# The "Pro" way to stream
stream_config = {"stream_mode": ["updates", "messages"]}

for mode, data in graph.stream(inputs, **stream_config):
    if mode == "updates":
        print(f"\n[Status: Node {list(data.keys())[0]} is working...]")
    elif mode == "messages":
        chunk, meta = data
        if chunk.content:
            print(chunk.content, end="", flush=True)
```

- 傳 list 時，每次 yield 的是 `(mode, data)`，要先看 `mode` 再拆 `data`。

常見組合：

**A. `["updates", "messages"]`（動態 agent 介面）**

建構現代 UI 的終極組合：
- `messages`：node 裡的 model 一產生 LLM token chunk，就即時串流出來。
- `updates`：node 一結束就立刻串流最終的 state 變動（例如更新 `documents_retrieved` 或 `user_intent` 這類變數）。

**B. `["updates", "debug"]`（開發者 dashboard）**

適合本地開發或 tracing middleware：
- `updates`：驅動標準 UI 邏輯，顯示逐步進度。
- `debug`：把內部 routing 決策、task queue、graph 執行 metadata 送到 console 或 logging 平台，不干擾面向 user 的 stream。

- 更細粒度的 event 串流見 [02-astream-events.md](02-astream-events.md)。
