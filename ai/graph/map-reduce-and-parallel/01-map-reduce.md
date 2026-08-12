# Map-Reducer

# Map-Reduce

**Problem**

- if your Manager Graph wants to research Apple, Google, and Microsoft, it has to do it in a for loop. It researches Apple, waits... then Google, waits... then Microsoft. If each takes 10 seconds, you wait 30 seconds.

**With Map-Reduce (Parallel Workers)**

- the Manager launches three independent Sub-Graphs at the exact same millisecond. They all run simultaneously, and the total wait time is just 10 seconds.

---

## Fan-Out and Fan-In (Concept)

**The Map (Fan-Out):** The Manager looks at a list of tasks and "maps" each task to a brand new, temporary clone of the Worker Sub-Graph.

**The Reduce (Fan-In):** The Manager waits for all the clones to finish. As they finish, their individual reports are "reduced" (merged) back into a single list on the Manager's whiteboard.

**Abstract Concept**

- Fan-Out: "You, make the Steak\! You, make the Salad\! You, make the Soup\!" You have "fanned out" the work.

- The Processing: All three chefs are cooking **simultaneously**.  
    
- Fan-In: You stand at the counter with a tray. You wait. At minute 5, the Salad chef puts the salad on the tray. At minute 10, both the Steak chef and Soup chef put their dishes on the tray. You have **"fanned in" the separate results back into a single, complete meal**.

---

## Implementation (Code)

```python
import operator
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.constants import Send

# ================================================
# 1. DEFINE THE STATES
# ================================================
class ManagerState(TypedDict):
    competitors: list[str]
    # 'operator.add' is a built-in Python reducer that combines lists together.
    # We need this so the clones don't overwrite each other's reports!
    final_reports: Annotated[list[str], operator.add]

class WorkerState(TypedDict):
    competitor: str  # The worker only receives ONE competitor name

# ================================================
# 2. THE WORKER (The Clone)
# ================================================
def research_worker(state: WorkerState):
    target = state["competitor"]
    print(f"  [Worker Clone] 🚀 Starting research on: {target}")

    # Simulate hard work...
    report = f"Deep dive report on {target}."

    # It returns its report, which the Manager's reducer will catch and append
    return {"final_reports": [report]}
```

```python
# ================================================
# 3. THE MANAGER'S ROUTER (The Fan-Out)
# ================================================
def distribute_tasks(state: ManagerState):
    print(f"[Manager] 📋 Fanning out {len(state['competitors'])} tasks in parallel...")

    # Instead of a normal edge, we return a list of Send commands!
    # This spawns one 'research_worker' clone for EVERY competitor in the list.
    return [Send("research_worker", {"competitor": comp}) for comp in state["competitors"]]

# ================================================
# 4. BUILD THE GRAPH
# ================================================
builder = StateGraph(ManagerState)
builder.add_node("research_worker", research_worker)

# THE MAGIC ROUTE: We use a conditional edge right from the START.
# It runs 'distribute_tasks', which fires off the Send commands.
builder.add_conditional_edges(START, distribute_tasks, ["research_worker"])
builder.add_edge("research_worker", END)

app = builder.compile()

# ================================================
# 5. EXECUTION
# ================================================
initial_input = {
    "competitors": ["Apple", "Google", "Microsoft"]
}

print("\n--- STARTING MAP-REDUCE ---")
final_state = app.invoke(initial_input)

print("\n--- FINAL RESULTS GATHERED ---")
for report in final_state["final_reports"]:
    print(f"✅ {report}")
```

```
--- STARTING MAP-REDUCE ---
[Manager] 🚀 Fanning out 3 tasks in parallel...
  [Worker Clone] 🚀 Starting research on: Apple
  [Worker Clone] 🚀 Starting research on: Google
  [Worker Clone] 🚀 Starting research on: Microsoft

--- FINAL RESULTS GATHERED ---
✅ Deep dive report on Apple.
✅ Deep dive report on Google.
✅ Deep dive report on Microsoft.
```

operator.add: a reducer (merge state). It appends (concatenates) the new data to old data. If the state is a list, operator.add performs list concatenation (list 1 + list 2).

| No Reducer | `old_state = new_state` | Only the most recent node's output is kept. |
| :---- | :---- | :---- |
| With `operator.add` | `old_state += new_state` | The new output is tacked onto the end of the existing list. |

Implement Example:

**If you didn't have `operator.add`:** The last worker to finish would "win." If Google finished last, your `final_reports` would just be `["Deep dive report on Google"]`. The reports from Apple and Microsoft would be deleted/overwritten.

**With `operator.add`:** As each worker finishes, it "adds" its report to the list. LangGraph manages the traffic, ensuring that `["Report A"] + ["Report G"] + ["Report M"]` results in a complete list of all 3 reports.

operator.add vs add\_messages:

`operator.add`: This is a "dumb" adder. It literally just does `list1 + list2`. It is perfect for simple strings, integers (where it performs 1 + 1 = 2), or basic lists of data.

`add_messages`: This is a "smart" adder designed specifically for AI `BaseMessage` objects. It doesn't just append; it checks for **Message IDs**. If it sees a message with an ID that already exists in the state, it **updates** the old message instead of appending a duplicate.

`Send` is a special instruction that tells LangGraph: "Don't just move to this node; create a brand-new, isolated instance of it." Two Arguments:
- `"research_worker"`: The name of the node you want to wake up
- `{"competitor": comp}`: The specific "briefcase" of data you are handing to *that specific clone*.

