# Contextual Retrieval  \[Good Practice\]

# Concept

## **Contextual Retrieval** (**Context Injection at Ingestion**)

It is an advanced RAG technique designed to solve a fundamental flaw in standard text chunking: **the loss of global document context.** 

When standard RAG splits a multi-page document into standalone text chunks (e.g., 500-token blocks), individual chunks lose crucial surrounding context. If Chunk \#47 says, *"The company's revenue grew by 18% in Q2,"* an embedding model or keyword index cannot know *which* company or year that statement refers to. 

Contextual Retrieval solves this by **pre-enriching each chunk with succinct, document-wide context *before* embedding and indexing it.** 

| Similar parts to Multi-Vector Both techniques target the exact same fundamental RAG problem: How do you preserve high-level semantic context while maintaining targeted retrieval precision? However, they solve it at different stages of the database and retrieval pipeline.  Core Difference Context Injection: Transforms the text *before* embedding/indexing. It bakes global context directly into a single chunk's text representation.  Multi-Vector Architectures: Decouples indexing from retrieval payloads. It creates multiple representation vectors per chunk/document while keeping the underlying text intact.  |
| :---- |

---

### Core Architecture

Instead of directly storing raw chunks in your vector database or search index, the ingestion pipeline passes each raw chunk through a fast LLM alongside the full document (or an outline/summary of the full document) to prepended contextual explanations. 

```
+-------------------+
| Original Document |
+---------+---------+
          |
          | Chunking Strategy (e.g., Semantic / Token)
          v
+-------------------+
|    Raw Chunk       |  +  [ Full Document / High-Level Context ]
+---------+---------+
          |
          v
+---------------------------------------------------------------+
| LLM Context Generation Prompt                                  |
| "Explain where this chunk fits in the overall document..."     |
+---------------------------------------------------------------+
          |
          v
+---------------------------------------------------------------+
| Generated Context (1-3 sentences)                              |
+---------------------------------------------------------------+
          |
          v
+---------------------------------------------------------------+
| Contextualized Chunk = [ Generated Context ] + [ Raw Chunk ]|
+---------------------------------------------------------------+
          |
          +--------------------+
          |                    |
          v                    v
+-------------------+     +-------------------+
| Dense Vector Model|     | BM25 / Sparse DB  |
|  (Embeddings DB)   |     |  (Lexical Index)   |
+-------------------+     +-------------------+
```

**Hybrid Search (Highly Recommend)**

```
[ INGESTION PHASE ]                          [ RETRIEVAL PHASE ]

+---------------------+                      +---------------------+
| Context Injection    |                      | Hybrid Search        |
| (LLM prepends context) |                    | (Vector Search + BM25)|
+-----------+-----------+                     +-----------+-----------+
            |                                             |
            v                                             v
Bakes missing keywords &                     Queries both indices at once
global meaning into chunk text.              and merges the results.
```
*it permanently modifies the raw text payload before any indexing happens.*

\- \- \- \- \- \- \- \- \-

Both needs the combined string (prepend context + original chunk)

**1. Why BM25 Needs the Combined String**

BM25 calculates word frequencies across the document.

- It needs the **Prepended Context** to grab crucial, missing proper nouns and keywords (e.g., `ACME Corp`, `2025`, `Q3`).
- It needs the **Original Chunk** to grab specific metrics, action items, or localized terms (e.g., `28.4%`, `operating margins`).

If a user searches for `ACME Corp Q3 operating margins`, BM25 scores high because it finds `ACME Corp Q3` in the context header and `operating margins` in the original chunk text right below it.

**2. Why the Embedding Model Needs the Combined String**

Embedding models use self-attention mechanisms to understand how words interact with each other.

- If you only embed the original chunk, the vector lacks the overarching topic (semantic drift).
- If you only embed the context summary, you lose all the precise details contained in the chunk.
- **By embedding the combined string**, the transformer model calculates attention weights *between* the context and the chunk text. This generates a single, highly accurate vector that represents *"these specific chunk details within this specific document topic."*

---

### Example

#### 1\. Prompt Template

\<document\>  
\[Full text of ACME Corp FY24/25 Financial Report...\]  
\</document\>

Here is a chunk from the document:  
\<chunk\>  
Operating margins improved to 24.3%, up 150 basis points year-over-year. Driver included strong adoption of the Enterprise SaaS tier.  
\</chunk\>

Provide a short, 1-2 sentence context to situate this chunk within the overall document.  
Do not explain the prompt, respond only with the concise context.

\- \- \- \- \- \- \- \-

#### 2\. Prepend Generated Context

**Generated Context:** *"This chunk is from ACME Corp's Q3 FY2025 financial update, specifically discussing the performance and profitability drivers of the Cloud Software division."*

**Final Indexed Text:**  
**\[Context: This chunk is from ACME Corp's Q3 FY2025 financial update, specifically discussing the performance and profitability drivers of the Cloud Software division.\]**  
Operating margins improved to 24.3%, up 150 basis points year-over-year. Driver included strong adoption of the Enterprise SaaS tier.
