# Reducer

## Reducer

- It is the logic that determines how new data is merged into the existing state.   
- **Without it,** every time a node returned a message, it would overwrite your entire conversation history.

### 1\. The Problem: The "Amnesia" Effect

By default, Python dictionaries (and LangGraph states) follow the Overwrite Rule.  
 If your state has a key called messages, and a node returns {"messages": \[new\_msg\]}, the old list is deleted and replaced by the new one.

### 2\. Solution: **Annotated \+ add\_messages**

- When you define your MessagesState, you use Python's Annotated type to tell LangGraph:  
   "Don't overwrite this\! Instead, use the add\_messages function to combine the old and the new."

- list \-\> a type  
- add\_messages \-\> function reference  
- TypedDict \-\> Inherence, state\["messages"\] instead of state.messages

```python
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages

class MessagesState(TypedDict):
    # The 'Annotated' tag attaches the 'add_messages' instruction to the list
    messages: Annotated[list, add_messages]
```

Annotated: attaching a meta-data (secret note) to that variable. Annotated takes at least two arguments: `Annotated[The Type, The Metadata]`

```python
from typing import Annotated

# A simple example:
age: Annotated[int, "must be positive"] = 25
```

Annotated + add\_messages (in LangGraph):

Think of `Annotated` as a generic label.

- **Standard Python:** `Annotated[int, "this is a comment"]` → The metadata is a string (passive).
- **LangGraph:** `Annotated[list, add_messages]` → The metadata is a **function reference** (active).

When you "compile" your graph, LangGraph scans your `TypedDict`. When it sees a function name in that second slot, it doesn't just treat it as a comment; it **internally maps** that function to that specific key.

add\_messages:

This function is a "**Reducer**." Its job is to take the **Old State** and the **New Update** and return the **Final Result**. Here is exactly how it executes those three rules:

**A. The Unique ID Check (The "Append")**

Every message in LangChain/LangGraph has an `id`.

- If the Node returns a message with `id="msg_5"`, `add_messages` scans the current list.
- If it doesn't see `msg_5`, it simply performs `current_list + [new_message]`.

**B. The ID Match (The "Upsert")**

This is the most powerful part.

- If your list already has a message with `id="msg_2"`, and your Node returns a *new* message with `id="msg_2"`, `add_messages` **replaces** the old one in its current position.
- **Why is this useful?** This allows you to "re-write" history. If your AI makes a mistake and you want to fix that specific message without deleting the rest of the conversation, you just send an update with the same ID.

**C. The Polymorphic Input (The "Merging")**

`add_messages` is very flexible. It can accept:

- A single `BaseMessage` object.
- A list of messages `[msg1, msg2]`.
- A dictionary update `{"messages": [msg1]}`. It automatically flattens these into a single clean list for you.

FLOW:

1. **Node A** finishes its work. It returns `{"messages": [AI_Response]}`.
2. **LangGraph** looks at the `MessagesState` definition.
3. It sees that the `messages` key is **Annotated** with `add_messages`.
4. **LangGraph** calls `add_messages(current_state_list, new_AI_Response)`.
5. The result of that function becomes the **New State**.
6. **Node B** starts and receives this updated list.

### Full Implementation Code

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

# Custom Reducer

# Custom Reducers

- In the previous lessons, you used `add_messages` (the smart append) and `operator.add` (the dumb append). But real-world agents often need to **filter**, **deduplicate**, or **delete** data. 

## Problem: The "Infinite Pile"

If you use `operator.add` for every research task, your state eventually looks like this:
`["Data A", "Data B", "Data A", "Data C"]`.
This wastes tokens and confuses the LLM. We need a way to tell LangGraph: "Don't just add; merge intelligently."

## ---

## Scenario A: Overwriting (The Replacement Strategy)

 

- you don’t want keep history, only want the latest state  
- default approach, no reducer needed

## Scenario B: Merging Dictionaries (The Update Strategy)

- If you are passing configuration or metadata, you often want to merge new keys into an existing dictionary rather than overwriting the whole thing

## ---

## Creating a Custom Reducer

A Reducer is just a Python function that takes two inputs:

1. **`existing`**: The current value in the State.  
2. **`new`**: The value being returned by a Node.

**Returning result** \=\> new state

### Example \- List State 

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

### Example \- Dict State 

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

### Example \- Keep the highest mark

```python
def keep_highest(existing: int, incoming: int) -> int:
    return max(existing, incoming)

class State(TypedDict):
    high_score: Annotated[int, keep_highest]
```

### Example \- Deduplicate \+ Merge List

```python
def unique_append(existing: list, incoming: list) -> list:
    # Combine lists and convert to set to remove duplicates, then back to list
    return list(set(existing + incoming))

class State(TypedDict):
    user_ids: Annotated[list[str], unique_append]
```

---

Reducers run *every time* a node returns a value for that key. If you have a node that returns a value for a key with a reducer, ensure the `incoming_value` matches the type that your reducer expects, or you will trigger a runtime error.

```python
def keep_highest(existing: int, incoming: int) -> int:
    return max(existing, incoming)

class State(TypedDict):
    high_score: Annotated[int, keep_highest]
```
