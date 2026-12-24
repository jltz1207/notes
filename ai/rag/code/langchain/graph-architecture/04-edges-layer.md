---
title: Edges Layer
aliases: [edges layer, conditional.py]
tags: [rag, langgraph, architecture]
created: 2026-08-03
related: ["[[11-runnable-branch]]", "[[05-graphs-layer]]"]
---

# Edges Layer

```text
src/app/
├── ...
├── agent/                              # LangGraph Orchestration Layer
│   ├── __init__.py
│   ├── dependencies.py                 # Dynamic injection of runtime tools & graph runtimes
│   ├── state.py                        # Type definitions for state, input/output schemas
│   ├── graphs/                         # Houses variant LangGraph compilation instances
│   │   ├── __init__.py
│   │   ├── base.py                     # Abstract Base Graph Factory class
│   │   ├── adaptive_rag.py             # Compiles the Adaptive RAG StateGraph
│   │   ├── corrective_rag.py           # Compiles the CRAG variant
│   │   └── self_rag.py                 # Compiles the Self-RAG loop
│   ├── nodes/                          # Pure execution nodes (stateless, functional inputs)
│   │   ├── __init__.py
│   │   ├── base.py                     # Node interface or abstract dependencies
│   │   ├── retrieval.py                # Executes multi-tenant vector/hybrid search
│   │   ├── generator.py                # Invokes chat models for generation tasks
│   │   ├── grader.py                   # Structural evaluation (hallucinations, relevance)
│   │   ├── rewriter.py                 # Optimizes search terms and fallback variables
│   │   └── fallback.py                 # Safety mitigation and default system routes
│   ├── edges/                          # <-- this layer: Routing logic determining loop continuations
│   │   ├── __init__.py
│   │   └── conditional.py              # Grade-based route selectors
│   ├── tools/                          # System-managed executable actions
│   │   ├── __init__.py
│   │   ├── factory.py                  # Instantiates tools with tenant context isolation
│   │   ├── web_search.py
│   │   └── database_query.py
│   └── persistence/                    # State preservation layers for workflows
│       ├── __init__.py
│       └── checkpoint.py               # Custom AsyncPostgresSaver adapter
├── services/
│   ├── ...
│   └── conversation_service.py         # Fetches context, injects state, runs CompiledGraph
└── api/
    └── v1/
        └── endpoints/
            └── chat.py                 # Handles FastAPI stream requests, streams Graph events
```

---
## conditional.py

- stateless  
- router  
- 前面llm 已store state

```python
from typing import Literal
from src.app.agent.state import AgentState

# 1. ROUTER FOR ADAPTIVE RAG
def route_question(state: AgentState) -> Literal["vectorstore", "web_search"]:
    """
    Analyzes the initial user question and routes it immediately to the local
    vector database or drops down to a web search fallback.
    """
    route = state.get("route", "vectorstore")

    if route == "web_search":
        return "web_search"
    return "vectorstore"

# 2. ROUTER FOR CORRECTIVE RAG
def decide_to_generate(state: AgentState) -> Literal["generate", "correct_and_search"]:
    """
    Evaluates the document grading assessment. If the retrieved documents
    are flagged as irrelevant, it routes the state to the query rewriter and web search.
    """
    grade = state.get("grade", "relevant")

    if grade == "irrelevant":
        return "correct_and_search"
    return "generate"

# 3. ROUTER FOR SELF-RAG (Multi-tiered Evaluation)
def check_hallucination_and_answer(
    state: AgentState
) -> Literal["useful", "hallucination", "not_useful", "max_loops_exceeded"]:
    """
    Evaluates the generated text. First checks for grounding (hallucinations).
    If grounded, checks if the answer actually addresses the user's question.
    Incorporates an iteration counter to prevent infinite self-correction loops.
    """
    # Safety Check: Enforce a maximum loop threshold (e.g., max 3 verification cycles)
    loop_count = state.get("loop_count", 0)
    if loop_count >= 3:
        return "max_loops_exceeded"

    grade = state.get("grade")

    # These string outputs map exactly to the dictionary routers defined in your graph factories
    if grade == "hallucination":
        return "hallucination"
    elif grade == "not_useful":
        return "not_useful"

    return "useful"
```
