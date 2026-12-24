# LangChain / LangGraph Notes — Index

> Split from a single `RAG - langchain.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

---
## Document Loading

- [document-loaders.md](document-loaders.md) — Document loader concept, PDF loader, text loader, markdown loader

---
## Core Runnables & LCEL

See [core-runnables/README.md](core-runnables/README.md) for the folder index, the selection guide, and the shared pitfalls table.

- [core-runnables/runnable-basics.md](core-runnables/runnable-basics.md) — The `Runnable` interface, `.invoke()`/`.stream()`/`.batch()`, `Runnable[In, Out]` type parameters, custom Runnables
- [core-runnables/runnable-serializable.md](core-runnables/runnable-serializable.md) — `RunnableSerializable`, Pydantic constraints, serialization API, whether to subclass
- [core-runnables/lcel-basics.md](core-runnables/lcel-basics.md) — LCEL syntax and composition
- [core-runnables/runnable-sequence.md](core-runnables/runnable-sequence.md) — `RunnableSequence`, In/Out alignment, type erasure
- [core-runnables/runnable-parallel.md](core-runnables/runnable-parallel.md) — `RunnableParallel`, implicit dict conversion, concurrency
- [core-runnables/runnable-each.md](core-runnables/runnable-each.md) — `RunnableEach` / `.map()` vs `.batch()`
- [core-runnables/runnable-lambda-and-tools.md](core-runnables/runnable-lambda-and-tools.md) — `RunnableLambda`, single-positional-arg limit, `bind_tools()`
- [core-runnables/runnable-generator.md](core-runnables/runnable-generator.md) — `RunnableGenerator`, transforming a stream without blocking it
- [core-runnables/runnable-passthrough.md](core-runnables/runnable-passthrough.md) — `RunnablePassthrough`, `.assign()`
- [core-runnables/runnable-pick.md](core-runnables/runnable-pick.md) — `RunnablePick`
- [core-runnables/runnable-branch.md](core-runnables/runnable-branch.md) — `RunnableBranch`, when to switch to LangGraph
- [core-runnables/runnable-binding.md](core-runnables/runnable-binding.md) — `.bind()`, `.with_config()`, `.with_types()`, `.with_listeners()`
- [core-runnables/runnable-configurable.md](core-runnables/runnable-configurable.md) — `configurable_fields`, `configurable_alternatives`

---
## Retrieval

- [retrieval/retriever-interface.md](retrieval/retriever-interface.md) — `Retriever`, `as_retriever`, `retriever.invoke()`
- [retrieval/retriever-parameters.md](retrieval/retriever-parameters.md) — `search_type`, `search_kwargs`, metadata filters
- [retrieval/base-retriever-and-callbacks.md](retrieval/base-retriever-and-callbacks.md) — `BaseRetriever`, `CallbackManagerForRetrieverRun`

---
## Prompts

- [prompts/chat-prompt-template.md](prompts/chat-prompt-template.md) — `ChatPromptTemplate`, `string.format()` vs LangChain templates

---
## Resilience & Dynamic Routing

- [resilience-and-routing/with-fallbacks.md](resilience-and-routing/with-fallbacks.md) — `with_fallbacks`
- [resilience-and-routing/callbacks.md](resilience-and-routing/callbacks.md) — Callback event lifecycle
- [resilience-and-routing/with-retry.md](resilience-and-routing/with-retry.md) — `with_retry`
- [resilience-and-routing/circuit-breaker.md](resilience-and-routing/circuit-breaker.md) — Shared circuit breaker pattern

---
## Structured Output

- [structured-output/output-parsers.md](structured-output/output-parsers.md) — `StrOutputParser`, `PydanticOutputParser`, `JsonOutputParser`
- [structured-output/with-structured-output.md](structured-output/with-structured-output.md) — `with_structured_output`

---
## LangGraph

- [langgraph/lcel-inside-node.md](langgraph/lcel-inside-node.md) — Running LCEL chains inside a graph node

---
## RAG Architecture (chain-based Knowledge Base Project)

- [rag-architecture/project-overview.md](rag-architecture/project-overview.md) — Full project layout
- [rag-architecture/prompt-layer.md](rag-architecture/prompt-layer.md)
- [rag-architecture/loader-layer.md](rag-architecture/loader-layer.md)
- [rag-architecture/splitter-layer.md](rag-architecture/splitter-layer.md)
- [rag-architecture/embeddings-layer.md](rag-architecture/embeddings-layer.md)
- [rag-architecture/retriever-layer.md](rag-architecture/retriever-layer.md)
- [rag-architecture/chains-layer.md](rag-architecture/chains-layer.md)
- [rag-architecture/pipeline-layer.md](rag-architecture/pipeline-layer.md)

---
## Graph Architecture (LangGraph-based Knowledge Base Project)

- [graph-architecture/state.md](graph-architecture/state.md) — Global state object
- [graph-architecture/graphs-layer.md](graph-architecture/graphs-layer.md) — `base.py`, `adaptive_rag.py`, `corrective_rag.py`, `self_rag.py`
- [graph-architecture/nodes-layer.md](graph-architecture/nodes-layer.md) — `rewriter.py`, `retrieval.py`, `grader.py`, `fallback.py`
- [graph-architecture/edges-layer.md](graph-architecture/edges-layer.md) — `conditional.py`
- [graph-architecture/tools-layer.md](graph-architecture/tools-layer.md) — `web_search.py`, `database_query.py`, `factory.py`

---
## Chat & Messages

- [chat-and-messages.md](chat-and-messages.md) — `ConversationService`, `BaseMessage`, `AIMessage`, `UserMessage`, `SystemMessage`

---
## Tokens & Context

Files are numbered in ascending learning order (`01-` first).

- [tokens-and-context/01-token-basics.md](tokens-and-context/01-token-basics.md) — What a token is, tokenization examples
- [tokens-and-context/02-usage-metadata.md](tokens-and-context/02-usage-metadata.md) — Input/output/total token metrics
- [tokens-and-context/03-advanced-token-architectures.md](tokens-and-context/03-advanced-token-architectures.md) — Prompt caching, reasoning tokens
- [tokens-and-context/04-context-window.md](tokens-and-context/04-context-window.md) — Context window limits, LLM vs application scope
- [tokens-and-context/05-misc-concepts.md](tokens-and-context/05-misc-concepts.md) — Tokenizer ID discrepancies, context trimming, caching triggers, TTFT
- [tokens-and-context/code/06-budget-class.md](tokens-and-context/code/06-budget-class.md) — Budget limits/counters in LangGraph state, `operator.add` counters, wall-clock guard

---
## Production Practice

- [production-practice/timeout.md](production-practice/timeout.md) — `asyncio.timeout` vs `with_fallbacks`
- [production-practice/performance-tuning.md](production-practice/performance-tuning.md) — Timeout/retry tuning, LLM caching, sync `batch` vs async `abatch`
