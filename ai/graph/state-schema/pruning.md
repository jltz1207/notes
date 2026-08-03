# Pruning

## To Manage state effectively

- you need to implement a "maintenance" strategy  
- otherwise, the state will keep growing bigger  
* increases token costs  
* AI forgets the beginning of the conversation 

---

## Solution (Three primary ways)

### 1\. The RemoveMessage Approach (Recommended)

- LangGraph provides a built-in helper called **RemoveMessage**. Instead of manually managing a list, you can send a "delete" command to your state history.

When your state uses **add\_messages**, it expects a list.   
If you provide an **instance of RemoveMessage** with an id matching a message in your history, LangGraph will remove that message from the state.

#### Implementation Details

![][image188]  
![][image189]

---

### 

### 2\. The Summarization Pattern

For even longer conversations, simply deleting messages (as shown above) means the AI loses context entirely. The better architectural pattern is to keep a `summary` field in your state. 

![][image190]

![][image191]  
![][image192]

### 3\. trim\_messages

`trim_messages` acts as a "filter" that sits right before your LLM call to ensure you only send the most relevant, recent parts of the history. 

- this specific code does NOT delete your history.  
- The trim\_messages function creates a **temporary** list just for that specific LLM call

![][image193]

![][image194]  
---

![][image195]

---

Notes  
![][image196]

---

## Full Code \- RemoveMessage

from typing import Annotated, TypedDict  
from operator import add

from langchain\_core.messages import BaseMessage, HumanMessage, RemoveMessage  
from langgraph.graph import StateGraph, START, END  
from langgraph.graph.message import add\_messages

\# 1\. Define your State with the 'add\_messages' reducer  
class State(TypedDict):  
    messages: Annotated\[list\[BaseMessage\], add\_messages\]

\# 2\. Define the main worker node (e.g., an LLM interaction)  
def agent\_node(state: State):  
    \# Simulate an AI response  
    response \= "This is a dummy response."  
    return {"messages": \[response\]}

\# 3\. Define the cleanup node  
\# This node doesn't need to "know" the limit, it just receives   
\# the removal instructions if the conditional edge routes here.  
def cleanup\_node(state: State):  
    messages \= state\["messages"\]  
      
    \# We want to keep the last 5 messages  
    messages\_to\_keep \= 5  
      
    if len(messages) \> messages\_to\_keep:  
        \# Create RemoveMessage objects for every message we want to delete  
        \# We slice the list to target everything except the last 5  
        delete\_instructions \= \[  
            RemoveMessage(id=m.id) for m in messages\[:-messages\_to\_keep\]  
        \]  
        return {"messages": delete\_instructions}  
      
    return {"messages": \[\]}

\# 4\. Define the conditional edge logic  
def should\_prune(state: State):  
    \# If messages exceed 10, route to cleanup, otherwise go to END  
    if len(state\["messages"\]) \> 10:  
        return "cleanup"  
    return END

\# 5\. Build the graph  
builder \= StateGraph(State)

builder.add\_node("agent", agent\_node)  
builder.add\_node("cleanup", cleanup\_node)

builder.add\_edge(START, "agent")

\# The conditional edge decides where to go after the agent finishes  
builder.add\_conditional\_edges(  
    "agent",  
    should\_prune,  
    {  
        "cleanup": "cleanup",  
        END: END  
    }  
)

\# After cleanup is done, move to END  
builder.add\_edge("cleanup", END)

graph \= builder.compile()

\# Example usage:  
\# config \= {"configurable": {"thread\_id": "1"}}  
\# graph.invoke({"messages": \[HumanMessage(content="Hello")\]}, config=config)

---

[image188]: ../images/image188.png
[image189]: ../images/image189.png
[image190]: ../images/image190.png
[image191]: ../images/image191.png
[image192]: ../images/image192.png
[image193]: ../images/image193.png
[image194]: ../images/image194.png
[image195]: ../images/image195.png
[image196]: ../images/image196.png
