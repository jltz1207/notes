# RAG Techniques — Summary

A synthesis across the notes in this folder: how the techniques compare, how they combine into a single pipeline, which ones are flagged `[Good Practice]` in the source notes, and the production patterns that make the whole thing cheap and responsive at runtime.

For per-technique detail, follow the links into [README.md](README.md).

---

## 1. Comparison Table

| Technique | Pipeline Stage | Problem It Solves | Core Mechanism | Cost / Latency Trade-off |
| :---- | :---- | :---- | :---- | :---- |
| **Adaptive Splitter** | Ingestion — Chunking | Naive `RecursiveCharacterTextSplitter` breaks mid-word on CJK, cuts Markdown headings from their sections, splits Python functions in half. | Routes content by detected format/language (Markdown → structural split first, then per-segment language detection → Chinese/Python/English strategy). Recursive: format wins at document level, language wins at segment level. | Router adds negligible latency; ingestion-time only. See [chunking/adaptive-splitter.md](chunking/adaptive-splitter.md). |
| **Contextual Retrieval** | Ingestion — Context Injection | Chunks lose document-wide context ("the company", "it") once split out; embeddings and BM25 both go blind to what the chunk is *about*. | An LLM prepends a 1–3 sentence generated summary to each raw chunk before it is embedded/indexed, so both the dense vector and the BM25 postings capture the combined string. | One extra LLM call per chunk at ingestion time — batchable, but real $ and latency cost that scales with corpus size. See [contextual-retrieval/concept.md](contextual-retrieval/concept.md). |
| **Hybrid Search** | Retrieval — Recall | Dense vectors miss exact tokens, IDs, error codes, part numbers; pure BM25 misses paraphrase/intent. | Runs dense (bi-encoder cosine similarity) and sparse (BM25 inverted index + WAND) retrieval in parallel, merges with weighted score or Reciprocal Rank Fusion. | Two indexes to build/maintain and a fusion step; still fast (millisecond lookups). See [hybrid-search/hybrid-search-concept.md](hybrid-search/hybrid-search-concept.md). |
| **Reranking (Retrieve-Then-Rerank)** | Retrieval — Precision | Initial recall (dense/hybrid) returns a roughly-ordered top-N; ranking quality is mediocre because bi-encoders never let the query and document attend to each other. | A cross-encoder feeds `[Query + Document]` through a transformer jointly for every candidate pair and re-scores/re-orders them. | Cannot be pre-computed — full transformer pass per pair at query time; only run it on a bounded candidate set (top ~30–50). See [reranking/cross-encoders-and-rerankers.md](reranking/cross-encoders-and-rerankers.md). |
| **HyDE** | Retrieval — Query Transformation | Short/vague user questions embed poorly against long, detailed document chunks (question-space ≠ answer-space). | An LLM drafts a hypothetical ideal answer first; that hallucinated answer is embedded and used for the similarity search instead of the raw question. | +1 LLM call (~300–800ms) before retrieval; risk of hallucination steering the search off-topic on hyper-specific private knowledge. See [query-transformation/hyde.md](query-transformation/hyde.md). |
| **Sub-Query Decomposition** | Retrieval — Query Transformation | A single embedding for a multi-part/comparative question becomes an "average" of unrelated concepts, so nearest-neighbor search misses the specifics of each part. | LLM router splits the query into atomic, coreference-resolved sub-queries, retrieves each concurrently, then deduplicates/reranks/merges (with per-sub-query bucket allocation to avoid one sub-topic drowning out another). | +1 LLM call for decomposition, N parallel retrievals (bounded by the slowest one), plus a merge/rerank step. See [query-transformation/sub-query-decomposition.md](query-transformation/sub-query-decomposition.md). |
| **Agentic Routing** | Pre-Retrieval — Orchestration | Not every query needs the same pipeline; running full hybrid search + rerank on a greeting or a single small doc wastes latency. | A fast, cheap LLM (or regex guardrail first) classifies the query into a strategy (`DIRECT_LLM` / `SPARSE_ONLY` / `HYBRID_SEARCH` / `FULL_PIPELINE`) via structured output. | +100–500ms LLM call per request unless short-circuited by a deterministic rule check first. See [query-transformation/agentic-routing.md](query-transformation/agentic-routing.md). |
| **Prompt Caching** | Generation — LLM Call Layer | Re-sending the same system prompt / tool schema / conversation history on every turn forces the LLM to recompute attention over identical tokens. | The inference server hashes token prefixes into a Radix Trie mapped to GPU KV-cache blocks; a prefix match skips Q/K/V computation for those tokens entirely. | Near-zero cost/latency once implemented (just mark `cache_control` on static blocks); orthogonal to retrieval — applies to system prompts, chat history, and RAG context alike. See [prompt-caching/radix-tries-and-caching.md](prompt-caching/radix-tries-and-caching.md). |
| **Context Window Management** | Generation — Prompt Assembly | Retrieved context + history + system prompt + output buffer can exceed the model's context limit, causing failures or silent truncation. | Upstream (token-budgeted retrieval, chunk sizing, compression) + midstream (explicit per-component token budget) + downstream (rerank down to top-K, parent/child hierarchical retrieval, guardrail token counting). | Prevents hard failures; the trade-off is choosing what to drop first (history vs. context vs. candidates). See [production-patterns/context-window-management.md](production-patterns/context-window-management.md). |
| **Asynchronous Verification Updates** | Post-Generation — Serving Layer | Waiting for fact-checking before showing any answer makes the whole pipeline feel slow, even though generation itself is fast. | Stream the LLM answer immediately as "unverified"; run fact-checking in a background task and patch citation badges live via SSE/WebSocket as verification completes. | Reduces *perceived* latency to just generation time; actual verification compute is unchanged, just moved off the critical path. See [production-patterns/asynchronous-verification-updates.md](production-patterns/asynchronous-verification-updates.md). |

