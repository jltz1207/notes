# Streaming & Invoke

## Streaming

- aren't just streaming text  
- can stream the steps of the graph, the internal state updates, or the raw tokens from the model

---

## The Five Streaming Modes

| updates | Emits only the state changes (deltas) after each node in your graph runs. |
| :---- | :---- |
| **values** | Emits the *entire* graph state after every single step.  |
| **messages** | Streams the actual raw LLM tokens (the "typing" effect).  |
| **custom** | Allows you to write and emit your own custom events from inside nodes. |
| **debug** | Streams absolute execution traces for testing. |

---

## updates vs values

```
                mode="updates"           mode="values"
node 1  │    {"messages": ["a"]}      {"messages": ["a"]}
node 2  │    {"messages": ["b"]}      {"messages": ["a", "b"]}
node 3  ▼    {"messages": ["c"]}      {"messages": ["a", "b", "c"]}
```

### 1\. update mode

- only tells you **what just changed**. It doesn't repeat everything you already know   
- emits a message every time a **node** finishes executing 

- **Best for:** Debugging or showing a "progress bar" of which tool the agent is currently using.
- **Output:** A dictionary like `{"node_name": {"attribute": "new_value"}}`.

\- \- \- \- \- \- \- \-

### 2\. values mode (default)

- emits the entire state of the graph after every step

- **Best for:** Keeping a UI in sync with the current history.
- **Output:** The complete current state object.

\- \- \- \- \- \- \- \-

### Example Code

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

#### 1\. stream\_mode="**updates**"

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

#### 2\. stream\_mode="**values**"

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

---

## Token Streaming (message mode)

- similar to "ChatGPT typing" effect  
- a **live data pipe** between the LLM and your interface

`messages` mode gives you data *while* a node is still running. 

**1. How "Messages" Mode Works**

When you set `stream_mode="messages"`, LangGraph yields an iterator of **tuples**. Each tuple contains **two parts**:

1. **The Chunk (`BaseMessageChunk`):** A small piece of the message (often just a few characters or a single word).
2. **Metadata:** A dictionary telling you which node generated the token and the ID of the run.

**The Structure of the Tuple**

The tuple consists of `(BaseMessageChunk, Metadata)`.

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

### Code (Typewriter effect)

```python
# Assuming 'graph' is compiled and 'inputs' is your starting message
for chunk, metadata in graph.stream(inputs, stream_mode="messages"):
    # Check if the chunk has content (some chunks only contain metadata)
    if chunk.content:
        # end="" prevents a newline, flush=True forces it to the screen
        print(chunk.content, end="|", flush=True)
```

Note: I used `|` in the print above so you can visually see where each "chunk" starts and ends.

---

## List of Modes

Usually, you don't use *only* message streaming. You combine them to get a full picture of the graph's health:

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

**Common Multi-Mode Combination**

A. `["updates", "messages"]` (The Dynamic Agent Interface): This is the ultimate combination for building modern user interfaces:
- `messages`: Streams individual LLM token chunks live as they are being generated by models inside your nodes.
- `updates`: Streams the final state changes immediately when a node finishes its turn (e.g., updating a variable like `documents_retrieved` or `user_intent`).

\- \- \- \- \- \- \-

B. `["updates", "debug"]` (The Developer Dashboard): Perfect for local development or tracing middleware:
- `updates`: Drives your standard UI logic showing step-by-step progress.
- `debug`: Exposes internal routing decisions, task queues, and graph execution metadata to your console or logging platform without interrupting the user-facing stream.
