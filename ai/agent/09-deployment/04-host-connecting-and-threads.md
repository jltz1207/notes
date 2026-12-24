---
title: 連線到 LangGraph host 與 Thread 管理
aliases: [langgraph_sdk, get_client, client.threads]
tags: [langgraph, agent, deployment, langgraph-sdk, threads]
created: 2026-08-17
related: ["[[03-deployment-cloud]]", "[[03-time-travel]]", "[[05-host-time-travel-and-runs]]"]
updated: 2026-10-28
---
# 連線到 LangGraph host 與 Thread 管理

## 1. 建立連線

### 1.1 主要的 endpoint

- **Runs**：一次性的 agent 執行。
- **Threads**：多輪互動，或 human-in-the-loop。
- **Store**：long-term memory。

---
### 1.2 連線設定

```python
from langgraph_sdk import get_client

# Connect via SDK
url_for_cli_deployment = "http://localhost:8123"
client = get_client(url=url_for_cli_deployment)
```

- `client` 變數就像部署好的 Docker image 的遙控器：可以用它建立 thread、觸發 run、串流 token。
- **SDK** 會直接對你的 **Docker container** 開一條持續的連線通道。
- port `8123` 是 [03-deployment-cloud.md](03-deployment-cloud.md) <u>Section 2.2</u> 的 `docker-compose.yml` 對外開的 port。

---
## 2. Thread 生命週期管理

### 2.1 建立 thread

```python
thread = await client.threads.create()
thread
```

```text
{'thread_id': '7f71c0dd-768b-4e53-8349-42bdd10e7caf',
 'created_at': '2024-11-14T19:36:08.459457+00:00',
 'updated_at': '2024-11-14T19:36:08.459457+00:00',
 'metadata': {},
 'status': 'idle',
 'config': {},
 'values': None}
```

---
### 2.2 取得 thread

- 取得 info 和 config（沒有 values）。

```python
info = await client.threads.get(thread["thread_id"])
info
```

```text
{'thread_id': '01dc8ddc 5585 7473 8138 d2158308f3dc',
 'created_at': '2026 06 03T14:23:38.887059100:00',
 'updated_at': '2026-06-03T15:59:56.782696+00:00',
 'metadata': {'assistant_id': 'fe096781-5601-53d2-b2f6-0d3403f7e9ca',
              'graph_id': 'agent'},
 'config': {'configurable': {'__after_seconds__': 0,
                             '__request_start_time_ms__': 1780502377142,
                             '__assistant_id__': 'fe096781 5601 53d2 b2f6 0d3403f9ca',
                             'langgraph_auth_permissions': [],
                             'langgraph_auth_user': None,
                             'langgraph_auth_user_id': '',
                             'langgraph_request_id': '0bf62194d 6ec3 4d64 948a 915561b22c7d',
                             'run_id': '019e8e36-33b8-7c97-a18e-bc5121a77d39',
                             'test_id': 'Test'}},
 'error': None,
 'status': 'interrupted'}
```

- 上面輸出有幾個 ID 的 `-` 在原筆記裡就變成了空白，是複製時的損壞，不是 API 的格式。

---
### 2.3 複製 thread（fork）

- 替既有 thread 複製出一個 fork。
- 保留既有 thread 的歷史，讓我們能建立獨立的 run。

```python
# Copy the thread
copied_thread = await client.threads.copy(thread['thread_id'])

# Check the state of the copied thread
copied_thread_state = await client.threads.get_state(copied_thread['thread_id'])
for m in convert_to_messages(copied_thread_state['values']['messages']):
    m.pretty_print()
```

```text
================================ Human Message ================================

Give me a summary of all ToDos.
================================== Ai Message ==================================

Here's a summary of your current ToDo list:

1. **Task:** Finish booking travel to Hong Kong
   **Status:** Not started
   **Deadline:** November 22, 2024
   **Solutions:**
   - Check flight prices on Skyscanner
   - Book hotel through Booking.com
   - Arrange airport transfer
   **Estimated Time to Complete:** 120 minutes

2. **Task:** Call parents back about Thanksgiving plans
   **Status:** Not started
   **Deadline:** None
   **Solutions:**
   - Check calendar for availability
   - Discuss travel arrangements
   - Confirm dinner plans
   **Estimated Time to Complete:** 15 minutes

Let me know if there's anything else you'd like to do with your ToDo list!
================================ Human Message ================================

What ToDo should I focus on first?
================================== Ai Message ==================================

You might want to focus on "Call parents back about Thanksgiving plans" first. It has a shorter estimated time to complete (15 minutes) and doesn't have a specific deadline, so it could be a quick task to check off your list. Once that's done, you can dedicate more time to "Finish booking travel to Hong Kong," which is more time consuming and has a deadline.
```

