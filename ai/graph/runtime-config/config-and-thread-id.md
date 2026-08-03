# LangGraph 整合

# config

# thread\_id

## How Checkpointers Save and Load Snapshots 

A **checkpointer** (such as `MemorySaver` for local testing or `PostgresSaver` for production) saves a complete state snapshot (a **Checkpoint**) at every step ("superstep") in the graph's execution.

When you pass `thread_id` inside `config["configurable"]`, the checkpointer uses it as a database primary/partition key to group all state history for that conversation.

![][image1]

## Code

![][image2]

[image1]: ../images/image1.png
[image2]: ../images/image2.png
