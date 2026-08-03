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

![][image82]

| Annotated attaching a meta-data (secret note) to that variable Annotated taks at least two arguments: Annotated\[*The Type*, *The Metadata*\]  ![][image83] Annotated \+ add\_messages (in Langraph) ![][image84] |
| :---- |

| add\_messages ![][image85] FLOW ![][image86] |
| :---- |

### Full Implementation Code

![][image87]

# Custom Reducer

# Custom Reducers

- In the previous lessons, you used `add_messages` (the smart append) and `operator.add` (the dumb append). But real-world agents often need to **filter**, **deduplicate**, or **delete** data. 

## Problem: The "Infinite Pile"

![][image88]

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

![][image89]

### Example \- Dict State 

![][image90]

### Example \- Keep the highest mark

![][image91]

### Example \- Deduplicate \+ Merge List

![][image92]

---

Reducers run *every time* a node returns a value for that key. If you have a node that returns a value for a key with a reducer, ensure the `incoming_value` matches the type that your reducer expects, or you will trigger a runtime error.   
![][image93]

[image82]: ../images/image82.png
[image83]: ../images/image83.png
[image84]: ../images/image84.png
[image85]: ../images/image85.png
[image86]: ../images/image86.png
[image87]: ../images/image87.png
[image88]: ../images/image88.png
[image89]: ../images/image89.png
[image90]: ../images/image90.png
[image91]: ../images/image91.png
[image92]: ../images/image92.png
[image93]: ../images/image93.png
