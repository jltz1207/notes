# Map-Reducer

# Map-Reduce

**Problem**

- if your Manager Graph wants to research Apple, Google, and Microsoft, it has to do it in a for loop. It researches Apple, waits... then Google, waits... then Microsoft. If each takes 10 seconds, you wait 30 seconds.

**With Map-Reduce (Parallel Workers)**

- the Manager launches three independent Sub-Graphs at the exact same millisecond. They all run simultaneously, and the total wait time is just 10 seconds.

---

## Fan-Out and Fan-In (Concept)

![][image160]

**Abstract Concept**

- Fan-Out: "You, make the Steak\! You, make the Salad\! You, make the Soup\!" You have "fanned out" the work.

- The Processing: All three chefs are cooking **simultaneously**.  
    
- Fan-In: You stand at the counter with a tray. You wait. At minute 5, the Salad chef puts the salad on the tray. At minute 10, both the Steak chef and Soup chef put their dishes on the tray. You have **"fanned in" the separate results back into a single, complete meal**.

---

## Implementation (Code)

![][image161]  
![][image162]  
![][image163]

| operator.add a reducer (merge state) it appends (concatenates) the new data to old data. If the state is a list, operator.add performs list concatenation (list 1 \+ list 2\) ![][image164] Implement Example ![][image165] operator.add vs add\_messages ![][image166]  |
| :---- |

| Send  is a special instruction that tells LangGraph: "Don't just move to this node; create a brand-new, isolated instance of it." Two Argument: “research\_worker”: The name of the node you want to wake up {"competitor": comp}: The specific "briefcase" of data you are handing to *that specific clone*.  Code breakdown ![][image167] What does Send do state isolation parallel execution automatic join (merge response) |
| :---- |

| Deep Dive to distribute\_tasks, add\_conditional\_edge  \# This line tells the graph:  \# "After START, run distribute\_tasks.  \# Whatever it returns will determine which 'research\_worker' nodes to spawn." builder.add\_conditional\_edges(START, distribute\_tasks, \["research\_worker"\])  The graph starts. It hits the conditional edge. runs “distrubute\_tasks” (Decision) function returns \[ Send(...), Send(...), Send(...) \] LangGraph sees this list and says:  "Okay, I'm not just moving to one node. I am spawning three parallel instances of the 'research\_worker' node." Why use a "Conditional" edge?  A standard add\_edge(START, "research\_worker") is a static command. It can only ever point to one single destination.  ![][image168] Next Move Only when all instances triggered by the `Send` have reached a finished state does the graph advance to the next super-step (the "Reduce" node)   |
| :---- |

# advanced

## Map-reduce

- Map-reduce operations are essential for efficient **task decomposition** and **parallel processing**.

### Two phases

**(1) Map** \- Break a task into smaller sub-tasks, processing each sub-task in parallel.

**(2) Reduce** \- Aggregate the results across all of the completed, parallelized sub-tasks.

---

# Joke Project

## Design

![][image169]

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

[image160]: ../images/image160.png
[image161]: ../images/image161.png
[image162]: ../images/image162.png
[image163]: ../images/image163.png
[image164]: ../images/image164.png
[image165]: ../images/image165.png
[image166]: ../images/image166.png
[image167]: ../images/image167.png
[image168]: ../images/image168.png
[image169]: ../images/image169.png
