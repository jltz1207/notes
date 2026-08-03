# Execution Guardrails & Control

## Preventing Infinite Loops using `recursion_limit` 

In LangGraph, a cycle occurs when a node routes back to a previous node (e.g., `LLM -> Tool -> LLM -> Tool`). If an LLM encounters an unexpected output or fails to parse a tool response, it can enter a runaway loop, burning through budget and API rate limits. 

![][image14]

### Code

![][image15]

---

## Passing Copied Config to other Runnable without changing the state

Since `config` is a standard Python dictionary passed to nodes, you can make a shallow copy, mutate it, and pass it down to child runnables (LLMs, subgraphs, or tools). 

| What breaks when you mutate `config` in-place  1\. Any node running *after* Node A in the graph will accidentally inherit Node A's modified settings rather than the original global graph config.  ![][image16] 2\. Race Conditions in Parallel Branches  3\. Corrupting Tracing and Metadata  Modifying these directly (e.g., calling `config["tags"].append("my-tag")`) permanently alters the telemetry payload for the remainder of the parent graph run, distorting your LangSmith traces or log visualizers.  |
| :---- |

[image14]: ../images/image14.png
[image15]: ../images/image15.png
[image16]: ../images/image16.png
