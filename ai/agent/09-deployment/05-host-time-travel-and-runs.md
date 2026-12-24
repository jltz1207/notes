---
title: 透過 host API 做 Time Travel 與管理 Runs
aliases: [client.runs, multitask_strategy, background run]
tags: [langgraph, agent, deployment, langgraph-sdk, time-travel, runs]
created: 2026-08-17
related: ["[[03-time-travel]]", "[[04-host-connecting-and-threads]]", "[[03-deployment-cloud]]", "[[06-host-stores]]"]
updated: 2026-10-28
---
# 透過 host API 做 Time Travel 與管理 Runs

- time travel 的概念（checkpoint、fork、`update_state`）見 [03-time-travel.md](../04-persistence/03-time-travel.md)；這裡只講透過 `langgraph_sdk` client 怎麼做。

---
## 1. Time Travel

### 1.1 建立 fork thread，更新 state

```python
threadId = thread['thread_id']
copied_thread = await client.threads.copy(threadId)
copied_history = await client.threads.get_history(copied_thread['thread_id'])
to_fork = copied_history[-2]  # oldest history
to_fork
updated_state = {
    'messages': ["Create a website about fitness"]
}
forked_config = await client.threads.update_state(
    to_fork['metadata']['thread_id'],
    updated_state,
    checkpoint_id=to_fork['checkpoint_id']
)
forked_config
```

- 類似從最初的 commit checkout 出來再修改。
- `copied_history[-1]` 是 preflight（見 [04-host-connecting-and-threads.md](04-host-connecting-and-threads.md) <u>Section 3.1</u>），所以取 `[-2]`。

---
### 1.2 Time travel（resume）

- `thread_id` → 哪個 thread
- `checkpoint_id` → 那個 thread 的哪個時間點
- `config` → 傳 `user_id` 給執行中要用到的地方

```python
config = {"configurable": {"user_id": "Test"}}
async for chunk in client.runs.stream(to_fork['metadata']['thread_id'],
                                       'agent',
                                       input=None,
                                       config=config,
                                       checkpoint_id=forked_config['checkpoint_id'],
                                       stream_mode="values"):
    print(chunk)
```

---
### 1.3 fork 之後，歷史會怎樣

問題：建了一個 fork thread、在某個 checkpoint 改了 state，然後用這個新 state 跑 stream，這個 fork thread 的整段歷史會怎樣？

```text
Original Timeline:  [Step -1] ──▶ [Step 0] ──▶ [Step 1] ──▶ [Step 2 (Fork Point)] ──▶ [Step 3 (Old Future)] ──▶ [Step 4 (Old Future)]

New Forked Timeline:                                      └──▶ [Step 2 + Your New State Changes] ──▶ [Step 3 (New Future Streamed Nodes...)]
```

| 目標 timeline | 會失去歷史嗎？ | stream 時會發生什麼 |
| :---- | :---- | :---- |
| **原本的 thread** | ❌ **不會** | 什麼都不會發生。維持原樣凍結，「較新」的那段歷史完整保留 |
| **新的 fork thread** | ❌ **不會** | 捨棄原本 thread 的「較新的未來」，採用你修改過的 state，從那個點開始寫一條全新的歷史分支 |

---
## 2. Runs：建立與啟動

### 2.1 `stream(thread_id, assistant_id, *, input=None, checkpoint_id=None, ...)`

- 最常用的 run method。
- 啟動一個執行 loop，以 generator 的形式即時把更新串流回 client。

```python
async for chunk in client.runs.stream(to_fork['metadata']['thread_id'],
                                       'agent',
                                       input=None,
                                       checkpoint_id=forked_config['checkpoint_id'],
                                       stream_mode="values"):
    print(chunk)
```

---
### 2.2 `create(thread_id, assistant_id, *, input=None, checkpoint_id=None, ...)`

- 在背景執行。
- 因為在背景跑，不會 await 結果結束。

```python
run = await client.runs.create(
    thread["thread_id"], graph_name, input={"messages": [HumanMessage(content=user_input)]}, config=config
)
```

---
### 2.3 `wait(thread_id, run_id)`

和 `create()` 相對：擋住你的 code，等某個背景 run 完成，然後回傳那個 thread 的最終 state。

- **主要用途**：搭配 `create()`。
  - 啟動了背景 run，但突然需要在 script 繼續之前，先等它跑完。

