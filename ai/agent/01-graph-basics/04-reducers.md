---
title: Reducer
aliases: [LangGraph reducer, operator.add, add_messages]
tags: [langgraph, agent, python, state, reducer]
created: 2026-08-17
related: ["[[03-multiple-schema]]", "[[01-node-signatures]]", "[[01-checkpointer-and-thread-id]]"]
updated: 2026-10-28
---
# Reducer

Reducer 是決定「新資料怎麼併進既有 state」的邏輯。

- **沒有它**的話，每次 node 回傳一則 message，都會把整個對話歷史覆蓋掉。

---
## 1. 問題：「失憶」效應

Python dict（以及 LangGraph state）預設遵守**覆蓋規則**：

- 如果 state 有一個 key 叫 `messages`，node 回傳 `{"messages": [new_msg]}`。
- 舊的 list 會被刪掉，換成新的那個。

---
## 2. 解法：`Annotated` + `add_messages`

定義 `MessagesState` 時，用 Python 的 `Annotated` type 告訴 LangGraph：
「不要覆蓋這個！改用 `add_messages` function 把舊的和新的合起來。」

- `list` → 一個 type
- `add_messages` → function reference
- `TypedDict` → 繼承，所以用 `state["messages"]` 而不是 `state.messages`

```python
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages

class MessagesState(TypedDict):
    # The 'Annotated' tag attaches the 'add_messages' instruction to the list
    messages: Annotated[list, add_messages]
```

---
### 2.1 Annotated 是什麼

`Annotated` 是替變數附加一段 metadata（一張「秘密小紙條」）。

- 它至少接收兩個 argument：`Annotated[The Type, The Metadata]`。

```python
from typing import Annotated

# A simple example:
age: Annotated[int, "must be positive"] = 25
```

在 LangGraph 裡，`Annotated` 可以看成一個通用標籤：
- **標準 Python**：`Annotated[int, "this is a comment"]` → metadata 是一個 string（被動）。
- **LangGraph**：`Annotated[list, add_messages]` → metadata 是一個 **function reference**（主動）。

compile graph 時，LangGraph 會掃描你的 `TypedDict`：
- 看到第二格是 function 名稱時，不會只把它當註解。
- 而是在**內部把那個 function 對應到那個 key**。

---
### 2.2 add_messages 的三條規則

`add_messages` 就是一個 **Reducer**：接收 **Old State** 和 **New Update**，回傳 **Final Result**。

**A. Unique ID 檢查（「Append」）**

LangChain / LangGraph 的每則 message 都有 `id`。
- node 回傳一則 `id="msg_5"` 的 message 時，`add_messages` 會掃描目前的 list。
- 沒看到 `msg_5`，就單純執行 `current_list + [new_message]`。

**B. ID 相符（「Upsert」）**

這是最強大的部分。
- list 裡已經有 `id="msg_2"` 的 message，而 node 回傳一則*新的* `id="msg_2"` message 時，`add_messages` 會在原位置**取代**舊的那則。
- **為什麼有用？** 這讓你可以「改寫」歷史。
  - AI 犯錯時，你想修正那一則 message 又不刪掉其餘對話，只要送一個相同 ID 的 update 即可。

**C. 多型輸入（「Merging」）**

`add_messages` 很彈性，可以接收：
- 單一 `BaseMessage` object。
- 一串 message `[msg1, msg2]`。
- 一個 dict update `{"messages": [msg1]}`。

> 它會自動把這些攤平成一個乾淨的 list。

---
### 2.3 執行流程

1. **Node A** 做完工作，回傳 `{"messages": [AI_Response]}`。
2. **LangGraph** 查看 `MessagesState` 的定義。
3. 發現 `messages` key 被 **Annotated** 了 `add_messages`。
4. **LangGraph** 呼叫 `add_messages(current_state_list, new_AI_Response)`。
5. 這個 function 的結果變成 **New State**。
6. **Node B** 開始執行，收到更新後的 list。

---
### 2.4 完整實作

