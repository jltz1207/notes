# Chunking (Notebooklm)

adaptive splitter  

---

Context Retrieval

---

Hybrid search \+ reranking

```
[User Query] ──┬──> [Dense Vector Search]  ─┐
               └──> [Sparse BM25 Search]   ─┴──> [Reciprocal Rank Fusion] ──> [Reranker Model] ──> [Top Contexts]
```

---

Strict Source Grounding & Citation Mapping 

- **Attribution Metadata Pipeline:** During parsing, assign every chunk explicit metadata: `{ document_id, page_number, line_start, line_end, section_heading }`.  
- **Citation Constraints in Prompting:** Force the LLM to output structured inline tags (e.g., `[Doc 1, Page 3]`) for every factual claim.  
- **Post-Generation Fact-Checking:** Run a secondary verification step (or LLM call) that verifies if every generated citation actually supports the claim in the response text.


  
**Studio / Artifact Generation:** Build background workers that transform retrieved context into useful formats—such as generating **Markdown Study Guides**, **Key Takeaway Summaries**, **FAQs**, or **Audio Overviews** (via text-to-speech tools). 

**RAG Evaluation Framework:** Implement continuous automated testing using frameworks like **RAGAS** or **TruLens**. Continuously track:

1. *Faithfulness:* Is the answer derived *only* from the retrieved context?  
2. *Answer Relevance:* Did the LLM answer the user's intent?  
3. *Context Recall:* Did retrieval pull the correct chunks?

**Query Routing / Agentic RAG:** Implement an intent router. Simple lookups use standard RAG, complex reasoning triggers multi-step agents, and general conversation bypasses retrieval entirely.

---

**Prefix / Prompt Caching Integration:**

* Leverage LLM provider prompt caching (e.g., Anthropic, Gemini). Store pre-parsed document text or high-value summaries in the cache key.  
* Subsequent Q\&A queries against the same notebook hit cached tokens, dropping Time-to-First-Token (TTFT) by up to 80% and drastically reducing inference costs.

---

**Context Density Management:**

* Compress retrieved chunks into dense Markdown structures (strip boilerplate, standardize headers) before feeding them into the prompt to maximize token efficiency.

---

## **Multi-Level Indexing (Global vs. Local Retrieval)**

Standard vector search excels at needle-in-a-haystack lookups ("What was the Q3 revenue in Doc A?") but fails catastrophically at broad synthesis ("Compare the main arguments across all uploaded PDFs").

* **Hierarchical / Summary Indexing:**  
  * During ingestion, generate and store **Document-Level Summaries**, **Section Executive Summaries**, and **Entity Maps** alongside standard chunks.  
  * Route thematic or cross-document queries to these macro-summaries first rather than pulling 20 fragmented micro-chunks.


---

## **Active-Source Vector Filtering (Metadata Filtering)**

When a workspace contains dozens of uploaded documents, running a similarity search across the entire database is wasteful and risks retrieving irrelevant information from unselected files.

Instead of searching everything and filtering results later, vector databases (e.g., Pinecone, Weaviate, Qdrant, PGVector) perform **pre-filtering** using metadata attached to each text chunk during the indexing process.

* **At Ingestion Time:** Every vector chunk generated from a document is tagged with metadata, including its parent `document_id`.  
* **At Query Time:** When the user toggles a subset of documents ON, the system constructs a metadata payload alongside the user's vector query:

```json
{
  "document_id": {
    "$in": ["doc_123", "doc_456"]
  }
}
```
*(only get the vector of these two documents)*

---

**State-Aware Context Allocation:**

* Adjust token budget allocations based on active sources. If a user selects 1 document, allocate more tokens per chunk; if 10 documents are active, restrict to top-ranked parent chunks.

1. **Parent-Child Retrieval:**
   - **1 Document Active:** Retrieve the matching child chunk *plus* its full parent chunk (or full section) to give the LLM deep, continuous context.
   - **10 Documents Active:** Retrieve only the top 1 or 2 most relevant child chunks per active document, dropping the parent contexts to fit everything into the token budget.
