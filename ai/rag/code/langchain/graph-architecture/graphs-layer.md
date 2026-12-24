# Graphs Layer

```
src/app/
├── ...
├── agent/                              # LangGraph Orchestration Layer
│   ├── __init__.py
│   ├── dependencies.py                 # Dynamic injection of runtime tools & graph runtimes
│   ├── state.py                        # Type definitions for state, input/output schemas
│   ├── graphs/                         # <-- this layer: Houses variant LangGraph compilation instances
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

```
[Adaptive RAG]  START → Query Classifier → (KB Search OR Web Search OR Direct Answer) → END

[CRAG]          START → KB Search → Relevance Grader ──→ [Sufficient] → Generate → END
                                                    └──→ [Deficient]  → Rewrite → Loop back to Search

[Self-RAG]      START → KB Search → Generate → Quality/Hallucination Guard ──→ [Pass] → END
                                                                        └──→ [Fail] → Re-Generate/Re-Retrieve
```

---
## base.py

- This abstract base class ensures that every specialized graph variant implements a standardized compilation pattern.  
    
- interface

```python
# src/app/agent/graphs/base.py
from abc import ABC, abstractmethod
from typing import Optional
from langgraph.graph.state import CompiledGraph
from langgraph.checkpoint.base import BaseCheckpointSaver

class BaseGraphFactory(ABC):
    """
    Abstract Base Class for all Enterprise RAG Workflow Graph compilations.
    Ensures structural conformity across Adaptive, CRAG, and Self-RAG engines.
    """

    def __init__(self, checkpointer: Optional[BaseCheckpointSaver] = None):
        self.checkpointer = checkpointer

    @abstractmethod
    def build(self) -> CompiledGraph:
        """
        Assembles nodes, binds conditional/structural edges,
        and compiles the workflow with the assigned checkpointer.

        :return: A compiled, executable LangGraph runtime state.
        """
        pass
```

---

## adaptive\_rag.py

- Dynamic Query Routing (Router)

- decides whether to route a user's question directly to a specific Knowledge Base collection, a wider web-search fallback tool, or an immediate response node.

```python
from langgraph.graph import StateGraph, START, END
from src.app.agent.state import AgentState
from src.app.agent.graphs.base import BaseGraphFactory

# Import stateless execution components
from src.app.agent.nodes.retrieval import execute_retrieval
from src.app.agent.nodes.generator import execute_generation
from src.app.agent.tools.web_search import execute_web_search
from src.app.agent.edges.conditional import route_question

class AdaptiveRagGraphFactory(BaseGraphFactory):
    def compile_graph(self) -> CompiledStateGraph:
        # Initialize graph wrapped with our typed state schema
        workflow = StateGraph(AgentState)

        # Register pure execution functional nodes
        workflow.add_node("retrieve", execute_retrieval)
        workflow.add_node("web_search", execute_web_search)
        workflow.add_node("generate", execute_generation)

        # Configure adaptive routing entry gate
        workflow.add_conditional_edges(
            START,
            route_question,
            {
                "vectorstore": "retrieve",
                "web_search": "web_search"
            }
        )

        # Structural transitions converging on final generation
        workflow.add_edge("retrieve", "generate")
        workflow.add_edge("web_search", "generate")
        workflow.add_edge("generate", END)

        return workflow.compile()
```

---

## corrective\_rag.py 

Corrective RAG (CRAG) evaluates retrieved documents for relevance. 

- if queried document is irrelevant, rewrite query, and retrieve again

```python
from langgraph.graph import StateGraph, START, END
from src.app.agent.state import AgentState
from src.app.agent.graphs.base import BaseGraphFactory

from src.app.agent.nodes.retrieval import execute_retrieval
from src.app.agent.nodes.grader import grade_documents
from src.app.agent.nodes.rewriter import rewrite_query
from src.app.agent.nodes.generator import execute_generation
from src.app.agent.tools.web_search import execute_web_search
from src.app.agent.edges.conditional import decide_to_generate

