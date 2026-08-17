# RAG Techniques — Self Notes Index

> Split from a single `concept.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

## Overview

- [overview.md](overview.md) — Concept map: which techniques are chunking/ingestion-time vs retrieval-time
- [summary.md](summary.md) — Cross-technique comparison table, full pipeline combination diagram, good-practice picks, and production patterns

## Prompt Caching

- [prompt-caching/radix-tries-and-caching.md](prompt-caching/radix-tries-and-caching.md) — Prompt caching mechanics, Radix Tries, why cache hits happen frequently
- [prompt-caching/langchain-example.md](prompt-caching/langchain-example.md) — LangChain/Claude `cache_control` code example

## Hybrid Search

- [hybrid-search/hybrid-search-concept.md](hybrid-search/hybrid-search-concept.md) — Dense vs sparse retrieval, BM25, inverted index, WAND, learned sparse models
- [hybrid-search/bm25-code-example.md](hybrid-search/bm25-code-example.md) — `EnsembleRetriever` code (BM25 + FAISS)
- [hybrid-search/ensemble-retriever.md](hybrid-search/ensemble-retriever.md) — `EnsembleRetriever` and Reciprocal Rank Fusion

## Contextual Retrieval

- [contextual-retrieval/concept.md](contextual-retrieval/concept.md) — Context injection at ingestion, why BM25 and embeddings both need the combined string
- [contextual-retrieval/code-example.md](contextual-retrieval/code-example.md) — LangChain contextual ingestion pipeline code
- [contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md) — Decision matrix: contextual retrieval vs hybrid search, and dynamic runtime gating logic

## Reranking

- [reranking/cross-encoders-and-rerankers.md](reranking/cross-encoders-and-rerankers.md) — Cross-encoders vs bi-encoders, retrieve-then-rerank walkthrough
- [reranking/full-pipeline-example.md](reranking/full-pipeline-example.md) — Context retrieval + hybrid search + rerank pipeline, FlashrankRerank code

## Chunking

- [chunking/adaptive-splitter.md](chunking/adaptive-splitter.md) — Adaptive/routed splitting for CJK, Markdown, and Python content
- [chunking/cjk-basics.md](chunking/cjk-basics.md) — CJK text processing basics: Unicode, UTF-8, script detection

## Production Patterns

- [production-patterns/asynchronous-verification-updates.md](production-patterns/asynchronous-verification-updates.md) — Streaming answers with background fact-checking
- [production-patterns/context-window-management.md](production-patterns/context-window-management.md) — Upstream/midstream/downstream strategies for handling context window limits

## Query Transformation

- [query-transformation/hyde.md](query-transformation/hyde.md) — HyDE (Hypothetical Document Embeddings)
- [query-transformation/sub-query-decomposition.md](query-transformation/sub-query-decomposition.md) — Sub-query decomposition, concurrent retrieval, merging/reranking, bucket allocation
- [query-transformation/agentic-routing.md](query-transformation/agentic-routing.md) — LLM-based RAG strategy routing
