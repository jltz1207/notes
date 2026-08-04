# Chunking (Advanced)

# Overview

| Concept / Principle | Category | Primary Focus & Rationale |
| :---- | :---- | :---- |
| **Hybrid Search & Reranking** | **Retrieval** | Operates dynamically at query time to search across dense/sparse representations and re-order candidate results. |
| **Query Transformation Strategies**  *(HyDE, Sub-Query Decomposition)* | **Retrieval** | Modifies or expands the user's prompt before hitting the index; no impact on how text is stored. |
| **Hierarchical / Summary Indexing** | **Both** | **Chunking/Ingestion:** Summaries, maps, and child/parent nodes are pre-computed. **Retrieval:** Queries are dynamically routed to summary vs. detailed nodes. |
| **Active-Source Vector Filtering** | **Both** | **Chunking/Ingestion:** Attaching metadata tags (document\_id) to vector payloads. **Retrieval:** Executing JSON pre-filters against the store based on active UI state. |
| **State-Aware Context Allocation** | **Retrieval** | Decides how to assemble retrieved context into the final prompt context budget dynamically based on UI selections. |
| **Prompt Efficiency & Memory Management**  *(Prompt Caching, Isolation)* | **Retrieval** | Manages LLM context windows, prompt structure, and provider token caching during model execution. |
| **Attribution Metadata Pipeline** | **Chunking to Vector Store** | Direct ingestion work: parsing text into structured chunks, binding exact line/page offsets, and writing JSON metadata to the DB payload. |
| **Citation Constraints & Post-Verification** | **Retrieval** | Prompt engineering constraints and post-processing steps executed during/after LLM response generation. |
| **Query Routing / Agentic RAG** | **Retrieval** | Orchestration layer before or above retrieval that directs query paths (bypass search vs. multi-step agent vs. standard RAG). |
| **Studio / Artifact Generation** | **Retrieval** | Downstream application features consuming retrieved chunks to generate specialized output formats. |
| **RAG Evaluation Framework**  *(RAGAS / TruLens)* | **Both** | Evaluates **Retrieval** (Context Recall, Context Precision) alongside **Generation/Chunking** (Faithfulness, Answer Relevance). |