Code breakdown:

```python
return [Send("research_worker", {"competitor": comp}) for comp in state["competitors"]]
```

This is a **List Comprehension**. If `state["competitors"]` contains `["Apple", "Google", "Microsoft"]`, this line actually returns a list of **three** distinct instructions:

1. `Send("research_worker", {"competitor": "Apple"})`
2. `Send("research_worker", {"competitor": "Google"})`
3. `Send("research_worker", {"competitor": "Microsoft"})`

When LangGraph receives a list of `Send` objects, it triggers the **Fan-Out** mechanism. It looks at its available resources and launches all three nodes **simultaneously**.

What does Send do:
- state isolation
- parallel execution
- automatic join (merge response)

Deep Dive to distribute_tasks, add_conditional_edge

```python
# This line tells the graph:
# "After START, run distribute_tasks.
# Whatever it returns will determine which 'research_worker' nodes to spawn."
builder.add_conditional_edges(START, distribute_tasks, ["research_worker"])
```

The graph starts. It hits the conditional edge. Runs "distribute_tasks" (Decision) function returns `[ Send(...), Send(...), Send(...) ]`. LangGraph sees this list and says: "Okay, I'm not just moving to one node. I am spawning three parallel instances of the 'research_worker' node."

Why use a "Conditional" edge? A standard `add_edge(START, "research_worker")` is a static command. It can only ever point to one single destination.

A **Conditional Edge** is required for Map-Reduce because the number of workers is **dynamic**.

- If the user asks for 2 competitors, `distribute_tasks` returns 2 `Send` objects.
- If the user asks for 10 competitors, `distribute_tasks` returns 10 `Send` objects.

Next Move: Only when all instances triggered by the `Send` have reached a finished state does the graph advance to the next super-step (the "Reduce" node).

# advanced

## Map-reduce

- Map-reduce operations are essential for efficient **task decomposition** and **parallel processing**.

### Two phases

**(1) Map** \- Break a task into smaller sub-tasks, processing each sub-task in parallel.

**(2) Reduce** \- Aggregate the results across all of the completed, parallelized sub-tasks.

---

# Joke Project

## Design

(1) `Map` - Create a set of jokes about a topic.

(2) `Reduce` - Pick the best joke from the list.

* jokes will be added to the list (operator.add)


---

## Implementation

### \# Prompt

| from langchain\_openai import ChatOpenAI *\# Prompts we will use* subjects\_prompt \= """Generate a list of 3 sub-topics that are all related to this overall topic: {topic}.""" joke\_prompt \= """Generate a joke about {subject}""" best\_joke\_prompt \= """Below are a bunch of jokes about {topic}. Select the best one\! Return the ID of the best one, starting 0 as the ID for the first joke. Jokes: \\n\\n  {jokes}""" *\# LLM* model \= ChatOpenAI(model\="gpt-4o", temperature\=0) |
| :---- |

### \# State

- OverallState has a jokes prop (storing all jokes content)

| import operator from typing import Annotated from typing\_extensions import TypedDict from pydantic import BaseModel class Subjects(BaseModel):     subjects: list\[str\] class BestJoke(BaseModel):     id: int      class OverallState(TypedDict):     topic: str     subjects: list     jokes: Annotated\[list, operator.add\]     best\_selected\_joke: str  |
| :---- |

### \# \[Node\] 

- Generate subjects for jokes  
- Generate jokes  
- Best jokes selection

|  def generate\_topics(state: OverallState):     prompt \= subjects\_prompt.format(topic\=state\["topic"\])     response \= model.with\_structured\_output(Subjects).invoke(prompt)     return {"subjects": response.subjects} class JokeState(TypedDict):     subject: str class Joke(BaseModel):     joke: str def generate\_joke(state: JokeState):     prompt \= joke\_prompt.format(subject\=state\["subject"\])     response \= model.with\_structured\_output(Joke).invoke(prompt)     return {"jokes": \[response.joke\]}   def best\_joke(state: OverallState):     jokes \= "\\n\\n".join(state\["jokes"\])     prompt \= best\_joke\_prompt.format(topic\=state\["topic"\], jokes\=jokes)     response \= model.with\_structured\_output(BestJoke).invoke(prompt)     return {"best\_selected\_joke": state\["jokes"\]\[response.id\]}  |
| :---- |

### \# Send

- automatically parallelize joke generation  
- with any state (rather than OverallState)

| from langgraph.types import Send def continue\_to\_jokes(state: OverallState):     return \[Send("generate\_joke", {"subject": s}) for s in state\["subjects"\]\]  |
| :---- |

### \# Compile

| from IPython.display import Image from langgraph.graph import END, StateGraph, START *\# Construct the graph: here we put everything together to construct our graph* graph \= StateGraph(OverallState) graph.add\_node("generate\_topics", generate\_topics) graph.add\_node("generate\_joke", generate\_joke) graph.add\_node("best\_joke", best\_joke) graph.add\_edge(START, "generate\_topics") graph.add\_conditional\_edges("generate\_topics", continue\_to\_jokes, \["generate\_joke"\]) graph.add\_edge("generate\_joke", "best\_joke") graph.add\_edge("best\_joke", END) *\# Compile the graph* app \= graph.compile() Image(app.get\_graph().draw\_mermaid\_png())  |
| :---- |

