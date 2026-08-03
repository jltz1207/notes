# Edit State (TimeTravel)

## Edit Graph State in during breakpoint

**1. The "Pause and Inspect" Pattern**

The notebook demonstrates how to use **Breakpoints** (specifically `interrupt_before`) to halt the graph. When the graph hits a breakpoint, it doesn't just stop; it saves its entire `State` to your checkpointer (like your Postgres database).

- **Purpose:** To give the human a chance to look at the "draft" in the state before any expensive or permanent action is taken.

**2. `update_state`: The Manual Override**

This is the "Edit" part of the title. The notebook shows how to use the `graph.update_state()` method.

- **How it works:** While the graph is paused, you can pass a dictionary to `update_state`. LangGraph will merge this dictionary into the existing state.
- **Example:** If the agent drafted an SQL query with a typo, the human can call `update_state(config, {"query": "CORRECTED SQL"})` before resuming.

**3. State "Time Travel" (Forking)**

The notebook introduces the idea that you can update the state of *any* previous thread.

- If you don't like the direction an agent is taking, you can go back to a previous checkpoint, update the state with new instructions, and "fork" the conversation in a better direction.

## Code

```python
# 1. See what the agent is planning
current_state = app.get_state(config)

# 2. Manually change a value in the memory
app.update_state(config, {"messages": [HumanMessage(content="Actually, do X instead of Y")]})

# 3. [RESUME] You call the graph with `None` as the input to tell it:
# Continue using the memory I just edited.
app.invoke(None, config)
```
