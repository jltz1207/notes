# Time-Travel

## Time Travel

- treat AI execution history like a Git Repository  
- can rewind, fix mistakes  
    
- Every time your graph completes a step, a "snapshot" is saved into your database  
- Time travel is simply the process of loading one of those **older snapshots** instead of the latest one.

![][image147]

| Concept: Timeline Checkpointer saves a snapshot after every single node. This creates a timeline of `checkpoint_id`s.  Time Travel Flow ![][image98] |
| :---- |

### Usecase: Read-Write Time travel

![][image101]

---

## Checkpoint Properties

### checkpoint\_id

- a timeframe UUID  
- represent a specific frame in time  
- 

### checkpoint\_ns

- namespace pointer  
- tells the system exactly which sub-agent was talking when the checkpoint was made 

![][image148]

---

## Two ways to time travel

![][image149]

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

![][image150]

\# 2\. Update that specific moment in time  
graph.update\_state(old\_config, {"messages": \[HumanMessage(content="Change of plans\!")\]})

\# 3\. Resume from THAT moment  
\# LangGraph knows to follow the new branch  
graph.invoke(None, old\_config)

---

[image98]: ../images/image98.png
[image101]: ../images/image101.png
[image147]: ../images/image147.png
[image148]: ../images/image148.png
[image149]: ../images/image149.png
[image150]: ../images/image150.png
