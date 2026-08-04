# Sub-Query Decomposition

## Problem

Imagine a user asking:  
> *"How does the revenue growth of Product A in 2024 compare to Product B's market share in Asia?"*  
If you generate a single vector embedding for this entire sentence:

* The embedding becomes an "average" of four distinct concepts: *Product A*, *2024 Revenue*, *Product B*, and *Asia Market Share*.  
* Nearest-neighbor search will likely retrieve chunks that mention *Product A* and *Product B* together, but miss specific financial numbers or regional breakdowns located in separate documents or sections.

\- \- \- \- \- \- \- \- \-

## Sub-Query Decomposition

**It** is a retrieval pattern designed to solve a fundamental weakness of standard vector search: **single-vector bottlenecking on multi-part or comparative questions.**  
When a user asks a complex question, a single embedding vector fails to represent all distinct topics simultaneously, causing vector databases to return partial or irrelevant results. Sub-query decomposition breaks the prompt into independent, targeted sub-queries, executes them in parallel, and merges the retrieved contexts into a unified set before passing it to the generator LLM.

---

## LifeCycle, Steps

```
                  ┌──> Sub-Query 1 ──> Vector Search A ──┐
[Complex User Query] ──┼──> Sub-Query 2 ──> Vector Search B ──┼──> [Deduplicate & Merge] ──> [Final Synthesis]
                  └──> Sub-Query 3 ──> Vector Search C ──┘
```

### Step 1: Decomposition (LLM Router Mechanics) 

The decomposition step acts as an Intent Parser and Task Planner. Its sole responsibility is to translate a unstructured, multi-part human prompt into a clean, machine-readable array of isolated search intents. 

**1\. System Prompt**

You are an expert query optimizer for a RAG search pipeline. Your task is to analyze a complex user query and decompose it into distinct, self-contained search queries. Rules: 1\. Each sub-query must be standalone (resolve all implicit pronouns like "it", "they", "this company"). 2\. Do not invent new facts not mentioned in the user query. 3\. If the user query is already atomic/simple, return an array containing only the original query. 4\. Output strict JSON matching the requested schema. 

**2\. Standarizing Output with structure outputs**

from pydantic import BaseModel, Field  
from typing import List

class SubQueryPlan(BaseModel):  
    reasoning: str \= Field(description\="Brief explanation of why the query was or was not split.")  
    sub\_queries: List\[str\] \= Field(description\="List of atomic, self-contained search strings.")

**3 handling pronouns, contextual dependencies**

* **Query 1: `"Apple 2024 revenue"`**  
* **Query 2: `"its R&D budget"` *(Fails in vector database search because "its" lacks context)***

**The router model must explicitly rewrite coreferences to ensure every sub-query is strictly independent:**

* **Query 2 (Rewritten): `"Apple 2024 R&D budget"`**

---

## **Step 2: Concurrent Vector Retrieval**

Sequential API calls (awaiting Query 1, then Query 2, then Query 3\) multiply latency. Concurrent execution keeps the total retrieval time equal to the latency of the **single slowest query**.

```python
import asyncio

async def fetch_vector_chunks(query: str, top_k: int = 5) -> list:
    # Generates embedding and queries Vector DB asynchronously
    embedding = await embedding_service.aembed_query(query)
    results = await vector_db.asimilarity_search_by_vector(embedding, k=top_k)
    return results

async def run_parallel_retrieval(sub_queries: list[str]) -> dict[str, list]:
    # Execute all searches simultaneously
    tasks = [fetch_vector_chunks(q) for q in sub_queries]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Map queries to their retrieved chunks, filtering out failed tasks
    query_to_chunks = {}
    for q, res in zip(sub_queries, results):
        if not isinstance(res, Exception):
            query_to_chunks[q] = res
    return query_to_chunks
```

---

## Step 3: Context Merging, Deduplication, and Reranking 

