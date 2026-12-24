---
title: Static Breakpoints
aliases: [interrupt_before, interrupt_after, static breakpoint]
tags: [langgraph, agent, python, human-in-the-loop, breakpoint]
created: 2026-08-17
related: ["[[01-checkpointer-and-thread-id]]", "[[03-time-travel]]", "[[02-dynamic-breakpoints]]"]
updated: 2026-10-28
---
# Static Breakpoints

## 1. LangGraph Breakpoint 概觀

LangGraph 的 interruption（breakpoint）讓你在**某個 node 執行之前或之後**暫停 graph。

- 這是 **human-in-the-loop** workflow 的核心功能。
- graph 停下來，讓 user 在繼續之前核准、編輯或拒絕 AI 的動作（例如核准一封 email 草稿，或檢查 tool 的輸出）。

---
## 2. 設定 Breakpoint

### 2.1 初始化 persistence

必須先初始化一個 persistence layer，state 才能被安全地儲存、暫停、繼續。

```python
from langgraph.checkpoint.memory import MemorySaver

# Initialize the checkpointer
checkpointer = MemorySaver()
```

- checkpointer 的細節見 [01-checkpointer-and-thread-id.md](../04-persistence/01-checkpointer-and-thread-id.md)。

---
### 2.2 compile 時設定 breakpoint

compile graph 時用 `interrupt_before` / `interrupt_after` 參數指定要在哪裡暫停：
- **`interrupt_before`**：在進入指定 node 之前暫停。
- **`interrupt_after`**：在某個 node 執行完之後暫停。

```python
# Compile the graph and set a breakpoint
app = workflow.compile(
    checkpointer=checkpointer,
    interrupt_before=["node_name"]  # Replace with your target node
)
```

---
## 3. 和被中斷的 graph 互動

碰到 breakpoint 時，graph 停止執行，控制權回到你的 application 或 UI。

- 你可以檢查 state，再決定怎麼繼續。

---
### 3.1 檢查 state

用 thread config 取得 graph 目前的 state，看看 agent 到目前為止做了什麼：

```python
config = {"configurable": {"thread_id": "1"}}
current_state = app.get_state(config)
```

- 要在暫停時修改 state，見 [03-time-travel.md](../04-persistence/03-time-travel.md) <u>Section 5</u>。

---
### 3.2 繼續執行

breakpoint 之後要繼續，用**同一個 config** 呼叫 app。

- LangGraph 從 checkpointer 取出暫停時的 state，從中斷點繼續執行。

```python
# To resume, simply call the graph with the same configuration or pass None as the input
for event in app.stream(None, config):
    print(event)
```

`app.stream(None, config)` 的重點：
- input 傳 **`None`**
- 用**同一個** `config`

背後發生的事：
1. **查找**：LangGraph 看 `config` 裡的 `thread_id`。
2. **回想**：去 checkpointer（記憶）問：「這個 thread 最後在做什麼？」
3. **載入 state**：發現 graph 在某個 node 被中斷，把所有變數（`State`）原封不動地載入。
4. **`None` input**：傳 `None` 是在告訴 LangGraph：「不要開新任務，看存下來的 state，把你開始的事做完。」

| 動作 | Code | 會發生什麼 |
| :---- | :---- | :---- |
| **開始新的** | `app.stream({"input": "hi"}, config)` | 在記憶裡建立新紀錄，從頭開始 |
| **Breakpoint** | *自動* | graph 存下進度，停止執行 |
| **繼續** | `app.stream(None, config)` | 載入最後存的進度，從暫停點繼續 |

---
## 4. 較接近 production 的範例

```python
class State(TypedDict):
    input: str
    draft: str
    status: str

# 2. Define the Node Functions
def step_1_draft(state: State):
    print("\n--- [Node 1] Drafting Response ---")
    # We take the input and create a draft
    return {"draft": f"AI Draft: Hello! You said '{state['input']}'"}

def step_2_send(state: State):
    print("\n--- [Node 2] Sending Response to User ---")
    # This node only runs AFTER human approval
    return {"status": "Message Sent successfully!"}

# 3. Build the Graph
builder = StateGraph(State)

builder.add_node("step_1", step_1_draft)
builder.add_node("step_2", step_2_send)

builder.add_edge(START, "step_1")
builder.add_edge("step_1", "step_2")  # The flow goes from 1 to 2
builder.add_edge("step_2", END)

# 4. Compile with Persistence and Breakpoints
# MemorySaver allows the graph to 'remember' where it paused
memory = MemorySaver()

# We tell the graph to PAUSE before it enters 'step_2'
app = builder.compile(checkpointer=memory, interrupt_before=["step_2"])
```

```python
# --- PART A: Running until the Breakpoint ---
config = {"configurable": {"thread_id": "approval_thread_1"}}
initial_input = {"input": "I need help with my order"}

print("Starting the graph...")
for event in app.stream(initial_input, config):
    print(event)

# --- HUMAN INTERVENTION POINT ---
# At this point, the code above has finished.
# You can now inspect the state to see the draft.
current_state = app.get_state(config)
print(f"\nCURRENT STATE DRAFT: {current_state.values.get('draft')}")
print(f"NEXT NODE WAITING: {current_state.next}")

input("\nPROMPT: Press Enter to 'Approve' and resume the graph...")

# --- PART B: Resuming the Graph ---
# We pass 'None' as the input because the state is already saved in memory
print("\nResuming execution...")
for event in app.stream(None, config):
    print(event)

print("\nFinal State:", app.get_state(config).values)
```

- PART A 跑完後，`current_state.next` 會是 `('step_2',)`：graph 停在 `step_2` 前面等核准。