---

## 2. Combination: The Full Pipeline

None of these techniques are mutually exclusive — they stack at different stages. Reading top to bottom is the actual request lifecycle:

```text
════════════════════════ INGESTION (offline, per document) ════════════════════════

[ Raw Document ]
        │
        ▼
  Adaptive Splitter          ── routes by format/language, avoids mid-word/mid-function cuts
        │
        ▼
  Contextual Retrieval       ── LLM prepends document-wide context to each raw chunk
        │
        ▼
  Dual Index Write           ── Dense Vector Store  +  BM25 / Sparse Index

════════════════════════ QUERY TIME (online, per request) ═════════════════════════

[ User Query ]
        │
        ▼
  Agentic Routing            ── guardrail regex first, LLM classifier second
        │
        ├── DIRECT_LLM ──────────────────────────────────────► skip straight to Generation
        │
        ▼ (needs retrieval)
  Query Transformation        ── optional: HyDE (vague query) or Sub-Query Decomposition
        │                         (multi-part query); skip if query is already atomic
        ▼
  Hybrid Search (Recall)      ── Dense + BM25 in parallel, merged via RRF
        │
        ▼
  Reranking (Precision)       ── Cross-encoder narrows top ~50 candidates down to top 3–5
        │
        ▼
  Context Window Management   ── token-budgets system/history/context/output, truncates/compresses
        │
        ▼
  Generation (LLM call)       ── Prompt Caching reuses KV-cache for the static system-prompt prefix
        │
        ▼
  Asynchronous Verification   ── stream the answer immediately, fact-check + badge in the background
```

**What's actually always-on vs. conditional:**

- **Always cheap to leave on:** Prompt Caching (server-side, near-zero marginal cost) and Agentic Routing's deterministic guardrail layer (0ms regex checks).
- **Ingestion-time investment, pays off at every future query:** Adaptive Splitter, Contextual Retrieval — cost is paid once per document, not per query.
- **Conditional / gated at runtime:** Query Transformation, Hybrid Search, Reranking — see the decision matrix below. Running all three on every request (including a two-word greeting) is wasted latency.

---

## 3. Good Practice, per the source notes

These are the techniques explicitly tagged `[Good Practice]` in their own notes — i.e., not "nice-to-have advanced options" but defaults worth reaching for unless a specific constraint argues against them:

- **Hybrid Search** — [hybrid-search/hybrid-search-concept.md](hybrid-search/hybrid-search-concept.md)
- **Contextual Retrieval** — [contextual-retrieval/concept.md](contextual-retrieval/concept.md)
- **Retrieve-Then-Rerank** — [reranking/cross-encoders-and-rerankers.md](reranking/cross-encoders-and-rerankers.md)
- **Adaptive Splitter** — [chunking/adaptive-splitter.md](chunking/adaptive-splitter.md)

The combination of **Contextual Retrieval + Hybrid Search** is explicitly called the "Gold Standard" in [contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md) — reserved for documents that are both context-hostile (heavy pronoun use, no per-chunk dates/names) *and* require exact-term matching (part numbers, error codes, proper nouns).

### Condensed decision matrix (full version in [contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md))

| Chunks lose meaning without context? | Needs exact-term matching? | Use |
| :---- | :---- | :---- |
| Yes | Yes | Contextual Retrieval + Hybrid Search (Gold Standard) |
| Yes | No | Contextual Retrieval + Vector Search only |
| No | Yes | Hybrid Search (Dense + BM25) only |
| No | No | Standard Vector Search only |

### Runtime gating (from [contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md))

| Scenario | Hybrid Search? | Rerank? |
| :---- | :---- | :---- |
| 1 small active doc (fits context window) | ❌ No | ❌ No — feed the raw doc directly |
| 1 very large doc / book | ❌ No (dense only) | ✅ Yes |
| Multiple active docs (N > 3) | ✅ Yes | ✅ Yes |
| Exact term / error code query | ✅ Yes | Optional — skip if candidate count is already small |

---

## 4. Production Patterns

Patterns concerned with making the pipeline above actually viable in a live product — cost, latency, and perceived responsiveness rather than retrieval accuracy:

- **Token budget discipline** ([production-patterns/context-window-management.md](production-patterns/context-window-management.md)): treat the context window as a hard-partitioned budget (system / history / retrieved context / query / output buffer) rather than hoping everything fits. Always reserve room for `max_tokens` explicitly.
- **Dynamic pipeline gating** ([contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md)): decide *at request time*, not at design time, whether to run retrieval, hybrid search, or reranking at all — based on document count, token size, and query shape.
- **Prompt Caching as a default** ([prompt-caching/radix-tries-and-caching.md](prompt-caching/radix-tries-and-caching.md)): long static system prompts, tool schemas, and multi-turn chat history are the highest-value targets — cache hit rates on these are routinely 90%+ across users/turns.
- **Perceived-latency decoupling** ([production-patterns/asynchronous-verification-updates.md](production-patterns/asynchronous-verification-updates.md)): anything that doesn't block *correctness of what's shown right now* (fact-checking, citation verification) should run async and patch the UI, not gate the first token.
- **Lightweight models for orchestration** ([query-transformation/agentic-routing.md](query-transformation/agentic-routing.md)): routing/classification decisions should never use the primary generation model — use a small, fast model with enforced structured output, and put deterministic rule checks before the LLM call.
