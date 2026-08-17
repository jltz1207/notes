# Time Travel

## 1\. set up fork thread, update the state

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

- similar to checkout from the init commit and change


## 2\. time travel (resume)

- thread\_id \=\> which thread  
- checkpoint \=\> specific which timing of the thread  
- config \=\> pass userId for usecase in the operation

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

If I set up a fork thread, and change the state of the initial fork\_thread in certain checkpoint, and now I trying to run the stream with this new state, what will happened to the entire history of this fork\_thread\_id,

```
Original Timeline:  [Step -1] ──▶ [Step 0] ──▶ [Step 1] ──▶ [Step 2 (Fork Point)] ──▶ [Step 3 (Old Future)] ──▶ [Step 4 (Old Future)]

New Forked Timeline:                                      └──▶ [Step 2 + Your New State Changes] ──▶ [Step 3 (New Future Streamed Nodes...)]
```

| Target Timeline | Will it lose history? | What happens when you stream? |
| :---- | :---- | :---- |
| **Original Thread** | ❌ **No** | Nothing. It remains frozen exactly how it was, preserving the "newer" part of its history perfectly. |
| **New Forked Thread** | ❌ **No** | It drops the original thread's "newer future", adopts your modified state changes, and starts writing a brand-new history branch from that point forward. |

# Runs

# Creating & Initiating Runs

### stream(thread\_id, assistant\_id, \*, input=None, checkpoint\_id=None, ...)

- The most commonly used run method.   
- It kicks off an execution loop and streams updates back to your client in real-time as a generator.

```python
async for chunk in client.runs.stream(to_fork['metadata']['thread_id'],
                                       'agent',
                                       input=None,
                                       checkpoint_id=forked_config['checkpoint_id'],
                                       stream_mode="values"):
    print(chunk)
```

---

### create(thread\_id, assistant\_id, \*, input=None, checkpoint\_id=None, ...) 

- runs in background  
- won't await for the result's ending, because of running in background

```python
run = await client.runs.create(
    thread["thread_id"], graph_name, input={"messages": [HumanMessage(content=user_input)]}, config=config
)
```

vs 

### wait(thread\_id, run\_id)

Blocks your code execution and waits until a specific background run completes, then returns the final state of that thread.

* **Key Use Case:** Paired with `create()`. If you kick off a background run but suddenly need to block execution until it finishes before moving your script forward.

---

## Managing & Controlling Active Runs

### get(thread\_id, run\_id) 

- return the run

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

---

## list(thread\_id, \*, limit=None, offset=None) 

- Lists out all the runs that have ever been executed or are currently executing on a specific thread.   
- return a list of run

```python
runs = await client.runs.list(thread["thread_id"])
runs
```

---

## cancel(thread\_id, run\_id, \*, wait=False)

- Sends an abort signal to a running graph node, forcing the execution loop to halt immediately.

---

## Advanced & Background Run Queues 

## create\_batch(assistant\_id, inputs: list\[dict\], ...)

- pass an array of inputs and processes them concurrently.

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

## client.runs.search()

- scans your *active compute engine*.  
- It looks across the entire LangGraph server globally to find execution loops matching your status filters. 
