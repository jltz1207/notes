---
title: Graphs Layer
aliases: [graphs layer, adaptive RAG graph, corrective RAG graph]
tags: [rag, langgraph, architecture]
created: 2026-08-03
related: ["[[04-edges-layer]]", "[[03-nodes-layer]]"]
---

# Graphs Layer

```text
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

```text
[Adaptive RAG]  START → Query Classifier → (KB Search OR Web Search OR Direct Answer) → END

[CRAG]          START → KB Search → Relevance Grader ──→ [Sufficient] → Generate → END
                                                    └──→ [Deficient]  → Rewrite → Loop back to Search

[Self-RAG]      START → KB Search → Generate → Quality/Hallucination Guard ──→ [Pass] → END
                                                                        └──→ [Fail] → Re-Generate/Re-Retrieve
```

---
## base.py

- 這個 abstract base class 確保每一種 graph 變體都用同一套標準的 compile 方式。
- 作用是 interface。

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
## adaptive_rag.py

- 動態的 query routing（router）。
- 決定使用者的問題要送去哪裡：
    - 特定的 Knowledge Base collection
    - 範圍較廣的 web search fallback tool
    - 直接回答的 node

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
## corrective_rag.py

Corrective RAG（CRAG）會評估檢索回來的文件相不相關。

- 如果文件不相關，就改寫 query，再檢索一次。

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
## self_rag.py

Self-RAG 多了生成之後的評分。它拿生成的答案和兩樣東西比對：
- 來源文件：抓出 hallucination。
- 使用者原本的 prompt：確認問題有完整回答到。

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

**`adaptive`、`corrective`、`self_rag` 是策略，不是模型能力**：
- 這三種 mode 是架構上的 design pattern，控制的是外部環境和資料流。
- 運作方式：在標準 LLM（例如 GPT-4o）的**外面**建一個 agentic loop。
- 不是由模型做看不見的思考，而是由你的程式把資料送過各段 pipeline：取回文件 chunk、跑 Pydantic validator、改寫 query 字串、啟動 web search tool。

和 DeepSeek reasoning 的比較：

| 項目 | DeepSeek Reasoning Mode | 你的 LangGraph RAG 架構 |
| :---- | :---- | :---- |
| **在哪裡執行** | LLM 的 neural network 內部 | 你的 Python backend（`src/app/agent/`） |
| **怎麼修正** | 反覆修改自己看不見的文字 token | 用 **conditional edges** 真的重跑 database query 或 tool |
| **知識來源** | 固定的訓練權重 | 動態的 multi-tenant vector store collection（`knowledge_base_id`） |
| **看不看得到** | 隱藏的 thought block 文字 | 可以用 `run_manager` 和 LangSmith 等工具完整觀察 |
