# Human In The Loop

# Static breakpoints

## **Overview of LangGraph Breakpoints**

- In LangGraph, an interruption or breakpoint allows you to pause the graph's execution **before or after a specific node runs**.   
    
- This is a core feature for **"human-in-the-loop"** workflows, where the graph halts to allow a user to approve, edit, or reject the AI's actions (such as approving an email draft or checking a tool's output) before continuing.

## 

## Setting Up Breakpoints 

### 1\. Persistence Initialization

- must have a persistence layer initialized so that the state can be safely stored, paused, and resumed


![][image200]

### 2\. Compiling with Breakpoints

- specify where to pause using the **interrupt\_before** / **interrupt\_after** parameters when compiling your graph  
    
- interrupt\_before: Pauses the execution right before entering a specified node.  
- interrupt\_after: Pauses the execution right after a node finishes executing.

![][image201]

---

## Interacting with an Interrupted Graph

When a breakpoint is hit, the graph's execution stops, and control is returned to your application or user interface. You can inspect the state and choose how to proceed.

![][image202]

### app.stream(None, config)

- pass **None** in input  
- use same **config**

**![][image203]**  
---

| Action | Code | What happens? |
| :---- | :---- | :---- |
| **Start New** | app.stream({"input": "hi"}, config) | Creates a new entry in memory and starts from the beginning. |
| **Breakpoint** | *Automatic* | Graph saves progress and stops execution. |
| **Resume** | app.stream(None, config) | Loads the last saved progress and continues from the pause point. |

---

## More Example (production-like)

![][image204]  
![][image205]

[image200]: ../images/image200.png
[image201]: ../images/image201.png
[image202]: ../images/image202.png
[image203]: ../images/image203.png
[image204]: ../images/image204.png
[image205]: ../images/image205.png
