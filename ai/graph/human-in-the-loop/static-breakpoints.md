# Human In The Loop

# Static breakpoints

## **Overview of LangGraph Breakpoints**

- In LangGraph, an interruption or breakpoint allows you to pause the graph's execution **before or after a specific node runs**.   
    
- This is a core feature for **"human-in-the-loop"** workflows, where the graph halts to allow a user to approve, edit, or reject the AI's actions (such as approving an email draft or checking a tool's output) before continuing.

## 

## Setting Up Breakpoints 

### 1\. Persistence Initialization

- must have a persistence layer initialized so that the state can be safely stored, paused, and resumed

```python
from langgraph.checkpoint.memory import MemorySaver

# Initialize the checkpointer
checkpointer = MemorySaver()
```

### 2\. Compiling with Breakpoints

- specify where to pause using the **interrupt\_before** / **interrupt\_after** parameters when compiling your graph  
    
- interrupt\_before: Pauses the execution right before entering a specified node.  
- interrupt\_after: Pauses the execution right after a node finishes executing.

```python
# Compile the graph and set a breakpoint
app = workflow.compile(
    checkpointer=checkpointer,
    interrupt_before=["node_name"]  # Replace with your target node
)
```

---

## Interacting with an Interrupted Graph

When a breakpoint is hit, the graph's execution stops, and control is returned to your application or user interface. You can inspect the state and choose how to proceed.

**1. Inspecting the State**

You can retrieve the current state of the graph using the thread configuration, which allows you to inspect what the agent has done so far.

```python
config = {"configurable": {"thread_id": "1"}}
current_state = app.get_state(config)
```

**2. Resuming Execution**

To resume the graph after a breakpoint, you invoke the app using the same configuration. LangGraph retrieves the paused state from the checkpointer and continues execution from the point of interruption.

```python
# To resume, simply call the graph with the same configuration or pass None as the input
for event in app.stream(None, config):
    print(event)
```

### app.stream(None, config)

- pass **None** in input  
- use same **config**

1. **Lookup:** LangGraph looks at the `thread_id` in your `config`.
2. **Recall:** It goes to the `checkpointer` (the memory) and asks, "What was the last thing happening on this thread?"
3. **State Loading:** It sees that the graph was interrupted at a specific node and loads all the variables (the `State`) exactly as they were.
4. **The "None" Input:** By passing `None` as the input, you are telling LangGraph: "Don't start a new task. Just look at the saved state and finish what you started."

---

| Action | Code | What happens? |
| :---- | :---- | :---- |
| **Start New** | app.stream({"input": "hi"}, config) | Creates a new entry in memory and starts from the beginning. |
| **Breakpoint** | *Automatic* | Graph saves progress and stops execution. |
| **Resume** | app.stream(None, config) | Loads the last saved progress and continues from the pause point. |

---

## More Example (production-like)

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