class CorrectiveRagGraphFactory(BaseGraphFactory):
    def compile_graph(self) -> CompiledStateGraph:
        workflow = StateGraph(AgentState)

        # Define the nodes matching your modular layout
        workflow.add_node("retrieve", execute_retrieval)
        workflow.add_node("grade_docs", grade_documents)
        workflow.add_node("rewrite", rewrite_query)
        workflow.add_node("web_search", execute_web_search)
        workflow.add_node("generate", execute_generation)

        # Enforce step execution sequence
        workflow.add_edge(START, "retrieve")
        workflow.add_edge("retrieve", "grade_docs")

        # Route depending on whether information validation cleared or failed
        workflow.add_conditional_edges(
            "grade_docs",
            decide_to_generate,
            {
                "generate": "generate",
                "correct_and_search": "rewrite"
            }
        )

        # Correction Loop routing mechanics
        workflow.add_edge("rewrite", "web_search")
        workflow.add_edge("web_search", "generate")
        workflow.add_edge("generate", END)

        return workflow.compile()
```

---

## self\_rag.py

Self-RAG adds post-generation grading. It parses the generated answer against both the source documents (to flag hallucinations) and the original user prompt (to ensure the question was fully resolved). 

```python
from langgraph.graph import StateGraph, START, END
from src.app.agent.state import AgentState
from src.app.agent.graphs.base import BaseGraphFactory

from src.app.agent.nodes.retrieval import execute_retrieval
from src.app.agent.nodes.generator import execute_generation
from src.app.agent.nodes.grader import grade_generation_grounding
from src.app.agent.nodes.rewriter import rewrite_query
from src.app.agent.nodes.fallback import execute_safe_fallback
from src.app.agent.edges.conditional import check_hallucination_and_answer

class SelfRagGraphFactory(BaseGraphFactory):
    def compile_graph(self) -> CompiledStateGraph:
        workflow = StateGraph(AgentState)

        # Build node allocations
        workflow.add_node("retrieve", execute_retrieval)
        workflow.add_node("generate", execute_generation)
        workflow.add_node("grade_generation", grade_generation_grounding)
        workflow.add_node("rewrite", rewrite_query)
        workflow.add_node("fallback", execute_safe_fallback)

        # Initial extraction flow pipeline
        workflow.add_edge(START, "retrieve")
        workflow.add_edge("retrieve", "generate")
        workflow.add_edge("generate", "grade_generation")

        # Multi-tiered validation edge configuration
        workflow.add_conditional_edges(
            "grade_generation",
            check_hallucination_and_answer,
            {
                "useful": END,
                "hallucination": "rewrite",
                "not_useful": "rewrite",
                "max_loops_exceeded": "fallback"
            }
        )

        # Close loop sequences back into initial nodes
        workflow.add_edge("rewrite", "retrieve")
        workflow.add_edge("fallback", END)

        return workflow.compile()
```

[Strategy] adaptive, corrective, self\_rag: Your `adaptive`, `corrective`, and `self_rag` modes are architectural design patterns that control the external environment and data flow. How it works: You are building an Agentic Loop *around* a standard LLM (like GPT-4o). Instead of the model doing hidden thinking, your application code physically moves data through pipelines—fetching document chunks, running them through Pydantic validators, rewriting query strings, or spinning up a web search tool. vs deepseek reasoning:

| Feature | DeepSeek Reasoning Mode | Your LangGraph RAG Architecture |
| :---- | :---- | :---- |
| **Where it runs** | Deep inside the LLM's neural network. | In your Python backend code (`src/app/agent/`). |
| **How it corrects** | Iterates on its own hidden text tokens. | Physically re-runs database queries or tools via **conditional edges**. |
| **Knowledge Source** | Static training weights. | Dynamic, multi-tenant vector store collections (`knowledge_base_id`). |
| **Visibility** | Hidden thought block text. | Fully observable via `run_manager` and tools like LangSmith. |

---
