---
title: Graph Architecture 與全域 State
aliases: [graph architecture, global state, RAG state]
tags: [rag, langgraph, architecture, state]
created: 2026-08-03
related: ["[[03-nodes-layer]]", "[[02-tools-layer]]"]
---

# Graph Architecture

---
# 1  - Knowledge Base 專案

![企業級 LangGraph RAG 架構：API tier（FastAPI）→ orchestration layer（State Manager、由 Routing、Query Rewrite、Retrieval、Relevance Grader、Generation、Hallucination Guard 組成的 cyclic graph、PostgreSQL checkpointer）→ component tier（Retriever、LLM Service、Graders 等），右側 data tier 是 Postgres 和 ChromaDB](images/image97.png)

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
│   ├── edges/                          # Routing logic determining loop continuations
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
# State

## 全域的 State object（`src/app/agent/state.py`）

```python
from typing import List, Dict, Any, TypedDict
from pydantic import BaseModel, Field

class AgentState(TypedDict):
    """Tracks state mutations over a graph lifecycle."""
    question: str
    chat_history: List[Dict[str, Any]]
    knowledge_base_id: str
    standalone_question: str
    documents: List[Dict[str, Any]]
    generation: str
    route: str        # e.g., "vectorstore" or "web_search"
    grade: str         # e.g., "relevant" or "irrelevant"
    loop_count: int    # Prevents infinite cycles in self-correcting states
```
