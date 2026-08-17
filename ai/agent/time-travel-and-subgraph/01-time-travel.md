# Time-Travel

## Time Travel

- treat AI execution history like a Git Repository  
- can rewind, fix mistakes  
    
- Every time your graph completes a step, a "snapshot" is saved into your database  
- Time travel is simply the process of loading one of those **older snapshots** instead of the latest one.

Think of your agent's execution like a **Git repository**.

- **A Checkpoint** is a `commit`. It stores the exact state of all variables (messages, counts, status) at that moment.
- **The Thread** is the `branch`.
- **Time Travel** is `git checkout [commit_hash]`.

Concept: Timeline. Checkpointer saves a snapshot after every single node. This creates a timeline of `checkpoint_id`s.

**Time Travel Flow**

1. Look at the timeline (the history).
2. Grab the specific `checkpoint_id` of the moment *before* the mistake happened.
3. Pass that ID back into the graph.

### Usecase: Read-Write Time travel

```python
# The standard config just points to the thread (the latest moment in time)
config = {"configurable": {"thread_id": "jason_123"}}

# --- STEP 1: Get the History ---
# get_state_history returns a list of all snapshots, from NEWEST to OLDEST
history = list(app.get_state_history(config))

print(f"Total snapshots in history: {len(history)}")

# Let's say history[0] is the mistake.
# history[1] is the state right before the mistake.
past_snapshot = history[1]
past_config = past_snapshot.config  # This contains the magical checkpoint_id!

print(f"Rewinding to Checkpoint: {past_config['configurable']['checkpoint_id']}")

# --- STEP 2: Replay from the Past ---
# By passing the PAST config into invoke, LangGraph ignores the present.
# It loads the old state and runs the graph forward from that exact moment.
app.invoke(None, past_config)
```

---

## Checkpoint Properties

### checkpoint\_id

- a timeframe UUID  
- represent a specific frame in time  
- 

### checkpoint\_ns

- namespace pointer  
- tells the system exactly which sub-agent was talking when the checkpoint was made 

- If the main routing graph is executing, the namespace is empty: `""`.
- If the main graph passes control to a specialized `Billing_Agent` sub-graph, the namespace changes to track that path: `"Billing_Agent"`.
- If the Billing Agent calls an even deeper nested `Invoice_Validator` sub-graph, the namespace stacks like a directory tree: `"Billing_Agent:Invoice_Validator"`.

---

## Two ways to time travel

**A. Replaying (The Audit)**

You want to see exactly what the agent was "thinking" at Step 3 of a 10-step conversation.

- **How:** You use `graph.get_state_history(config)` to get a list of all past checkpoints.
- **Why:** Perfect for debugging. If an agent made a mistake in Step 10, you can go back to Step 2 to see if the original plan was flawed.

**B. Forking (The "What-If" Scenario)**

You want to go back to a previous point, change the state, and start a **new timeline**.

- **The Workflow:**
  1. Find the `checkpoint_id` for the point in time you want to change.
  2. Use `graph.update_state(config, {"key": "new_value"}, as_node="some_node")`.
  3. This creates a **new checkpoint** that branches off the old one.
  4. Call `graph.invoke(None, config)` to resume from that new branch.

---

## Code 

### (A) Viewing the history

\# This returns an iterator of all past states  
for state in graph.get\_state\_history(config):  
    print(f"Node: {state.next} | Checkpoint: {state.config\['configurable'\]\['checkpoint\_id'\]}")  
    print(f"State Values: {state.values}")  
    print("-" \* 20\)

### (B) Branching from the Past (rewinding)

\# 1\. Grab a specific old config from history  
old\_config \= list(graph.get\_state\_history(config))\[3\].config 

```json
{
    "configurable": {
        "thread_id": "lance_session_123",
        "checkpoint_id": "1ef5d2b3-7649-6b40-a123-bc98ef71024a",
        "checkpoint_ns": ""
    }
}
```

\# 2\. Update that specific moment in time  
graph.update\_state(old\_config, {"messages": \[HumanMessage(content="Change of plans\!")\]})

\# 3\. Resume from THAT moment  
\# LangGraph knows to follow the new branch  
graph.invoke(None, old\_config)

---
