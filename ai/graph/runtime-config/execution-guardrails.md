# Execution Guardrails & Control

## Preventing Infinite Loops using `recursion_limit` 

In LangGraph, a cycle occurs when a node routes back to a previous node (e.g., `LLM -> Tool -> LLM -> Tool`). If an LLM encounters an unexpected output or fails to parse a tool response, it can enter a runaway loop, burning through budget and API rate limits. 

```
Superstep 1        Superstep 2        Superstep 25              Superstep 26
[ Chatbot ] ──> [ ToolNode ] ... ──> [ ToolNode ] ──> [ GraphRecursionError!
                                    (recursion_limit=25 reached)   (Execution Hard Stopped) ]
```

### Code

```python
from langgraph.errors import GraphRecursionError

# Default limit is 25 steps if omitted. You can override it via config:
guardrail_config = {
    "configurable": {"thread_id": "session_404"},
    "recursion_limit": 10  # Maximum 10 node steps allowed
}

try:
    app.invoke({"messages": [("user", "Keep searching until you find exact match")]}, config=guardrail_config)
except GraphRecursionError:
    print("⭕ Execution stopped: recursion_limit (10 steps) reached safely!")
```

---

## Passing Copied Config to other Runnable without changing the state

Since `config` is a standard Python dictionary passed to nodes, you can make a shallow copy, mutate it, and pass it down to child runnables (LLMs, subgraphs, or tools). 

What breaks when you mutate `config` in-place:

1. Any node running *after* Node A in the graph will accidentally inherit Node A's modified settings rather than the original global graph config.

```
[ Global Config: temperature=0.7 ]
              |
              ▼
      +--------------+
      |    Node A    | ───> Directly mutates config["configurable"]["temperature"] = 0.0
      +--------------+
              |
              ▼
      +--------------+
      |    Node B    | ───> ✗ EXPECTS 0.7, BUT RECEIVES 0.0!
      +--------------+
```

2. Race Conditions in Parallel Branches
3. Corrupting Tracing and Metadata

Modifying these directly (e.g., calling `config["tags"].append("my-tag")`) permanently alters the telemetry payload for the remainder of the parent graph run, distorting your LangSmith traces or log visualizers.
