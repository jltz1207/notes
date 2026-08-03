# Sub-Graph

## To handle complex problem

- Sub-Graphs to put smaller, specialized graphs inside your main graph.

## The Concept: The Manager and the Workers

![][image151]

## Code: Nesting Graphs

- dropped the compiled graph to a graph

![][image152]

---

## Parent vs Child

![][image153]  
When you design a multi-agent system, you must give the Parent and the Child completely different instructions (System Prompts) and tools.   
---

## “State” Translates

- shared common key only

| Golden Rule of “State” passing   ![][image154]  ![][image155]  |
| :---- |

# Advanced

# State

- Sub-graphs allow you to create and manage different states in different parts of your graph.   
- useful for multi-agent systems, with teams of agents that each have their own state. 

\=\> communication is done with over-lapping keys  
---

# Project 

## Design

* I have a system that accepts logs  
* It performs two separate sub-tasks by different agents **(do at the same time)**  
- summarize logs  
- find failure modes  
* I want to perform these two operations in two different sub-graphs.

* overlapped key \=\> **docs**

![][image156]

---

## Implementation

| \# Parent Graph ![][image157] |
| :---- |

| \# Question Summarization (Sub-Graph) ![][image158] |
| :---- |

| \# Failure Analysis (Sub-Graph) ![][image159] |
| :---- |

[image151]: ../images/image151.png
[image152]: ../images/image152.png
[image153]: ../images/image153.png
[image154]: ../images/image154.png
[image155]: ../images/image155.png
[image156]: ../images/image156.png
[image157]: ../images/image157.png
[image158]: ../images/image158.png
[image159]: ../images/image159.png