- fork 會拿到不同的 `thread_id`：

```python
threadId = thread['thread_id']
fork = await client.threads.copy(threadId)
print(f"thread Id - {thread['thread_id']}\n")
print(f"fork Id - {fork['thread_id']}\n")

# thread Id - 019e8dde-5585-7473-8138-d2158308f3dc

# fork Id - d67c663c-1559-4f55-9448-01034631041a
```

---
### 2.4 更新 metadata

```python
# 2. Add or update metadata
# This will merge the dictionary with any existing metadata
await client.threads.update(
    thread_id=thread_id,
    metadata={
        "user_id": "user_abc_123",
        "department": "finance",
        "status": "active_review"
    }
)
print("Metadata successfully attached.")
```

- 會和既有 metadata **合併**，不是覆蓋。

---
### 2.5 刪除 thread

```python
# 2. Delete the thread permanently
await client.threads.delete(thread_id)
print(f"Deleted thread: {thread_id}")

# 3. Prove it's gone by attempting to fetch it
try:
    await client.threads.get(thread_id)
except Exception as e:
    # The LangGraph API will return a 404/Not Found error now
    print(f"Verification successful! Thread no longer exists.")
```

---
## 3. State 與歷史管理

### 3.1 取得 thread 歷史

- 回傳一個存 state 的 list。
- index `0` 是最新的，`-1` 是最舊的。

```python
# Get the history of the thread
states = await client.threads.get_history(thread['thread_id'])
```

每個 state 什麼時候存進歷史？**每個 node 執行完之後**（標準流程）：
- graph 有三個依序執行的 node（`Node_A → Node_B → Node_C`）時，LangGraph 執行 `Node_A`、把輸出合併進 state，然後**在開始 `Node_B` 之前**立刻 commit 一個 checkpoint 到 database。

Step 0 最舊的歷史（checkpoint 0）是 preflight：

```text
{'values': {'user_feedback': [], 'messages': []},
 'next': ['__start__'],
 'tasks': [{'id': '0623ca60-e0e1-bf6b-0794-8882da6d26f0',
            'name': '__start__',
            'path': ['__pregel_pull', '__start__'],
            'error': None,
            'interrupts': [],
            'checkpoint': None,
            'state': None,
            'result': {'messages': [{'id': None,
                                      'name': None,
                                      'type': 'human',
                                      'content': 'Create a website to show the flight ticket in real-time.',
                                      'additional_kwargs': {},
                                      'response_metadata': {}}]}}],
 'metadata': {'step': -1, ...}
```

- preflight 的 `step` 是 `-1`，`values` 還是空的，user 的 input 放在 `__start__` task 的 `result` 裡。

---
### 3.2 取得 state

```python
thread2 = await client.threads.create()
thread2_state = await client.threads.get_state(thread2['thread_id'])
thread2_state
```

```text
{'values': {},
 'next': [],
 'tasks': [],
 'metadata': None,
 'created_at': None,
 'checkpoint': None,
 'parent_checkpoint': None,
 'interrupts': [],
 'checkpoint_id': None,
 'parent_checkpoint_id': None}
```

- 剛建立、還沒跑過的 thread，所有欄位都是空的。

---
### 3.3 更新 state

`update_state` 會**合併** state：
- 一般變數（string、int…）：取代。
- 有 `Annotated` reducer 的 list：append。

例如對 `messages` update 一則 `"Create a website about fitness"` 之後：

```json
"messages": [
  {
    "content": "Create a website to show the flight ticket in real time.",
    "additional_kwargs": {},
    "response_metadata": {},
    "type": "human",
    "name": None,
    "id": "92e2c14f-a0ea-4e79-8055-4a7c5d34915d"
  },
  {
    "content": "Create a website about fitness",
    "additional_kwargs": {},
    "response_metadata": {},
    "type": "human",
    "name": None,
    "id": "6579a3ee-ced5-4e12-a55b-2c3a01ff5a5b"
  }
]
```