```
Sub-Query Results (15 chunks total)
      |
      v
[ 1. Content-Hash Deduplication ] ──> Drops identical chunks
      |
      v
[ 2. Cross-Encoder Rerank ]      ──> Scores chunks against ORIGINAL user query
      |
      v
[ 3. Context Window Truncate ]   ──> Keeps Top-K highest scoring chunks
```

### **1\. Deduplication Strategies**

* **Exact ID / Content Hash Matching:** Chunks indexed under identical IDs (`chunk_id`) or identical MD5/SHA-256 string hashes are immediately dropped.  
* **Semantic Deduplication (Optional):** If two chunks from different sections share \>90% cosine similarity, keep only one to save prompt space.

### 

### **2\. Cross-Encoder Reranking (Crucial Step)**

Pass the deduplicated pool through a Cross-Encoder Reranker (such as Cohere Rerank, BGE-Reranker, or FlashRank):

**The Batch Calculation**

The Reranker takes the 8 deduplicated chunks and creates 8 distinct input pairs:

- Sub-chunks A (1–4):
  - Pair 1 = [Original Raw Query] + [Chunk 1]
  - Pair 2 = [Original Raw Query] + [Chunk 2]
  - …
- Sub-chunks B (5–8):
  - Pair 8 = [Original Raw Query] + [Chunk 8]

Classic failure mode in multi-topic retrieval known as Context Skew or Topic Imbalance (3 Strategies)

**1. Sub-Query Grouped Top-K Selection (Bucket Allocation)**

Instead of putting all candidate chunks from all sub-queries into one big pool and picking the top K overall, enforce a per-sub-query quota.

How it works: Preserve the mapping of which sub-query retrieved which chunks. Run the reranker on candidate chunks. Instead of selecting the global Top 4 overall, select the Top 2 chunks for Sub-Query A and the Top 2 chunks for Sub-Query B.

```python
# Conceptual Bucket Selection
grouped_results = {}
for sub_query, chunks in sub_query_to_chunks.items():
    # Rerank and pick the top N for EACH sub-query independently
    reranked_chunks = reranker.score(original_query, chunks)
    grouped_results[sub_query] = reranked_chunks[:2]  # Guarantee 2 per sub-query

# Merge the balanced buckets for final synthesis
final_context = [chunk for chunks in grouped_results.values() for chunk in chunks]
```

\- \- \- \- \- \- \- \- \- \- \- \-

**2. Maximal Marginal Relevance (MMR) / Diversity-Aware Reranking**

\- \- \- \- \- \- \- \- \- \- \- \-

**3. Dynamic Thresholding & Fallback Warning**

---

## Step 4: Final Synthesis & Prompt Structuring

The final step is to organize the retrieved fragments into a clean format for your generation model (e.g., Claude Sonnet or GPT-4o), ensuring inline attribution works cleanly. 

### **1\. Context Block Layout**

Group retrieved context clearly in the prompt so the LLM understands which chunks resolved which parts of the query:

| SYSTEM PROMPT: You are an expert analytical assistant. Synthesize a precise answer to the user's question using ONLY the retrieved context fragments below. \<retrieved\_context\>   \<chunk id="doc\_12\_p3"\>     \[Source: Q3\_Report.pdf | Page 3\]     Product A achieved a 14% revenue growth rate in 2024...   \</chunk\>   \<chunk id="doc\_45\_p12"\>     \[Source: Market\_Analysis.pdf | Page 12\]     In the Asia region, Product B holds an estimated 28% market share...   \</chunk\> \</retrieved\_context\> USER QUESTION:  How does the revenue growth of Product A in 2024 compare to Product B's market share in Asia?  |
| :---- |

### **2\. Attribution Injection**

Because chunks originate from different sub-query targets, force the LLM to map its synthesized conclusions back to specific chunk IDs:

*"Product A's revenue grew by 14% in 2024 \[doc\_12\_p3\], whereas Product B secured a 28% market share across Asia \[doc\_45\_p12\]."*