2. **Dynamic Top-K Scaling:**
   - Adjust the number of retrieved vectors (K) dynamically based on document count (e.g., K = 5 for single doc vs. K = 20 spread across 10 docs).

```
[User Toggles Docs]
      |
      ▼
[Active-Source Vector Filter] ──> Limits search space using metadata ($in)
      |
      ▼
[State-Aware Allocator]  ──> Determines chunk size/depth based on active doc count
      |
      ▼
[LLM Prompt Payload]      ──> Highly tailored, optimal-density context window
```

| Active Document Count | Problem | Allocation Strategy | Chunk Granularity |
| :---- | :---- | :---- | :---- |
| **Focused (1–2 Docs)** | The context budget is underutilized if you only pull small snippets. | **High Depth:** Allocate more tokens per chunk. Pull larger text blocks, parent paragraphs, or full sections. | **Parent Chunks** (Detailed, exhaustive context) |
| **Broad (10+ Docs)** | The context budget will overflow if you pull large text blocks from every source. | **High Breadth:** Restrict retrieval to top-ranked parent chunks or smaller child snippets. Maximize source variety. | **Child Chunks / Summaries** (High-precision, concise context) |

---

Query Transformation : **Query Rewriting & HyDE (Hypothetical Document Embeddings):**

* Generate a hypothetical answer first, then embed that answer to retrieve similar real chunks.

---

**Sub-Query Decomposition:**

* If a user asks a complex question involving multiple entities, split it into parallel sub-queries, execute vector searches concurrently, and merge the retrieved contexts before final synthesis.

---

* **Asynchronous Verification Updates:**  
  * Stream the LLM response and inline citations immediately. Run post-generation fact-checking in a secondary background task and visually badge/highlight verified citations in real-time as the check completes.

---

## **Conversation Memory vs. Source Context Isolation**

Multi-turn chat within a document notebook easily degenerates when prior chat turns get mixed up with raw source content.

**Dual Memory Buffer:**

* Maintain two separate context streams in your prompt payload:  
  1. **Source Context:** Clean, immutable retrieved chunks/documents.  
  2. **Chat History:** Compacted summary of previous turns \+ last N raw message pairs.  
* Never let chat turn history contaminate the vector query string during retrieval—always rewrite the search query using a standalone query transformer.

---
# architect

```
[ Document Uploaded ]
          |
    ┌─────┴─────┐
    ▼           ▼
[ Store Parent Chunks ]   [ Vectorize Child Chunks ]
(KV/Document Store)       (Vector Database)
    |                           |
    └─────────┬─────────────────┘
              |
    (Wait for User Query...)
              |
    [ User Prompt Sent ]
              |
    [ Read Active Selected Doc IDs (N) ]
              |
    ┌─────────┼─────────┐
    ▼         ▼         ▼
(N = 1)   (N = 2–10)  (N = 10+)
Fetch Child ->  Fetch Child ->  Fetch Child ONLY /
Expand to Parents  Fetch Paragraphs  Summary Chunks
```

Since users upload documents incrementally (1 today, 5 tomorrow, up to the system limit), your ingestion engine **cannot depend on knowing the final document count upfront**.  
To handle this gracefully without re-indexing old files or breaking performance, software architects decouple **Data Ingestion** (static, write once) from **Retrieval Execution** (dynamic, query time).  
Here is the architectural blueprint for managing dynamic document uploads:

---
## **1\. At Ingestion Time: Immutable & Standardized Chunking**

When a document is uploaded, process it independently of everything else. It doesn’t matter if it’s the 1st or 50th document.

---
### **A. Tag Every Vector with Universal Metadata**

Store every vector with a standard schema that allows for multi-tenant and multi-file filtering.  
JSON  
{  
  "id": "vector\_99812",  
  "values": \[0.012, \-0.453, "..."\],  
  "metadata": {  
    "user\_id": "usr\_456",  
    "notebook\_id": "nb\_88",  
    "document\_id": "doc\_102",  
    "parent\_id": "parent\_doc\_102\_sec3",  
    "chunk\_type": "child", // "child", "parent", or "summary"  
    "token\_count": 256  
  }  
}

---
### **B. Index Hierarchically (Parent-Child Strategy)**