更新到特定 checkpoint（可以用來 time travel）：
- 回傳一個 config，類似「位置收據」。

```python
forked_input = {"messages":
    HumanMessage(content="Give me a summary of all ToDos that need to be done in the next week.", id=to_fork['values']['messages'][0]['id'])
}

# Update the state, creating a new checkpoint in the thread
forked_config = await client.threads.update_state(
    thread["thread_id"],
    forked_input,
    checkpoint_id=to_fork['checkpoint_id']
)
```

- 沒給 `checkpoint_id` 時，LangGraph 預設你要更新目前最新的 state。
- 用和原本 message 相同的 `id`，`add_messages` 會**取代**那則 message，而不是 append。

和 Git 的對應：
- **沒有 `checkpoint_id`**：在 `main` branch 尾端加一個新 commit。
- **有 `checkpoint_id`**：checkout 一個舊 commit、改一個檔案、建立一條 fork 出來的 branch。

> agent 在 Step 2 走錯路時，不要試著在 Step 5 修，而是回到 Step 2、改 input、開一條新 timeline。概念見 [03-time-travel.md](../04-persistence/03-time-travel.md)。

**傳 config 的寫法（跟開發時一樣）**

```python
# Assume 'config' is what you got from a previous run or from to_fork['config']
# config = {"configurable": {"thread_id": "...", "checkpoint_id": "..."}}

updated_state = {
    'messages': ["Create a website about fitness"]
}

# Unpack the 'configurable' keys directly as keyword arguments
new_config = await client.threads.update_state(
    values=updated_state,
    **config["configurable"]
)
```

- 為什麼可行：unpack `config["configurable"]` 在底層等於明確傳入 `thread_id="..."` 和 `checkpoint_id="..."`。
  - 符合 SDK 嚴格的 keyword argument 要求，避免 `TypeError` 或 `KeyError`。

---
### 3.4 prune

**`prune(thread_id, strategy=None)`**：清掉 thread 裡的舊 checkpoint，保留最新 state，或清掉多餘的歷史步驟。

```python
# 1. Prune old history to save database overhead costs
summary = await client.threads.prune(thread_id=thread_id, strategy="recent")

# 2. The user can still chat because get_state() still works on the latest checkpoint
return {
    "status": "success",
    "message": "Historical checkpoints optimized.",
    "details": summary
}
```

- `strategy="recent"`：只保留一個 checkpoint。

> [!warning]
> prune 之後舊的 checkpoint 就沒了，不能再 time travel 回去。

---
## 4. Thread 搜尋與統計

### 4.1 `search(metadata=None, status=None, limit=None, offset=None)`

回傳符合 filter 的 thread object array。

```python
active_interrupts = await client.threads.search(
    metadata={"user_id": "User_A"},
    status="interrupted",
    limit=10,
    offset=0
)

print(f"Found {len(active_interrupts)} threads waiting for review:")
for thread in active_interrupts:
    print(f"Thread ID: {thread['thread_id']} | Created: {thread['created_at']}")
```

---
### 4.2 `count(metadata=None, status=None)`

回傳一個整數：符合 filter 的 thread 確切數量。

```python
# Scenario A: Dashboard Monitoring
# Let's count how many threads are currently crashed/stuck in an error state
stuck_threads_count = await client.threads.count(status="error")
print(f"🚨 Alert Panel: There are {stuck_threads_count} threads currently failing.")

# Scenario B: Multi-tenant Usage Tracking
# Count how many total threads a specific user has opened
user_total_threads = await client.threads.count(
    metadata={"user_id": "user_999"}
)
print(f"📊 Usage Tracker: User 999 has created {user_total_threads} threads.")

# Scenario C: Combining Filters
# Count how many threads for a specific company are currently waiting for human approval
pending_approvals = await client.threads.count(
    status="interrupted",
    metadata={"company_id": "enterprise_alpha"}
)
print(f"⏳ Task Manager: Company Alpha has {pending_approvals} threads waiting on human approval.")
```
