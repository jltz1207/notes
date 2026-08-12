# LangGraph 整合

# config

# thread\_id

## How Checkpointers Save and Load Snapshots 

A **checkpointer** (such as `MemorySaver` for local testing or `PostgresSaver` for production) saves a complete state snapshot (a **Checkpoint**) at every step ("superstep") in the graph's execution.

When you pass `thread_id` inside `config["configurable"]`, the checkpointer uses it as a database primary/partition key to group all state history for that conversation.

```
Database / Memory Checkpoint Store

 THREAD: "session_101"
 ├── Checkpoint 1 (Step 0): {"messages": [HumanMessage("Hello")]}
 ├── Checkpoint 2 (Step 1): {"messages": [..., AIMessage("Hi!")]}
 └── Checkpoint 3 (Step 2): {"messages": [..., AIMessage("How help?")]}

 THREAD: "session_102"
 └── Checkpoint 1 (Step 0): {"messages": [HumanMessage("Order status")]}
```

## Code

```python
checkpointer = MemorySaver()
app = workflow.compile(checkpointer=checkpointer)

# Turn 1: Start thread "user_chat_001"
config_a = {"configurable": {"thread_id": "user_chat_001"}}
app.invoke({"messages": [("human", "My name is Alice.")]}, config=config_a)

# Turn 2: Resume thread "user_chat_001"
# The checkpointer reads thread_id="user_chat_001", loads the latest state,
# and the agent remembers Alice's name.
response = app.invoke({"messages": [("human", "what is my name?")]}, config=config_a)
```
