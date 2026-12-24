# LangChain / LangGraph Notes — Index

> Split from a single `RAG - langchain.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

---
## Document Loading

- [document-loaders.md](document-loaders.md) — Document loader concept, PDF loader, text loader, markdown loader

---
## Core Runnables & LCEL

See [core-runnables/README.md](core-runnables/README.md) for the folder index, the selection guide, and the shared pitfalls table.

- [core-runnables/01-runnable-basics.md](core-runnables/01-runnable-basics.md) — The `Runnable` interface, `.invoke()`/`.stream()`/`.batch()`, `Runnable[In, Out]` type parameters, custom Runnables
- [core-runnables/02-runnable-serializable.md](core-runnables/02-runnable-serializable.md) — `RunnableSerializable`, Pydantic constraints, serialization API, whether to subclass
- [core-runnables/03-lcel-basics.md](core-runnables/03-lcel-basics.md) — LCEL syntax and composition
- [core-runnables/04-runnable-sequence.md](core-runnables/04-runnable-sequence.md) — `RunnableSequence`, In/Out alignment, type erasure
- [core-runnables/05-runnable-parallel.md](core-runnables/05-runnable-parallel.md) — `RunnableParallel`, implicit dict conversion, concurrency
- [core-runnables/06-runnable-each.md](core-runnables/06-runnable-each.md) — `RunnableEach` / `.map()` vs `.batch()`
- [core-runnables/07-runnable-lambda-and-tools.md](core-runnables/07-runnable-lambda-and-tools.md) — `RunnableLambda`, single-positional-arg limit, `bind_tools()`
- [core-runnables/08-runnable-generator.md](core-runnables/08-runnable-generator.md) — `RunnableGenerator`, transforming a stream without blocking it
- [core-runnables/09-runnable-passthrough.md](core-runnables/09-runnable-passthrough.md) — `RunnablePassthrough`, `.assign()`
- [core-runnables/10-runnable-pick.md](core-runnables/10-runnable-pick.md) — `RunnablePick`
- [core-runnables/11-runnable-branch.md](core-runnables/11-runnable-branch.md) — `RunnableBranch`, when to switch to LangGraph
- [core-runnables/12-runnable-binding.md](core-runnables/12-runnable-binding.md) — `.bind()`, `.with_config()`, `.with_types()`, `.with_listeners()`
- [core-runnables/13-runnable-configurable.md](core-runnables/13-runnable-configurable.md) — `configurable_fields`, `configurable_alternatives`

---
## Retrieval

- [retrieval/01-retriever-interface.md](retrieval/01-retriever-interface.md) — `Retriever`, `as_retriever`, `retriever.invoke()`
- [retrieval/02-retriever-parameters.md](retrieval/02-retriever-parameters.md) — `search_type`, `search_kwargs`, metadata filters
- [retrieval/03-base-retriever-and-callbacks.md](retrieval/03-base-retriever-and-callbacks.md) — `BaseRetriever`, `CallbackManagerForRetrieverRun`

---
## Prompts

- [prompts/chat-prompt-template.md](prompts/chat-prompt-template.md) — `ChatPromptTemplate`, `string.format()` vs LangChain templates

---
## Resilience & Dynamic Routing

- [resilience-and-routing/01-with-retry.md](resilience-and-routing/01-with-retry.md) — `with_retry`
- [resilience-and-routing/02-with-fallbacks.md](resilience-and-routing/02-with-fallbacks.md) — `with_fallbacks`
- [resilience-and-routing/03-circuit-breaker.md](resilience-and-routing/03-circuit-breaker.md) — Shared circuit breaker pattern
- [resilience-and-routing/04-callbacks.md](resilience-and-routing/04-callbacks.md) — Callback event lifecycle

---
## Structured Output

- [structured-output/01-output-parsers.md](structured-output/01-output-parsers.md) — `StrOutputParser`, `PydanticOutputParser`, `JsonOutputParser`
- [structured-output/02-with-structured-output.md](structured-output/02-with-structured-output.md) — `with_structured_output`

---
## LangGraph

- [langgraph/lcel-inside-node.md](langgraph/lcel-inside-node.md) — Running LCEL chains inside a graph node

---
## RAG Architecture (chain-based Knowledge Base Project)

- [rag-architecture/01-project-overview.md](rag-architecture/01-project-overview.md) — Full project layout
- [rag-architecture/02-loader-layer.md](rag-architecture/02-loader-layer.md)
- [rag-architecture/03-splitter-layer.md](rag-architecture/03-splitter-layer.md)
- [rag-architecture/04-embeddings-layer.md](rag-architecture/04-embeddings-layer.md)
- [rag-architecture/05-retriever-layer.md](rag-architecture/05-retriever-layer.md)
- [rag-architecture/06-prompt-layer.md](rag-architecture/06-prompt-layer.md)
- [rag-architecture/07-chains-layer.md](rag-architecture/07-chains-layer.md)
- [rag-architecture/08-pipeline-layer.md](rag-architecture/08-pipeline-layer.md)

---
## Graph Architecture (LangGraph-based Knowledge Base Project)

- [graph-architecture/01-state.md](graph-architecture/01-state.md) — Global state object
- [graph-architecture/02-tools-layer.md](graph-architecture/02-tools-layer.md) — `web_search.py`, `database_query.py`, `factory.py`
- [graph-architecture/03-nodes-layer.md](graph-architecture/03-nodes-layer.md) — `rewriter.py`, `retrieval.py`, `grader.py`, `fallback.py`
- [graph-architecture/04-edges-layer.md](graph-architecture/04-edges-layer.md) — `conditional.py`
- [graph-architecture/05-graphs-layer.md](graph-architecture/05-graphs-layer.md) — `base.py`, `adaptive_rag.py`, `corrective_rag.py`, `self_rag.py`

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
