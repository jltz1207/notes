# Connect to LangGraph host

# setup connection

## Main endpoints

* **Runs**: Atomic agent executions  
* **Threads**: Multi-turn interactions or human in the loop  
* **Store**: Long-term memory

## Setup Connection

```python
from langgraph_sdk import get_client

# Connect via SDK
url_for_cli_deployment = "http://localhost:8123"
client = get_client(url=url_for_cli_deployment)
```

- the `client` variable acts as a remote control for your deployed Docker image. You can use it to create threads, trigger runs, or stream tokens   
- **The SDK** opens a persistent connection channel directly to your **Docker Container** 

# thread lifecycle

# Thread Lifecycle Management 

## Create thread

thread **\=** **await** client**.**threads**.**create()  
thread

```
{'thread_id': '7f71c0dd-768b-4e53-8349-42bdd10e7caf',
 'created_at': '2024-11-14T19:36:08.459457+00:00',
 'updated_at': '2024-11-14T19:36:08.459457+00:00',
 'metadata': {},
 'status': 'idle',
 'config': {},
 'values': None}
```

---

## Get thread

- retrieve info and config (no value)

info \= await client.threads.get(thread\["thread\_id"\])  
info

```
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

---

##  Copy Thread

- copy a fork for an existing thread  
- which keeps the existing thread's history, allow us to create the independent runs

*\# Copy the thread*  
copied\_thread **\=** **await** client**.**threads**.**copy(thread\['thread\_id'\])

*\# Check the state of the copied thread*  
copied\_thread\_state **\=** **await** client**.**threads**.**get\_state(copied\_thread\['thread\_id'\])  
**for** m **in** convert\_to\_messages(copied\_thread\_state\['values'\]\['messages'\]):  
    m**.**pretty\_print()

```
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

- getting different thread\_id

```python
threadId = thread['thread_id']
fork = await client.threads.copy(threadId)
print(f"thread Id - {thread['thread_id']}\n")
print(f"fork Id - {fork['thread_id']}\n")

# thread Id - 019e8dde-5585-7473-8138-d2158308f3dc

# fork Id - d67c663c-1559-4f55-9448-01034631041a
```

---

## Update metadata parameteres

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

---

## Delete threads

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

# State and History Management 

## Get threads History

- 0: latest  
- \-1: oldest  
- a list storing state


*\# Get the history of the thread*  
states **\=** **await** client**.**threads**.**get\_history(thread\['thread\_id'\])

When will each state save to history? After *Every* Node Execution (The Standard Flow). If your graph has three nodes running in sequence (Node\_A → Node\_B → Node\_C), LangGraph will execute Node\_A, merge its outputs into the state, and immediately commit a checkpoint to the database before ever starting Node\_B.

Step 0 oldest history (checkpoint 0) is the preflight:

```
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

---

## Get State

thread2 \= await client.threads.create()  
thread2\_state \= await client.threads.get\_state(thread2\['thread\_id'\])  
thread2\_state

```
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
---

## Update State 

- merge state   
* replace standard variable  
- string, int, …  
* append for annotated list (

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

- update to specific checkpoint (can be used for time travel)

- return config, similar to location receipt

forked\_input **\=** {"messages":   
HumanMessage(content**\=**"Give me a summary of all ToDos that need to be done in the next week.", id**\=**to\_fork\['values'\]\['messages'\]\[0\]\['id'\])  
}

*\# Update the state, creating a new checkpoint in the thread*  
forked\_config **\=** **await** client**.**threads**.**update\_state(  
    thread\["thread\_id"\],  
    forked\_input,  
    checkpoint\_id**\=**to\_fork\['checkpoint\_id'\] 

By default, if you don't provide a checkpoint\_id, LangGraph assumes you want to update the current, latest state.

**The "Forking" Analogy (Git Branches)**

Think of your LangGraph thread history exactly like a Git commit history. Every node execution and every state change is a commit. If an agent took a wrong turn at Step 2, you don't want to try and fix it at Step 5. You want to go back to Step 2, change the input, and start a new timeline.

- Without `checkpoint_id`: You are adding a new commit to the end of the `main` branch.
- With `checkpoint_id`: You are checking out an old commit, changing a file, and creating a forked branch.

Passing the config (like what did in development):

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

Why this works perfectly: Unpacking `config["configurable"]` translates under the hood to explicitly passing `thread_id="..."` and `checkpoint_id="..."`, satisfying the SDK's strict keyword argument requirements and preventing `TypeError` or `KeyError`.

---

## prune 

- **`prune(thread_id, strategy=None)`** Cleans up old checkpoints within a thread while either keeping the latest state intact or clearing out redundant history steps. 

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

- keep one checkpoint only (strategy="recent") 

---

# Thread Search & Metrics 

### search(metadata=None, status=None, limit=None, offset=None)

- This method returns an array of thread objects that match your filters.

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

### count(metadata=None, status=None)

- returns a single integer representing the exact number of threads that match your filters.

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