---
## 3. 管理與控制執行中的 Run

### 3.1 `get(thread_id, run_id)`

回傳那個 run：

```python
run = await client.runs.create(
    thread["thread_id"], graph_name, input={"messages": [HumanMessage(content=user_input)]}, config=config
)
print(await client.runs.get(thread["thread_id"], run["run_id"]))
```

```json
{
  "run_id": "019e92d1-e20c-7e62-b152-610cb354f460",
  "thread_id": "019e92d1-bd4d-72c0-a2ea-9f2105ca64de",
  "assistant_id": "fe096781-5601-53d2-b2f6-0d3403f7e9ca",
  "created_at": "2026-06-04T13:28:08.974572+00:00",
  "updated_at": "2026-06-04T13:28:29.899429+00:00",
  "status": "success",
  "metadata": {"assistant_id": "fe096781-5601-53d2-b2f6-0d3403f7e9ca"},
  "kwargs": {
    "input": {
      "messages": [
        {
          "id": None,
          "name": None,
          "type": "human",
          "content": "Create a website to show the flight ticket in real-time",
          "additional_kwargs": {},
          "response_metadata": {}
        }
      ]
    },
    "config": {
      "configurable": {
        "thread_id": "019e92d1-bd4d-72c0-a2ea-9f2105ca64de",
        "graph_id": "agent",
        "langgraph_request_id": "4ea6b6d5-6125-4a6c-82b6-2701524ef237",
        "user_id": "Test",
        "__request_start_time_ms__": 1780579688972,
        "__after_seconds__": 0,
        "langgraph_auth_user": None,
        "langgraph_auth_permissions": [],
        "assistant_id": "fe096781-5601-53d2-b2f6-0d3403f7e9ca",
        "langgraph_auth_user_id": "",
        "run_id": "019e92d1-e20c-7e62-b152-610cb354f460"
      },
      "metadata": {
        "created_by": "system",
        "assistant_id": "fe096781-5601-53d2-b2f6-0d3403f7e9ca"
      }
    },
    "context": {"user_id": "Test"},
    "command": None,
    "stream_mode": ["values"],
    "interrupt_before": None,
    "interrupt_after": None,
    "webhook": None,
    "feedback_keys": None,
    "temporary": False,
    "subgraphs": False,
    "resumable": False,
    "checkpoint_during": True,
    "durability": "async"
  },
  "multitask_strategy": "enqueue"
}
```

- `multitask_strategy: "enqueue"`：同一個 thread 已經有 run 在跑時，新的 run 會排隊（double-texting 的處理策略，見 [03-deployment-cloud.md](03-deployment-cloud.md) <u>Section 1</u>）。

---
### 3.2 `list(thread_id, *, limit=None, offset=None)`

- 列出某個 thread 上曾經執行過、或正在執行的所有 run。
- 回傳 run 的 list。

```python
runs = await client.runs.list(thread["thread_id"])
runs
```

---
### 3.3 `cancel(thread_id, run_id, *, wait=False)`

- 對執行中的 graph node 送出中止訊號，強迫執行 loop 立刻停下。

---
## 4. 進階：背景 Run 佇列

### 4.1 `create_batch(assistant_id, inputs: list[dict], ...)`

- 傳入一個 input array，並行處理它們。

```python
# 1. Prepare your array of inputs (e.g., 3 separate customer reviews)
bulk_reviews = [
    {"review_text": "I absolutely love this product! 10/10."},
    {"review_text": "It broke within two days of normal use. Horrible quality."},
    {"review_text": "It is okay, nothing special. Shipping was quite slow."}
]

# 2. Kick off all runs simultaneously
# This creates 3 distinct threads and starts processing them concurrently
batch_runs = await client.runs.create_batch(
    assistant_id="sentiment-analyst",
    inputs=bulk_reviews
)

# 3. Print out the tracking receipts for each background job
print(f"Successfully queued {len(batch_runs)} background runs:")
for run in batch_runs:
    print(f"Run ID: {run['run_id']} | Thread ID: {run['thread_id']} | Status: {run['status']}")
```

---
### 4.2 `client.runs.search()`

- 掃描*正在運作的運算引擎*。
- 在整個 LangGraph server 全域範圍內，找出符合 status filter 的執行 loop。