Don't just store one chunk size. At upload time, store documents at **multiple resolutions**:

* **Child Vectors:** Small chunks (100–250 tokens) embedded in the Vector DB for high precision retrieval.  
* **Parent Chunks:** Medium sections (500–1000 tokens) in a Document/KV Store for contextual depth.  
* **Document Summaries:** A high-level summary chunk generated at upload time and tagged as chunk\_type: "summary".

**Key Rule:** Ingestion is **idempotent**. You write vectors once. You never re-embed or re-chunk existing documents when a user adds a new document.

---
## **2\. At Query Time: Dynamic Runtime Adaptation**

Since the index remains static, **the query pipeline is what adapts** based on the state of the user's notebook at the exact second they press "Enter".

---
### **Step 1: Detect Notebook State**

Read the front-end state:

1. $N$ \= How many sources are **currently checked ON** by the user.  
2. $T$ \= The current prompt token limit of your LLM (e.g., 128k or 1M context window).

Python  
active\_doc\_ids \= get\_user\_selected\_doc\_ids() \# e.g., \["doc\_1", "doc\_5", "doc\_12"\]  
active\_doc\_count \= len(active\_doc\_ids)

---
### **Step 2: Dynamically Route Retrieval Strategy**

Because you pre-indexed using hierarchical chunks, you can change retrieval strategies instantly at query time based on $N$:

#### **Case A: Single Document Active ($N \= 1$)**

* **Strategy:** High-depth retrieval.  
* **Vector Target:** Retrieve top child chunks, but immediately swap them for their **Parent Chunks** or read full sections.  
* **Query Payload:**  
* Python

filter \= {"notebook\_id": "nb\_88", "document\_id": active\_doc\_ids\[0\]}  
top\_k \= 5  
\# Fetch parent chunks for deep analysis

*   
* 

#### **Case B: Moderate Documents Active ($N \= 2 \\text{ to } 10$)**

* **Strategy:** Balanced precision RAG.  
* **Vector Target:** Retrieve top child chunks, fetch adjacent surrounding paragraphs, and distribute budget proportionally ($Top\\\_K \\text{ per doc} \= \\frac{\\text{Total Context Budget}}{N}$).  
* **Query Payload:**  
* Python

filter \= {  
    "notebook\_id": "nb\_88",   
    "document\_id": {"$in": active\_doc\_ids},  
    "chunk\_type": "child"  
}  
top\_k \= 15 \# Spread across active sources

*   
* 

#### **Case C: Mass Active Documents ($N \= 10 \\text{ to } 50+$)**

* **Strategy:** High-breadth summary/snippet search.  
* **Vector Target:** If $N$ is very large, retrieve **Document Summaries** first to identify which documents even matter, OR retrieve strictly small child snippets without parent expansion.  
* **Query Payload:**  
* Python

\# Optional Stage 1: Search ONLY summary chunks across all 50 docs  
filter \= {  
    "notebook\_id": "nb\_88",   
    "document\_id": {"$in": active\_doc\_ids},  
    "chunk\_type": "summary"  
}

*   
* 

---
## **Summary Architecture**

                      \[ Document Uploaded \]  
                                │  
                  ┌─────────────┴─────────────┐  
                  ▼                           ▼  
        \[ Store Parent Chunks \]      \[ Vectorize Child Chunks \]  
        (KV/Document Store)           (Vector Database)  
                  │                           │  
                  └─────────────┬─────────────┘  
                                │  
                    (Wait for User Query...)  
                                │  
                    \[ User Prompt Sent \]  
                                │  
               \[ Read Active Selected Doc IDs (N) \]  
                                │  
    ┌───────────────────────────┼───────────────────────────┐  
    ▼                           ▼                           ▼  
(N \= 1\)                     (N \= 2–10)                  (N \= 10+)  
Fetch Child \-\>              Fetch Child \-\>              Fetch Child ONLY /  
Expand to Parents           Fetch Paragraphs            Summary Chunks

By decoupling storage from execution:

1. **Uploads are fast and cheap** because they don't care about the total number of files.  
2. **Queries are accurate** because the token allocation logic adapts on the fly to however many files are active right now.