```python
from langgraph.graph import StateGraph, MessagesState, START, END
from langchain_core.messages import HumanMessage, AIMessage

# --- STEP 1: Define your State ---
# MessagesState already contains: messages: Annotated[list[BaseMessage], add_messages]
class MyGraphState(MessagesState):
    # You can add custom keys here if you want
    user_name: str

# --- STEP 2: Define Nodes that operate on the state ---
def assistant_node(state: MyGraphState):
    # ACCESSING: We look at the list of messages
    chat_history = state["messages"]
    last_user_message = chat_history[-1].content

    print(f"The AI is thinking about: {last_user_message}")

    # UPDATING: We return a NEW message.
    # Because of the reducer, this will be APPENDED, not overwrite the list.
    return {"messages": [AIMessage(content=f"Hello {state['user_name']}, I heard you say: {last_user_message}")]}

# --- STEP 3: Build the Graph ---
builder = StateGraph(MyGraphState)
builder.add_node("assistant", assistant_node)
builder.add_edge(START, "assistant")
builder.add_edge("assistant", END)

graph = builder.compile()

# --- STEP 4: Execute ---
initial_input = {
    "messages": [HumanMessage(content="What's up?")],
    "user_name": "Jason"
}

final_state = graph.invoke(initial_input)

# Check the list size
print(f"Total messages in list: {len(final_state['messages'])}")
# Output will be 2: The original HumanMessage + the new AIMessage
```

---
## 3. Custom Reducer

前面用過 `add_messages`（聰明的 append）和 `operator.add`（單純的 append）。

- 但實際的 agent 常常需要**過濾**、**去重**或**刪除**資料。

---
### 3.1 問題：「無限堆積」

每個 research task 都用 `operator.add` 的話，state 最後會長這樣：
`["Data A", "Data B", "Data A", "Data C"]`

- 浪費 token，也會讓 LLM 混亂。
- 需要一個方法告訴 LangGraph：「不要只是加上去，要聰明地合併。」

---
### 3.2 兩種常見情境

**情境 A：覆蓋（取代策略）**
- 不想保留歷史，只要最新的 state。
- 這是預設行為，不需要 reducer。

**情境 B：合併 dict（更新策略）**
- 傳遞 config 或 metadata 時，通常想把新的 key 併進既有 dict，而不是整個覆蓋。

---
### 3.3 寫一個 Custom Reducer

Reducer 就是一個接收兩個 input 的 Python function：
1. **`existing`**：State 裡目前的值。
2. **`new`**：Node 回傳的值。

> 回傳的結果就是新的 state。

**範例：List State（去重並保留順序）**

```python
from typing import Annotated, List
from typing_extensions import TypedDict

def reduce_unique_findings(existing: List[str], new: List[str]) -> List[str]:
    """Combines two lists and removes duplicates."""
    # We use a set to find unique items, then convert back to list
    combined = (existing or []) + (new or [])
    return list(dict.fromkeys(combined))  # Preserves order while deduplicating

class ResearchState(TypedDict):
    # Map the custom function to the key
    findings: Annotated[List[str], reduce_unique_findings]
```

**範例：Dict State**

```python
from typing import TypedDict, Annotated

# Define a custom reducer function
def merge_configs(existing: dict, incoming: dict) -> dict:
    # Update the existing dict with the new keys
    return {**existing, **incoming}

class State(TypedDict):
    # Use the custom function here
    config: Annotated[dict, merge_configs]
```

**範例：保留最高分**

```python
def keep_highest(existing: int, incoming: int) -> int:
    return max(existing, incoming)

class State(TypedDict):
    high_score: Annotated[int, keep_highest]
```

**範例：去重 + 合併 List**

```python
def unique_append(existing: list, incoming: list) -> list:
    # Combine lists and convert to set to remove duplicates, then back to list
    return list(set(existing + incoming))

class State(TypedDict):
    user_ids: Annotated[list[str], unique_append]
```

> [!warning]
> Reducer 在 node **每次**回傳該 key 的值時都會執行。node 回傳的 `incoming` 值必須符合 reducer 預期的型別（例如上面 `keep_highest` 預期 `int`），否則會觸發 runtime error。
