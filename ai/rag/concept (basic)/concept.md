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

# Prompt Caching

## Explanation (Prompt Caching)

When you send a large document to an LLM (like Claude or Gemini) along with a question, the model has to process every single word of that document before it can start generating an answer.  
**Prompt Caching** allows the LLM provider to store (cache) those document tokens in their memory for a short period. Instead of re-reading the entire document every time you ask a new question, the model reads it **once**, saves the state, and reuses it.

| Who? The LLM Server performs the prompt caching.  What it holds? The model's intermediate attention states—specifically, the Key-Value (KV) tensors calculated during transformer attention processing.  Where it is stored? RAM inside the LLM Server How it operates: When an incoming token sequence reaches the LLM execution node, the engine hashes the token prefix, matches it against its block pool/radix tree, loads the matching KV tensors directly into the attention layers, and only computes attention for the new suffix tokens.   |
| :---- |

---

## Explanation (Radix Tries)

- is a space-optimized tree data structure used to store and search sequences of elements—such as strings, numbers, or token IDs.   
- It is a variation of a standard **Trie** (Prefix Tree), but with one key difference: **nodes with only one child are merged (compressed) into a single edge.** 

### Example 1\) Simple

To understand a Radix Trie, compare it directly to a standard Trie using the words **`"cat"`, `"car"`, and `"cart"`**: 

| Standard Trie (Uncompressed)  | Radix Trie (Compressed)  |
| ----- | ----- |
| In a basic Trie, every single character gets its own node, creating long single-child chains.  | A Radix Trie compresses contiguous nodes that do not branch into a **single edge label**:  |
| `[ROOT] → 'c' → 'a' → 't' / 'r' → 't'` (each letter is its own node) | `[ROOT] → "ca" (merged 'c'+'a') → "t" / "r" → "t"` (or merged as "rt") |

### Example 2\) With Token ID

**Prompt 1:** `"System: You are an AI assistant. User: Explain AI."`  
**Prompt 2:** `"System: You are an AI assistant. User: Explain ML."`  
**Prompt 3:** `"System: You are an AI agent. User: Write code."`

| Prompt | Token ID Sequence | Shared Prefix |
| :---- | :---- | :---- |
| **Prompt 1** | `[101, 400, 500, 200, 888]` | Shares `[101, 400, 500]` with P2; shares `[101, 400]` with P3 |
| **Prompt 2** | `[101, 400, 500, 200, 999]` | Shares `[101, 400, 500]` with P1; shares `[101, 400]` with P3 |
| **Prompt 3** | `[101, 400, 600, 300, 777]` | Shares `[101, 400]` with P1 and P2 |

```
                            [ ROOT ]
                              |
                Edge: [101, 400]  ("System: You are an AI")
                              |
                        ( Node A )  <-- GPU Block #0
                       /                          \
   Edge: [500] ("assistant.")          Edge: [600, 300, 777] ("agent. User: Write code.")
              |                                     |
          ( Node B )  <-- GPU Block #1        ( Node D )  <-- GPU Block #4
         /                    \
Edge: [200, 888]        Edge: [200, 999]
("User: Explain AI")    ("User: Explain ML")
        |                       |
    ( Node C )              ( Node E )
        |                       |
   GPU Block #2            GPU Block #3
```

---

## Demo

### 1\. System Architecture Setup 

- the server divides GPU memory into **fixed-size blocks** (e.g., 16 tokens per block).   
- Instead of hashing raw text strings, it builds a **Radix Trie** of actual numerical **Token IDs** pointing directly to physical GPU memory addresses. 

```
[ GPU VRAM ]
+-------------------------------------------------------------+
| 1. Paged KV Memory Pool (Physical CUDA Tensors)              |
|    Block 0: [KV Tensors]   Block 1: [KV Tensors]  ...        |
+-------------------------------------------------------------+
| 2. Trie / Radix Tree Index (Token Mapping Data Structure)    |
|    Root -> Block 0 [Token 0..15] -> Block 1 [Token 16..31]   |
+-------------------------------------------------------------+
```

---

### 2\. Request 1 Execution 

- An API call arrives with a 32-token System Prompt and a User Query. 

| \# 1\. API Request arrives at LLM Server raw\_text \= "System Instruction: You are an expert assistant. ... \\nUser: What is AI?" \# 2\. Tokenizer converts text to Token IDs tokens \= \[101, 453, 9821, ..., 2004, 9921\]  \# Total 34 tokens \# Token 0..31  \= 32-token System Prompt \# Token 32..33 \= 2-token User Query ("What is AI?")  |
| :---- |

### **Execution Flow inside the LLM Server:**

**1\. Prefix Match Lookup:**  
The server checks its Radix Tree against the id of tokens\[0..31\]. The tree is empty \-\> **Cache Miss**.  
	

| The id will be generated by hash function for a token prefix (such as tokens\[0..31\]  ) |
| :---- |

\- \- \- \- \- \- \- \- \-

**2\. Block Allocation:**  
The memory manager allocates 3 physical GPU memory blocks: (store 16 bits only)

* **Block 0:** Reserved for Tokens 0 to 15  
  * **Block 1:** Reserved for Tokens 16 to 31  
  * **Block 2:** Reserved for Tokens 32 to 33 (User Query)

```
[ ROOT ]
   |
Edge Label: [101, 453, ..., 1012] (Tokens 0..15)
Text: "System: You are an expert assistant."
   |
( Node A )  <-- GPU Block #0 (CACHE HIT)
   /                                          \
Edge Label: [1996, 2012, ..., 1029]      Edge Label: [1996, 2012, ..., 8812]
Tokens 16..31 (Request 1)                Tokens 16..31 (Request 2)
Text: " User: What is AI?"                Text: " User: Explain ML."
   |                                          |
( Node B )                                ( Node C )  <-- GPU Block #2 (NEW COMPUTATION)
   |                                          |
GPU Block #1                              GPU Block #2
```

\- \- \- \- \- \- \- \- \-

3\. **Cache Registration:**

Because Block 0 and Block 1 are completely full (16 tokens each), the scheduler registers their hashes and Token IDs into the Radix Tree Index.

```
Radix Tree State after Request 1:
Root
└── [Token IDs 0..15]   --> Points to GPU Block 0 (Ref Count: 0)
    └── [Token IDs 16..31] --> Points to GPU Block 1 (Ref Count: 0)
```

---

## **3\. Request 2 Execution (Subsequent Call / Cache Hit)**

A second API call arrives containing the **exact same 32-token System Prompt**, but with a **new 2-token User Query** ("What is ML?").

```python
tokens = [101, 453, 9821, ..., 3105, 8812]
# Token 0..31  = Identical 32-token System Prompt
# Token 32..33 = 2-token User Query ("What is ML?")
```

### **Execution Flow inside the LLM Server:**

1. **Prefix Match Lookup:**  
   The server walks the Radix Tree starting from tokens\[0\].  
   * Matches tokens\[0..15\] $\\rightarrow$ **Hit** on Block 0  
   * Matches tokens\[16..31\] $\\rightarrow$ **Hit** on Block 1  
   * Result: **32 tokens matched** (Cache Hit).  
2. **Zero-Compute Bypass:**  
   The server allocates only **one** new GPU memory block (**Block 3**) for the remaining 2 uncached query tokens.  
   * It skips computing the Query (Q), Key (K), and Value (V) projections for the first 32 tokens.

# notes

Blocks Required for System Messages 

Because each physical GPU VRAM block holds **16 tokens,** you can calculate the required blocks using integer division:

Blocks Required = ⌈System Prompt Tokens / 16⌉

- the blocks store sequentially based on the context

\- \- \- \- \- \- \- \- \- \- \- \- \-

- Everyone shared the same Radis tree

\- \- \- \- \- \- \- \- \- \- \- \- \-

The duration that a prompt cache lasts in GPU memory depends on the **eviction policy** and **traffic load** of the LLM inference server. 

- LRU (Least Recent Used)  
- TTL (Time-To-Live)

\- \- \- \- \- \- \- \- \- \- \- \- \-

Prompt caching saves three primary types of operational and computational overhead on the **LLM Inference Server** 

### **1\. Compute Overhead (GPU FLOPs)**

* **What is saved:** Transformer self-attention matrix multiplications for pre-existing tokens.  
* **Mechanism:** In a standard Transformer forward pass, computing attention for $N$ prompt tokens requires O(N^2) floating-point operations (FLOPs). By loading the pre-computed Key-Value ($KV$) tensors directly from memory, the GPU skips calculating $Q, K, V$ projections and matrix multiplications for those cached tokens, executing only $\\mathcal{O}(1)$ memory reads instead.

### **2\. Time-To-First-Token (TTFT) Latency**

* **What is saved:** Execution delay before the model outputs its first generated token.  
* **Mechanism:** Prefill latency scales heavily with prompt length. Skipping the compute-heavy prefill phase for long system prompts, tool schemas, or retrieved documents reduces TTFT from seconds down to milliseconds.

### **3\. Energy and Power Consumption**

* **What is saved:** GPU thermal design power (TDP) draw and energy usage per request.  
* **Mechanism:** Matrix multiplication on Tensor Cores is extremely power-intensive. Reading cached tensors from high-bandwidth memory (HBM) consumes significantly less energy per token than recalculating self-attention layers on GPU compute cores.

# Why Cache Hits Happen Frequently

## **1\. Long, Static System Prompts & Tool Definitions**

Modern AI applications (like coding agents, customer support bots, or document analyzers) append massive system instructions, formatting rules, and API tool schemas (JSON function definitions) to every single request.

**Example**  
System Prompt: 2,500 tokens of rules, tools, and persona\] \+ \[User Message: 15 tokens\] 

Every single user interacting with that application shares the **exact same 2,500-token prefix**. Even if 10,000 different users ask completely different questions, the server gets a **99% cache hit** on the first 2,500 tokens for every request. 

---

## 2\. Multi-Turn Chat & Conversation History

In a chat session, every new turn re-sends the entire preceding conversation history:

* **Turn 1:** \[System Prompt\] \+ \[User Q1\] \+ \[Assistant A1\] $\\rightarrow$ *Computed & Cached*  
* **Turn 2:** \[System Prompt\] \+ \[User Q1\] \+ \[Assistant A1\] \+ \[User Q2\] $\\rightarrow$ **Cache Hit** on Turn 1 history\!  
* **Turn 3:** \[System Prompt\] \+ \[User Q1\] \+ \[Assistant A1\] \+ \[User Q2\] \+ \[Assistant A2\] \+ \[User Q3\] $\\rightarrow$ **Cache Hit** on Turns 1 & 2 history\!

The Radix Tree matches the entire conversation prefix up to the latest message, so only the newest user query requires GPU computation.

---

## 3\. RAG (Retrieval-Augmented Generation) & Large Document QA

When users query large static documents (e.g., a 50-page PDF manual, a legal contract, or a codebase repository), applications pin the document context at the start of the prompt:

* **User A:** `[PDF Context: 10,000 tokens] + [Question: "What is the policy?"]`  
* **User B:** `[PDF Context: 10,000 tokens] + [Question: "Summarize Section 4."]`

Because the 10,000-token document prefix is identical, User B gets an immediate cache hit on the entire document.

# Code (langchain)

## Example (Claude)

import os  
from langchain\_anthropic import ChatAnthropic  
from langchain\_core.messages import SystemMessage, HumanMessage

\# Initialize the model  
llm \= ChatAnthropic(  
    model\="claude-3-5-sonnet-20241022",  
    temperature\=0  
)

\# Define a long system prompt with cache\_control marked on the content block  
system\_prompt\_text \= "You are an enterprise support bot..." \+ (" long prompt context " \* 500)

messages \= \[  
    SystemMessage(  
        content\=\[  
            {  
                "type": "text",  
                "text": system\_prompt\_text,  
                \# Highlight: Tells Claude to cache everything up to this block  
                "cache\_control": {"type": "ephemeral"}  
            }  
        \]  
    ),  
    HumanMessage(content\="What is my account status?")  
\]

\# First Call: CACHE MISS (Computes prefill & caches GPU blocks)  
response\_1 \= llm.invoke(messages)  
print("Call 1 Token Usage:", response\_1.usage\_metadata)

\# Second Call: CACHE HIT (Reuses the cached system prompt from Radix Tree)  
response\_2 \= llm.invoke(messages)  
print("Call 2 Token Usage:", response\_2.usage\_metadata)

---

OpenAi, Deepseek (cache automatically)

x

---

# Good Metadata Extraction \[Good Practice\]

# Hybrid Search  \[Good Practice\]

**Hybrid Search** 

- technique that combines two distinct paradigms of information retrieval:  
1. **Dense Vector Search** **(Semantic)**  
2. **Sparse Search** **(Keyword/Lexical)**

- While standard vector search is great at understanding conceptual meaning, it frequently fails at exact token matching, proper nouns, and alphanumerics (like serial numbers or API endpoint names). Hybrid search bridges this gap to ensure both contextual depth and exact precision. 

---

### 

### **A. Dense Retrieval (Semantic Search)**

* **How it works:** Passages and queries are converted into high-dimensional vector embeddings using a pre-trained embedding model (e.g., OpenAI text-embedding-3, BGE, Cohere v3). Retrieval is calculated using distance metrics such as Cosine Similarity, Dot Product, or Euclidean Distance (L2).  
* **Strengths:** Captures synonyms, implicit intent, domain context, and multilingual concepts.  
* **Weaknesses:** Struggles with rare terms, out-of-vocabulary acronyms, part numbers, exact code snippets, and fine-grained metadata filtering.

\- \- \- \- \- \- \- \- \- \-

### **B. Sparse Retrieval (Lexical / Keyword Search)**

* **How it works:** Tokenizes text into sparse vector representations where dimensions correspond to unique words in a vocabulary. Standard algorithms include **BM25**, **TF-IDF**, or neural sparse representations (e.g., **SPLADE**).  
* **Strengths:** High precision for exact string matches, unique IDs, names, and error codes.  
* **Weaknesses:** Completely blind to intent, context, and rephrasing (e.g., searching for "auto repair" won't match "car maintenance").

**Step 1: Text Tokenization & Normalization**

Before indexing or searching, the raw text (both documents and queries) undergoes preprocessing to standardize tokens:

1. **Tokenization:** Breaking text into individual units (words, terms, or n-grams).
2. **Lowercasing & Normalization:** Converting all text to lowercase and removing punctuation or special characters.
3. **Stop-word Removal** (Optional): Filtering out hyper-frequent, low-information words (e.g., "the", "is", "at").
4. **Stemming / Lemmatization:** Reducing words to their root forms (e.g., "running", "runs", "ran" → "run").

Example:

Query: "How to index documents?" → Tokens: ["index", "document"]

**Step 2: Index Construction via Inverted Index**

Sparse retrieval is lightning-fast because documents are indexed using an Inverted Index data structure rather than scanning the entire corpus line by line.

An inverted index maps every unique term in the vocabulary to a list of document IDs (called a **Postings List**) where that term appears, along with frequency metrics.

**Building the Postings List:**

Suppose we have three documents:

- **Doc 1:** *"Fast vector search"*
- **Doc 2:** *"Fast search algorithms"*
- **Doc 3:** *"Vector database indexing"*

The inverted index maps terms to their locations:

| Term | Postings List (Doc ID, Term Frequency *tf*) |
| :---- | :---- |
| algorithm | (Doc 2, tf=1) |
| database | (Doc 3, tf=1) |
| fast | (Doc 1, tf=1), (Doc 2, tf=1) |
| indexing | (Doc 3, tf=1) |
| search | (Doc 1, tf=1), (Doc 2, tf=1) |
| vector | (Doc 1, tf=1), (Doc 3, tf=1) |

**Step 3: Calculating Relevance Weights (BM25 Algorithm)**

Simply counting word overlaps isn't enough because common words appear often without adding value. Sparse retrieval uses term weighting systems, most notably **BM25 (Best Matching 25)**, an evolution of TF-IDF.

BM25 scores a document *D* for a query *Q* containing terms *q₁, q₂, …, qₙ*:

Score_BM25(D, Q) = Σᵢ IDF(qᵢ) · [f(qᵢ, D) · (k₁ + 1)] / [f(qᵢ, D) + k₁ · (1 − b + b · |D|/avgdl)]

**Key Mathematical Elements:**

1. **Inverse Document Frequency (IDF):** Penalizes terms that appear across many documents in the corpus. Rare terms (e.g., "hybid", "PostgreSQL") yield a higher weight than common ones (e.g., "system").

   IDF(qᵢ) ≈ ln((N − n(qᵢ) + 0.5) / (n(qᵢ) + 0.5) + 1)

   (Where *N* is total documents, and *n(qᵢ)* is the number of documents containing term *qᵢ*.)

2. **Term Frequency Saturation (*f(qᵢ, D)* and *k₁*):** Measures how often term *qᵢ* appears in document *D*. The parameter *k₁* (typically 1.2 to 2.0) controls saturation. If a term appears 10 times vs. 1 time, it gets a higher score, but 100 times won't linearly scale the score to prevent keyword stuffing.

3. **Document Length Normalization (|D|, avgdl, and *b*):** Penalizes long documents because they naturally contain more words. The parameter *b* (typically 0.75) controls how aggressively long documents are scaled down relative to the average document length (avgdl).

**Step 4: Query Execution & Candidate Intersection**

When a user submits a query, sparse retrieval performs the following runtime steps:

1. **Extract & Weight Query Terms:** Parse the user query into normalized tokens.
2. **Fetch Postings Lists:** Look up the postings list for each query token in the inverted index.
3. **Intersect Postings (WAND / Block-Max WAND):** Instead of calculating the full BM25 score for every document that contains at least one token, modern engines use algorithms like **WAND (Weak AND)**.
   - WAND computes an upper bound potential score for documents.
   - It skips reading postings lists for documents that mathematically cannot beat the top-*k* candidate threshold, dramatically increasing query throughput.
4. **Aggregate Scores:** For the surviving candidate documents, sum the BM25 contributions across all matching terms.

**Step 5: Learned / Neural Sparse Models (Modern Variant)**

Standard BM25 relies purely on exact token matching. However, modern sparse retrieval systems often use **Learned Sparse Representations** (such as **SPLADE** or **uniCOIL**).

Instead of simple word counts, a language model (like BERT) processes the document text to predict sparse vector weights:

1. **Term Expansion:** The neural model inserts relevant synonyms into the document's sparse vector even if they weren't in the original text (e.g., if the text says "car", it may add a non-zero weight to the index dimension for "automobile").
2. **Contextual Weighting:** The model generates contextual term weights directly rather than relying solely on static BM25 formulas.
3. **Inverted Index Storage:** The output is still stored as a sparse inverted index, preserving the rapid lookup speeds of classic lexical search while gaining semantic awareness.

---

# code

import os  
from langchain.retrievers import EnsembleRetriever  
from langchain\_community.retrievers import BM25Retriever  
from langchain\_community.vectorstores import FAISS  
from langchain\_core.documents import Document  
from langchain\_openai import OpenAIEmbeddings

\# 1\. Prepare sample data  
documents \= \[  
    Document(page\_content\="The Python programming language is great for data science and AI."),  
    Document(page\_content\="Java is an object-oriented programming language popular in enterprise environments."),  
    Document(page\_content\="The HTTP 500 status code means Internal Server Error."),  
    Document(page\_content\="Snakes are limbless, elongated reptiles of the suborder Serpentes."),  
\]

\# 2\. Setup Sparse Retriever (BM25 for keyword search)  
bm25\_retriever \= BM25Retriever.from\_documents(documents)  
bm25\_retriever.k \= 2  \# Top K results from keyword search

\# 3\. Setup Dense Retriever (FAISS \+ OpenAI for semantic search)  
embeddings \= OpenAIEmbeddings(model\="text-embedding-3-small")  
vectorstore \= FAISS.from\_documents(documents, embeddings)  
dense\_retriever \= vectorstore.as\_retriever(search\_kwargs\={"k": 2})

\# 4\. Create Hybrid Search via EnsembleRetriever  
\# weights control the emphasis \[Sparse (Keyword), Dense (Semantic)\]  
ensemble\_retriever \= EnsembleRetriever(  
    retrievers\=\[bm25\_retriever, dense\_retriever\],  
    weights\=\[0.5, 0.5\]  
)

\# 5\. Perform Queries  
print("--- Keyword Query Test \---")  
query\_1 \= "HTTP 500 status code"  
results\_1 \= ensemble\_retriever.invoke(query\_1)  
for doc in results\_1:  
    print(f"- {doc.page\_content}")

print("\\n\--- Semantic Query Test \---")  
query\_2 \= "Tell me about slithering reptiles"  
results\_2 \= ensemble\_retriever.invoke(query\_2)  
for doc in results\_2:  
    print(f"- {doc.page\_content}")

# EnsembleRetriever (langchain)

`EnsembleRetriever` is a class in LangChain that allows you to **combine and re-rank the results of multiple retrievers** into a single, unified output.

Instead of relying on just one retrieval method (like vector similarity or exact keyword matching), `EnsembleRetriever` lets you run multiple algorithms in parallel and merge their lists using **Reciprocal Rank Fusion (RRF)**.

**How It Works**

1. **Parallel Execution:** When given a query, it passes it to every retriever added to the ensemble (e.g., BM25 keyword retriever + FAISS vector retriever).
2. **Scoring via RRF:** It looks at where each document ranked in each individual retriever's results and applies the Reciprocal Rank Fusion formula:

   RRF_Score(d ∈ D) = Σ_{r∈R} w_r / (60 + r(d))

   - *r(d)* is the rank position of document *d* in retriever *r*.
   - *w_r* is the weight assigned to that specific retriever.
   - 60 is a standard smoothing constant to avoid over-penalizing lower ranks.
3. **Unified Ranking:** Documents that score well across *multiple* retrievers (or rank exceptionally high in one heavily weighted retriever) bubble up to the top of the final output.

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

# Code

## Code

import os  
import asyncio  
from typing import List

from langchain\_core.documents import Document  
from langchain\_core.prompts import ChatPromptTemplate  
from langchain\_anthropic import ChatAnthropic  
from langchain\_huggingface import HuggingFaceEmbeddings  
from langchain\_chroma import Chroma  
from langchain\_community.retrievers import BM25Retriever  
from langchain.retrievers import EnsembleRetriever

\# 1\. Setup Models & Environment  
os.environ\["ANTHROPIC\_API\_KEY"\] \= "your-anthropic-api-key-here"

\# Fast LLM for ingestion-time context generation  
llm \= ChatAnthropic(model\="claude-3-haiku-20240307", temperature\=0)

\# Dense Embeddings  
embeddings \= HuggingFaceEmbeddings(model\_name\="all-MiniLM-L6-v2")

\# Context Injection Prompt  
context\_prompt \= ChatPromptTemplate.from\_template(  
    """\<document\>  
{document\_text}  
\</document\>

Here is a chunk from the document:  
\<chunk\>  
{chunk\_text}  
\</chunk\>

Provide a short 1-2 sentence context to situate this chunk within the overall document for search indexing. Respond ONLY with the context."""  
)

\# 2\. Contextual Ingestion Pipeline  
async def generate\_contextual\_documents(full\_doc\_text: str, raw\_chunks: List\[str\]) \-\> List\[Document\]:  
    """Generates context for each chunk in parallel and creates LangChain Document objects."""  
     
    \# Create batch inputs for parallel LLM invocation  
    batch\_inputs \= \[  
        {"document\_text": full\_doc\_text, "chunk\_text": chunk}  
        for chunk in raw\_chunks  
    \]  
     
    \# Use LangChain LCEL chain  
    chain \= context\_prompt | llm  
     
    print("--- Generating Contexts concurrently via LangChain \---")  
    responses \= await chain.abatch(batch\_inputs)  
     
    langchain\_docs \= \[\]  
    for chunk, response in zip(raw\_chunks, responses):  
        context\_str \= response.content.strip()  
         
        \# Combine Context \+ Chunk as the main page\_content  
        contextualized\_content \= f"\[Context: {context\_str}\]\\n{chunk}"  
         
        \# Preserve original chunk in metadata if needed  
        doc \= Document(  
            page\_content\=contextualized\_content,  
            metadata\={"raw\_chunk": chunk}  
        )  
        langchain\_docs.append(doc)  
         
    return langchain\_docs

\# 3\. Main Pipeline Run  
async def main():  
    sample\_doc \= """  
    ACME Corp FY2025 Financial Performance Report.  
    The Cloud Infrastructure division recorded stellar performance this year.  
    Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.  
    The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool.  
    """

    raw\_chunks \= \[  
        "Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.",  
        "The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool."  
    \]

    \# Step A: Transform Chunks \-\> Contextual Documents  
    docs \= await generate\_contextual\_documents(sample\_doc, raw\_chunks)  
     
    \# Step B: Create Dense Vector Retriever (Chroma)  
    vectorstore \= Chroma.from\_documents(docs, embedding\=embeddings)  
    dense\_retriever \= vectorstore.as\_retriever(search\_kwargs\={"k": 2})

    \# Step C: Create Sparse Lexical Retriever (BM25)  
    bm25\_retriever \= BM25Retriever.from\_documents(docs)  
    bm25\_retriever.k \= 2

    \# Step D: Combine into a Hybrid Ensemble Retriever (Reciprocal Rank Fusion)  
    hybrid\_retriever \= EnsembleRetriever(  
        retrievers\=\[dense\_retriever, bm25\_retriever\],  
        weights\=\[0.5, 0.5\]  \# Balanced weight between Vector and BM25  
    )

    \# Step E: Query  
    query \= "What are the operating margins for ACME Corp Cloud Infrastructure?"  
    results \= hybrid\_retriever.invoke(query)

    print(f"\\n\=== HYBRID RETRIEVAL RESULTS FOR: '{query}' \===")  
    for idx, result in enumerate(results, 1):  
        print(f"\\n\[Result {idx}\]:")  
        print(result.page\_content)

if \_\_name\_\_ \== "\_\_main\_\_":  
    asyncio.run(main())

\- \- \- \- \- \- \- \- \- \- \-

## Why store raw\_chunk in Metadata?

Storing `raw_chunk` in the metadata serves as a **pass-through payload**. It gives you total control over what is fed to the final LLM during generation: 

### **Option A: Standard Generation (Pass Full Contextualized Text)**

If you return `doc.page_content` to the LLM, the LLM reads:

*"Here is context: \[Context: ACME Corp FY2025...\] Operating margins for this segment improved..."*

### **Option B: Clean Generation (Pass Un-prepended Text)**

If you want to keep your final prompt extremely clean or save token budget during generation, your retriever queries using the dense vector (calculated from the contextualized string), but extracts `doc.metadata["raw_chunk"]` to feed into the final LLM prompt:

```python
# Query vector DB using contextualized vector search
results = vectorstore.similarity_search("ACME operating margins")

# Extract only the raw chunk to build the prompt for generation
prompt_context = "\n---\n".join([doc.metadata["raw_chunk"] for doc in results])
```

# Should I use Hybrid search/contextual retrieval

```
Do your individual chunks lose meaning without surrounding text?
                (e.g., uses "it", "the company", lacks headers/dates)
                       /                                    \
                     YES                                     NO
                    /                                          \
    Does your system need to match                Does your system need to match
    exact terms (part #s, names)?                  exact terms (part #s, names)?
       /                    \                          /                    \
     YES                     NO                      YES                     NO
     /                        \                       /                        \
+-------------------+ +-------------------+ +-------------------+ +-------------------+
| Context Injection | | Context Injection | |   Hybrid Search   | |  Standard Vector  |
| + Hybrid Search    | | + Vector Search    | |  (Dense + BM25)   | |  Search            |
|  (Gold Standard)   | |                    | |                   | |                   |
+-------------------+ +-------------------+ +-------------------+ +-------------------+
```

## **1\. When to Use Contextual Retrieval (Data Transformation)**

Use Contextual Retrieval whenever your raw chunks suffer from **semantic isolation**—meaning a human or an AI reading a single chunk in isolation cannot tell what document, entity, date, or topic it belongs to.

### **Ideal Scenarios:**

* **Narrative or Flowing Documents:** Long PDFs, financial reports, legal contracts, regulatory filings, or meeting transcripts where proper nouns (e.g., *"ACME Corp"*, *"Project Titan"*) are mentioned once at the top, but subsequent pages just use pronouns like *"the company"*, *"the platform"*, or *"the target"*.  
* **Codebases & API Docs:** Code blocks or function docs that reference variables without showing module/class imports or full namespace paths.  
* **Complex Multi-Topic Documents:** A 50-page document covering 10 different product lines, where a section on "Pricing" doesn't explicitly name the product being priced in every paragraph.

### **When to SKIP Contextual Retrieval:**

* **Atomic / Self-Contained Corpus:** Short Q\&A pairs, single-topic KB articles, or micro-blogs where every chunk naturally contains full context.  
* **Strict Ingestion Latency / Cost Constraints:** If you ingest millions of chunks per hour and cannot afford the LLM API cost or execution time required to process every chunk during ingestion.

## **2\. When to Use Hybrid Search (Search Mechanics)**

Use Hybrid Search (Dense Vectors \+ BM25 Lexical) whenever your users query your system using **mixed intent types**—some searching by concept, others searching by exact terms.

### **Ideal Scenarios:**

* **Technical, Medical, or Enterprise Data:** Environments where users search for both concepts (*"How do I reset my credentials?"*) and exact identifier strings (*"Error 0x80070005"*, *"JIRA-4802"*, *"SKU-9941"*).  
* **Domain-Specific Acronyms & Jargon:** When queries include proprietary codenames or rare acronyms that general-purpose embedding models haven't seen in training.  
* **When Vector Search Drops High-Precision Matches:** Dense vectors map concepts to semantic regions, but they can occasionally miss exact keyword hits in favor of "semantically similar" generic text.

### **When to SKIP Hybrid Search:**

* **Purely Conceptual Knowledge Bases:** Customer support bots answering soft, conversational questions where exact part numbers or string matches don't exist.  
* **Simplified Infrastructure Needs:** You want a minimal vector-only database stack without maintaining or tuning a sparse index (like BM25) or configuring rank fusion weights.

It helps to think of them as **complementary layers** rather than mutually exclusive choices.

* **Contextual Retrieval** is an **Ingestion-time data enhancement** (it changes *how data is stored*).  
* **Hybrid Search** is a **Retrieval-time search architecture** (it changes *how data is searched*).

While they achieve maximum performance when combined, here is a clear framework for when to use each independently—or together.

## **Decision Matrix**

                     Do your individual chunks lose meaning without surrounding text?  
                      (e.g., uses "it", "the company", lacks headers/dates)  
                                     /                         \\  
                                   YES                          NO  
                                  /                              \\  
       Does your system need to match                     Does your system need to match  
       exact terms (part \#s, names)?                      exact terms (part \#s, names)?  
            /                 \\                                /                 \\  
          YES                  NO                            YES                  NO  
          /                     \\                            /                     \\  
\+---------------------+ \+--------------------+ \+-------------------+ \+--------------------+  
|  Context Injection  | | Context Injection  | |  Hybrid Search    | | Standard Vector   |  
|  \+ Hybrid Search    | | \+ Vector Search    | |  (Dense \+ BM25) | | Search            |  
|   (Gold Standard)   | |                    | |                   | |                   |  
\+---------------------+ \+--------------------+ \+-------------------+ \+--------------------+

## **1\. When to Use Contextual Retrieval (Data Transformation)**

Use Contextual Retrieval whenever your raw chunks suffer from **semantic isolation**—meaning a human or an AI reading a single chunk in isolation cannot tell what document, entity, date, or topic it belongs to.

### **Ideal Scenarios:**

* **Narrative or Flowing Documents:** Long PDFs, financial reports, legal contracts, regulatory filings, or meeting transcripts where proper nouns (e.g., *"ACME Corp"*, *"Project Titan"*) are mentioned once at the top, but subsequent pages just use pronouns like *"the company"*, *"the platform"*, or *"the target"*.  
* **Codebases & API Docs:** Code blocks or function docs that reference variables without showing module/class imports or full namespace paths.  
* **Complex Multi-Topic Documents:** A 50-page document covering 10 different product lines, where a section on "Pricing" doesn't explicitly name the product being priced in every paragraph.

### **When to SKIP Contextual Retrieval:**

* **Atomic / Self-Contained Corpus:** Short Q\&A pairs, single-topic KB articles, or micro-blogs where every chunk naturally contains full context.  
* **Strict Ingestion Latency / Cost Constraints:** If you ingest millions of chunks per hour and cannot afford the LLM API cost or execution time required to process every chunk during ingestion.

## **2\. When to Use Hybrid Search (Search Mechanics)**

Use Hybrid Search (Dense Vectors \+ BM25 Lexical) whenever your users query your system using **mixed intent types**—some searching by concept, others searching by exact terms.

### **Ideal Scenarios:**

* **Technical, Medical, or Enterprise Data:** Environments where users search for both concepts (*"How do I reset my credentials?"*) and exact identifier strings (*"Error 0x80070005"*, *"JIRA-4802"*, *"SKU-9941"*).  
* **Domain-Specific Acronyms & Jargon:** When queries include proprietary codenames or rare acronyms that general-purpose embedding models haven't seen in training.  
* **When Vector Search Drops High-Precision Matches:** Dense vectors map concepts to semantic regions, but they can occasionally miss exact keyword hits in favor of "semantically similar" generic text.

### **When to SKIP Hybrid Search:**

* **Purely Conceptual Knowledge Bases:** Customer support bots answering soft, conversational questions where exact part numbers or string matches don't exist.  
* **Simplified Infrastructure Needs:** You want a minimal vector-only database stack without maintaining or tuning a sparse index (like BM25) or configuring rank fusion weights.

## **Summary Checklist**

| Architecture | Use When... | Main Trade-Off |
| :---- | :---- | :---- |
| **Contextual Retrieval Only** | Your documents have heavy pronoun usage or implicit context, but you want to stick to a **vector-only** database stack. | Higher LLM cost/latency at ingestion; still misses fine-grained exact-string matches. |
| **Hybrid Search Only** | Chunks are already fairly self-contained, but users search using **both** fuzzy concepts and exact IDs/keywords. | Adds database complexity (must maintain both lexical & vector indexes \+ fusion algorithm). |
| **Contextual Retrieval \+ Hybrid Search** | You have complex, long-form documents AND users require both conceptual understanding and exact term precision. | **Best overall accuracy** (\~35-50% reduction in retrieval failure), but higher ingestion cost. |

# determination

## **What to Define Before Deployment (Static Infrastructure)**

Before deploying, your application infrastructure must be wired to handle all modes:

1. **Indexed Dual Representations:** Dense vectors (for semantic search) \+ Sparse BM25 tokens (for keyword matching) created at ingestion time.  
2. **Reranker Model Availability:** Cross-Encoder endpoint or local model loaded in memory ready to accept candidate lists.  
3. **Configuration Defaults:** Default top-K values, weights (e.g., 0.7vector / 0.3 BM25), and maximum token limits.

---

## **When to Gate Steps dynamically at Runtime**

At query time, evaluate these conditions to decide which components to run:

### **1\. Bypass Search & Rerank Entirely**

* **Condition:** The user selected 1 document, and that document’s total token count fits inside your context window (e.g., a 2,000-token PDF).  
* **Decision:** **Skip Hybrid Search and Skip Rerank.** Feed the full raw document directly to the prompt.  
* **Why:** Running retrieval on a file that already fits in memory adds 200-500 ms of latency for zero gain.

### **2\. Skip Reranking (Hybrid Search Only)**

* **Condition:**  
  * The initial retrieval returned very few candidate chunks (\<= 3 chunks match the metadata filter).  
  * *OR* The query is an interaction with a strict latency budget (e.g., real-time autocomplete or streaming conversational filler).  
* **Decision:** **Run Hybrid Search, Skip Reranker.**  
* **Why:** Reranking 2 or 3 chunks adds 50-150 ms of cross-encoder latency without providing any re-ordering benefit.

### **3\. Use Full Hybrid Search \+ Reranking**

* **Condition:**  
  * N \> 1 active documents selected *OR* document token count exceeds prompt budget.  
  * Candidate retrieval yields 10-50+ chunks from dense and sparse vector lookups.  
* **Decision:** **Run Hybrid Search $\\rightarrow$ Reciprocal Rank Fusion (RRF) \-\> Reranker.**  
* **Why:** High-candidate environments suffer from "Lost in the Middle" syndrome. The reranker compresses the top 50 candidates down to the top 5 most relevant chunks.

| Scenario | Hybrid Search? | Rerank? | Rationale |
| :---- | :---- | :---- | :---- |
| **1 Small Active Doc** | ❌ No | ❌ No | Send whole doc directly; vector search isn't needed. |
| **1 Very Large Doc / Book** | ❌ No (Dense Only) | ✅ Yes | Deep retrieval; vector search \+ rerank finds exact chapters. |
| **Multiple Active Docs ($N \> 3$)** | ✅ Yes | ✅ Yes | Wide search space needs BM25 \+ Vectors, and Reranker reduces noise. |
| **Exact Term / Error Code Query** | ✅ Yes | ❌ Optional | Hybrid/BM25 captures exact tokens; skip rerank if candidate count is small. |

## Code

def execute\_rag\_pipeline(query: str, active\_doc\_ids: list\[str\], user\_latency\_pref: str \= "balanced"):  
     
    \# Rule 1: Full document pass-through (1 small document active)  
    if len(active\_doc\_ids) \== 1 and get\_doc\_tokens(active\_doc\_ids\[0\]) \<= 8000:  
        return get\_raw\_document\_text(active\_doc\_ids\[0\])

    \# Rule 2: Determine if query warrants Sparse/BM25 (Exact Match keywords)  
    has\_exact\_identifiers \= contains\_code\_or\_sku(query)  \# e.g., "ERR\_404", "Part \#123"  
     
    \# Step 1: Candidate Generation  
    if has\_exact\_identifiers or len(active\_doc\_ids) \> 3:  
        \# High-precision Hybrid Search (Dense Vector \+ Sparse BM25)  
        candidates \= vector\_db.hybrid\_search(query, doc\_ids\=active\_doc\_ids, top\_k\=50)  
    else:  
        \# Standard Dense Vector Search (faster execution)  
        candidates \= vector\_db.vector\_search(query, doc\_ids\=active\_doc\_ids, top\_k\=20)

    \# Rule 3: Dynamic Reranking Gate  
    if len(candidates) \<= 3 or user\_latency\_pref \== "ultra\_fast":  
        \# Too few candidates to rerank, or user demands \<100ms response  
        return candidates\[:3\]

    \# Step 2: High-Precision Reranking  
    final\_context \= reranker.rank(query\=query, documents\=candidates, top\_n\=5)  
     
    return final\_context

# Retrieve-Then-Rerank \[Good Practice\]

# Rerankers and cross-encoders

## Difference (cross-encoder, reranker)

**Cross-Encoder is the *Architecture* (How it works):** It’s a specific neural network design where two inputs (Query \+ Document) are fed into a Transformer model together so every token can interact via full self-attention.

**Reranker:** It’s a functional step in a search pipeline that takes an existing list of items and re-orders them by relevance score.

---

## Relationship

In modern search and RAG systems, **95% of the time, yes.** Models like *Cohere Rerank*, *bge-reranker-v2*, and *mxbai-rerank* are all Cross-Encoders under the hood.

However, technically you *can* build a reranker using other approaches:

* **LLM-as-a-Reranker:** You pass the query and candidates to a decoder-only LLM (like GPT-4o or Llama 3\) and ask it to rank or select the best chunks.  
* **Late-Interaction Models (like ColBERT):** These use multi-vector representations to perform lightweight token-level matching during a reranking phase (a middle ground between bi-encoders and cross-encoders).  
* **Rule-based/Heuristic Rerankers:** Using metadata filters, recency scores, or BM25 keyword matching to adjust initial vector search scores.

---

## Reranker

**Reranking** is simply a second-pass evaluation stage in a search or retrieval pipeline.

Instead of trusting the initial search engine (like vector search or keyword search) to get the exact order of documents right on the first try, a reranker takes a broad list of potential matches (say, the top 30–50 items) and **re-scores** and **re-orders** them using a more sophisticated model to find the absolute best matches (say, the top 3–5).

- **First Pass (Retrieval):** Fast, casts a wide net, brings back *candidates*.
- **Second Pass (Reranking):** Slower, precise, orders candidates by *true relevance*.

---

## Bi-Encoders vs Cross-Encoders

### Bi-Encoders

When you create embeddings for vector search, you pass the **Query** and the **Document** through an encoder model *separately*:

Query ⟶ [Encoder] ⟶ Vector A

Document ⟶ [Encoder] ⟶ Vector B

- **How it compares:** It calculates the distance (like Cosine Similarity) between Vector A and Vector B.
- **Why it's great:** You can convert millions of documents into vectors ahead of time and store them in a vector database. Searching takes just milliseconds.
- **The Catch:** Because the query and document never "see" each other during encoding, the model misses subtle relationships, complex logic, and precise token alignments between the query and the text.

### Cross-Encoder (Model)

A **Cross-Encoder** does not produce standalone vectors for database storage. Instead, it feeds the **Query and Document into the transformer model at the exact same time as a single pair**: 

[Query + Document] ⟶ [Cross-Encoder Transformer] ⟶ Relevance Score (e.g., 0.98)

**How it works:** Because the query and document pass through the self-attention layers *together*, every single word in the query can directly attend to every single word in the document.

**The Advantage:** It understands deep contextual nuances, subtle negations, exact keyword matches, and conditional relationships that vector distance calculations miss.

**The Catch:** It is computationally expensive. You cannot pre-compute this score—it must be calculated on the fly for every Query-Document pair.

| Feature | Bi-Encoder (Vector Search) | Cross-Encoder (Reranker) |
| :---- | :---- | :---- |
| **Input** | Query and Document encoded separately | Query and Document encoded together |
| **Output** | Dense Vectors (Embeddings) | Single Relevance Score (0 to 1) |
| **Pre-computation** | Yes (Embeddings stored in Vector DB) | No (Computed at query time) |
| **Speed** | Extremely Fast (millisecond lookups across millions) | Slower (requires full transformer pass per pair) |
| **Precision** | Medium / High | Very High |
| **Best Used For** | Searching millions of records down to ~30–50 | Scoring those top ~30–50 down to the top 3–5 |

---

## Example (Retrieval-Then-Rerank)

### **Step 1: Initial Dense Retrieval**

* **Input:** User query "What are the core side effects of medication X?" and a vector database containing 10,000 document chunks.  
* **Process:** The system generates a vector embedding for the query, calculates cosine similarity against all document embeddings using a bi-encoder architecture, and extracts the top 3 highest-scoring documents.  
* **Output:**  
  * Document A: "Medication X was approved in 2021 for treating severe hypertension." (Similarity score: 0.82)  
  * Document B: "Patients taking medication X frequently report nausea, dizziness, and headaches." (Similarity score: 0.79)  
  * Document C: "Medication X shows side effects similar to medication Y, which causes mild fatigue." (Similarity score: 0.78)  
    

### **Step 2: Cross-Encoder Joint Processing**

* **Input:** The query string and the 3 candidate document strings from Step 1\.  
* **Process:** The reranker concatenates the query string with each candidate document string using separator tokens (e.g., \[CLS\] Query \[SEP\] Document A \[SEP\]) and feeds each pair into a transformer model to calculate token-to-token cross-attention matrix scores across all layers.  
* **Output:** Unnormalized logit output scores representing joint contextual relevance for each query-document pair.

### **Step 3: Score Assignment and Re-ordering**

* **Input:** The transformer logit scores calculated in Step 2\.  
* **Process:** The system applies a softmax function to normalize the logits into probability scores between 0 and 1, then sorts the documents in descending order of these newly calculated scores.  
* **Output:**  
  * Document B: Relevance score \= 0.94 (Rank 1\)  
  * Document A: Relevance score \= 0.31 (Rank 2\)  
  * Document C: Relevance score \= 0.28 (Rank 3\)

### **Step 4: Top-N Context Selection for Generation**

* **Input:** Re-ordered document list from Step 3 and a predefined generation limit parameter N=1  
* **Process:** The system truncates the candidate list, selecting only the highest-ranked document to pass to the context window of the Large Language Model.  
* **Output:** Selected Context: "Patients taking medication X frequently report nausea, dizziness, and headaches."

| Term | What It Refers To | Analogy |
| :---- | :---- | :---- |
| **Retrieve-Then-Rerank** | The **complete 2-step architecture**: 1\. Fetch top \~30 (Retrieval) 2\. Re-order them down to top 3 (Reranking) | The **entire hiring pipeline** (HR resume scan \+ technical interviews). |
| **Reranking** | **Step 2 only**: Taking that candidate list of 30 text chunks and re-scoring them with a Cross-Encoder. | Just the **technical interview phase** where you evaluate the shortlisted applicants. |

# context retreival \+ hybrid search \+ rerank

context retrievel \+ hybrid search \+ reranking  
\- reranking (must be more accurate. while using more time)

\[ Raw Documents \]  
       │  
  1\. Contextual Encoding / Ingestion  
       │  (Inject chunk-level summary or global context before indexing)  
       ▼  
\[ Indexed Corpus \]  
       │  
  2\. Hybrid Search (Recall Phase)  
       ├──\> Dense Vector Search (Semantic meaning)  
       └──\> Sparse BM25 Search (Exact keywords, IDs, acronyms)  
       │  
       ▼  (Top \~50–100 merged candidate chunks via RRF / weighted score)  
  3\. Reranking (Precision Phase)  
       │  (Cross-Encoder computes deep Query \<-\> Document joint relevance)  
       ▼  
\[ Top 3–5 Pristine Chunks \] ──\> LLM Prompt

# Code2

from langchain\_community.document\_compressors import FlashrankRerank  
from langchain\_community.vectorstores import FAISS  
from langchain\_core.documents import Document  
from langchain\_core.vectorstores import InMemoryVectorStore  
from langchain\_huggingface import HuggingFaceEmbeddings  
from langchain\_classic.retrievers import ContextualCompressionRetriever

\# \==========================================  
\# 1\. Setup Sample Data & Embeddings  
\# \==========================================  
\# Sample corpus representing chunks in a database  
raw\_documents \= \[  
    Document(page\_content\="To resolve database deadlock errors, ensure transactions access tables in a consistent order."),  
    Document(page\_content\="Python FastAPI is a modern, fast web framework for building APIs with Python 3.8+."),  
    Document(page\_content\="Database locks happen when one process holds access to a resource, blocking others."),  
    Document(page\_content\="Vector databases store high-dimensional embeddings for fast similarity search."),  
    Document(page\_content\="When troubleshooting database timeouts, check your connection pool limits and slow queries."),  
    Document(page\_content\="LangChain provides abstractions for combining LLMs with retrievers and vector stores."),  
\]

\# Small lightweight embedding model for Stage 1  
embedding\_model \= HuggingFaceEmbeddings(model\_name\="all-MiniLM-L6-v2")

\# Populate vector store  
vector\_store \= InMemoryVectorStore.from\_documents(raw\_documents, embedding\_model)

\# \==========================================  
\# 2\. STEP 1: Fast Base Retrieval (Bi-Encoder)  
\# \==========================================  
\# Configure base retriever to fetch a broad candidate set (e.g., top 5\)  
base\_retriever \= vector\_store.as\_retriever(search\_kwargs\={"k": 5})

\# \==========================================  
\# 3\. STEP 2: Reranking (Cross-Encoder)  
\# \==========================================  
\# Flashrank uses a fast locally-hosted Cross-Encoder model (ms-marco-TinyBERT-L-6-v2)  
compressor \= FlashrankRerank(top\_n\=2)

\# Combine Base Retriever \+ Compressor into a Retrieve-Then-Rerank pipeline  
retrieve\_then\_rerank\_pipeline \= ContextualCompressionRetriever(  
    base\_compressor\=compressor,  
    base\_retriever\=base\_retriever  
)

\# \==========================================  
\# 4\. Execution & Comparison  
\# \==========================================  
query \= "How do I fix database deadlock issues?"

print(f"--- QUERY: '{query}' \---\\n")

\# \--- FIRST PASS ONLY (Stage 1\) \---  
print("=== Stage 1: Base Vector Retrieval (Top 5 Raw Candidates) \===")  
stage1\_results \= base\_retriever.invoke(query)  
for i, doc in enumerate(stage1\_results, 1):  
    print(f"\[{i}\] {doc.page\_content}")

print("\\n" \+ "="\*50 \+ "\\n")

\# \--- RETRIEVE-THEN-RERANK (Stage 1 \+ Stage 2\) \---  
print("=== Stage 2: After Cross-Encoder Reranking (Top 2 Refined Results) \===")  
final\_results \= retrieve\_then\_rerank\_pipeline.invoke(query)  
for i, doc in enumerate(final\_results, 1):  
    \# Flashrank adds the cross-encoder relevance score into metadata  
    score \= doc.metadata.get("relevance\_score", "N/A")  
    print(f"\[{i}\] (Score: {score:.4f}) {doc.page\_content}")

# adaptive splitter \[Good Practice\]

## Problems (One splitter can’t do it)

The standard tool, `RecursiveCharacterTextSplitter`, tries separators in order: paragraph → line → space → character. It quietly encodes English assumptions. Watch what happens elsewhere:

* **Chinese** has no spaces between words. 我今天去北京大学图书馆 — the space separator never fires, so the splitter falls through to raw character cutting and slices through the middle of 北京大学. Sentence boundaries are 。not `.`, so an English sentence rule finds nothing. And character count badly under-estimates tokens for CJK, so your "1000-character" chunk may silently be 2000 tokens.  
* **Markdown** carries meaning in its structure. Cut by character count and you separate a heading from its section — now you have a chunk saying "the parameters are X, Y, Z" with no record of what it's describing. You've also probably cut a code fence in half.  
* **Python** has its unit of meaning at the function, not the paragraph. Split a function down the middle and the body loses its signature. Someone searching "how do I authenticate" can't match it, because the word `authenticate` lives in the other chunk.

---

## Solution

an adaptive splitter is essentially a **router**: inspect the content, pick the strategy that respects that content's actual boundaries. 

![][image100]

| Recursive The routing is also recursive, which is the part people miss. A Markdown file with Chinese prose and Python code blocks doesn't get one label — the Markdown strategy splits it structurally first, then each leaf section is re-detected and handed to the Chinese or Python strategy. Format wins at the document level, language wins at the segment level.  |
| :---- |

---

## Keys Takeaway

1\. **Diminishing returns.**   
Retrieving 30 mediocre chunks and reranking them often performs comparably to retrieving 5 perfectly-cut ones, at far less engineering cost. Clever chunking helps most when your retrieval budget is tight or your documents are genuinely hostile to naive splitting — which Chinese and code both are, so your case is a reasonable one. 

\- \- \- \- \- \- \- \- \-  
**2\. Semantic chunking is oversold.**   
Using embeddings to detect topic shifts sounds smarter than structural splitting, but published comparisons have generally found the gains modest relative to the cost. That's why the spec treats it as an optional layer *on top of* structural splitting rather than a replacement. Build the syntactic strategies first, measure, then decide whether semantic mode earns its keep.   
\- \- \- \- \- \- \- \- \-  
**3\. When Comparing with chatgpt**

Partly, but the comparison sits at the wrong layer.

When you paste text into ChatGPT or Claude, nothing is being chunked — it goes straight into the context window. Chunking only appears when a product does *retrieval*: you upload files, they get indexed into a vector store, and pieces get pulled back per query.

At that layer, yes, ChatGPT's file search chunks documents. But it does so generically — roughly fixed token windows with a fixed overlap, one strategy for everything. That's a deliberate choice, not laziness. A general-purpose product receives resumes, legal PDFs, CSVs, novels, and code from millions of users with no idea which is which. It optimizes for *never catastrophically bad*, not *optimal for you*.

Adaptivity is what you build when you know your corpus. If you're indexing Chinese regulatory filings, or a monorepo, or technical documentation, you have information the generic product doesn't and can spend it on precision. This isn't exotic — code-focused tools like Cursor and Copilot use AST-aware chunking precisely because they know their inputs are always code. You're doing the same thing across more content types.

# \[CJK\] Basic Concept

## CJK

- **CJK** (Chinese, Japanese, and Korean)   
- **Text processing**: computer system, text splitters and language detection

---

## Encoding & Unicode

### Encoding Format

- ASCII: English  
- UTF-8: English, CJK

**Encoding (like UTF-8)** is the ruleset that **translates that ID into actual bytes** (`10110000...`) so a computer can write it to memory, save it to a disk, or send it over a network. 

---

## Relationship, Comparison 

**Unicode: The Universal Map**

* **Concept:** A massive, international directory.  
* **Function:** Assigns a unique, permanent identification number (called a **Code Point**) to every character in existence.  
* **Example:** The English letter A is always ID U+0041. The Kanji 水 (water) is always ID U+6C34.  
* **Limitation:** It is just a list. It does not tell a computer how many 1s and 0s to use to store those IDs. 

**UTF-8: The Translation System**

* **Concept:** An encoding format designed to transmit and store Unicode numbers.  
* **Function:** Translates Unicode IDs into binary bytes based on a variable-length formula.  
* **Efficiency:** It uses 1 byte for English, 2 bytes for Arabic/Hebrew/European languages, and 3 to 4 bytes for CJK characters and emojis.

| Layer | Standard | Role | Analogy | Example ('A') | Example ('中') |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **Old Standard** | **ASCII** | 128-entry table | Local dictionary | Byte 0x41 | *Not supported* |
| **Catalog** | **Unicode** | Universal numbering system | Infinite phone book | Code Point U+0041 | Code Point U+4E00 |
| **Encoding** | **UTF-8** | Byte implementation of Unicode | Shipping box | 0x41 (1 byte) | 0xE4 0xB8 0x80 (3 bytes) |

---

## Structure between English and CJK

| Feature | English / Western Languages | CJK Languages |
| :---- | :---- | :---- |
| **Word Boundaries** | Explicitly separated by spaces (`"The quick brown fox"`). | No spaces between words (`"我喜欢学习人工智能"`). |
| **Sentence Endings** | Half-width punctuation (`.`, `!`, `?`). | Full-width punctuation (`。`, `！`, `？`). |
| **Token Density** | Low semantic density per character (letters form words). | High semantic density per character (1–2 characters often equal a full word). |
| **Character Sets** | ~26 letters (plus accents/digits). | 10,000+ active logographic characters. |

---

## Language & Script Detection

Detecting CJK isn't just about language; it's about detecting specific scripts:

**These are Unicode IDs**

* **Chinese:** Primarily uses CJK Unified Ideographs (`U+4E00`–`U+9FFF`).  
* **Japanese:** Mixes CJK ideographs (Kanji) with unique phonetic syllabaries: **Hiragana** (`U+3040`–`U+309F`) and **Katakana** (`U+30A0`–`U+30FF`).  
* **Korean:** Uses CJK ideographs (Hanja) occasionally, but primarily relies on the **Hangul** alphabet (`U+AC00`–`U+D7A3`).

---

# Asynchronous Verification Updates

## Asynchronous Verification Updates 

- is a user-interface (UI) design strategy used in RAG systems to eliminate user wait time while ensuring factual accuracy.  
- Instead of making the user wait for the *entire* pipeline (Search \-\> Rerank \-\>  Generate \-\> Fact-Check) before showing anything, the system splits the process into two phases: Fast Stream and Background Check.

```
[ User Request ]
      |
      v
[ Pipeline Processing ] ──(SSE / WebSocket)──> UI shows intermediate status messages
      |
      v
[ Fast Stream Phase ] ────> Streams LLM response & citations immediately to user
      |
      ├──────────────────────────────┐
      v                              v
[ Display Unverified Content ]  [ Background Task ]
(User reads generated answer)   (Fact-check Engine runs in parallel)
      ^                              |
      |                              v
[ Visual Updates ] <──────────────[ Real-Time Badging ]
(Citations update to Checked/Verified)
```

1. **Immediate Delivery (Fast Stream):** The LLM generates text and streams it straight to the screen. Inline citations appear immediately, but in an "unverified" or neutral state (e.g., standard text or grey icons).  
     
2. **Parallel Check (Background Task):** As soon as the generation completes (or per-sentence), a secondary background worker evaluates the generated claims against source documents.  
     
3. **Live UI Patching:** As the background task finishes verifying each citation, it fires a lightweight event via your stream (SSE/WebSockets). The UI updates dynamically without refreshing—adding a visual indicator (e.g., green checkmark icon, highlighted badge, or confidence score).

---

## Pros

- **Reduces Perceived Latency:** Fact-verification checks (e.g., using small NLI models or second LLM passes) can add 1–3+ seconds. Streaming text immediately makes the system feel instant.

- **Maintains High UI Responsiveness:** The UI remains interactive and readable while heavy background validation logic processes in the backend.

- **Builds Trust via Transparency:** Users see *how* and *when* claims are validated, rather than staring at a generic loading spinner.

# Handle exceed of context window

Upstream: 產業的最前端   
midstream 連接上游與下游的橋樑   
downstream: 產業的最末端 

## Upstream Strategy: Chunking & Retrieval

## **1\. Upstream Strategy: Chunking & Retrieval**

The easiest way to control context window size is to control how much retrieved data enters the prompt.

* **Fixed Token Budgets for Retrieval:** Instead of fetching a fixed number of documents ($k=10$), retrieve based on a **strict token budget** (e.g., allow a maximum of 3,000 tokens for context). Keep pulling relevant chunks until the budget is filled.  
* **Optimal Chunk Sizes:** Avoid overly large chunk sizes. Chunks sized between 250–500 tokens generally offer a sweet spot between retaining semantic context and preserving prompt space.  
* **Semantic Compression / Summarization:**  
  * **Contextual Compression:** Use a smaller, faster model (or utility like LLMLingua) to remove redundant words and irrelevant sentences from retrieved chunks before appending them to the prompt.  
  * **Map-Reduce / Refine Patterns:** If you must summarize long documents, aggregate them iteratively or in parallel batches rather than dumping raw content into a single prompt.

## **2\. Midstream Strategy: Dynamic Prompt Assembly**

Calculate and manage prompt tokens **dynamically** at runtime.

### **Token Allocation Budget**

Divide your total maximum context window into distinct budgets:

| Component | Example Allocation (e.g., 8k window) | Notes |
| :---- | :---- | :---- |
| **System Instruction** | \~500 tokens | Fixed baseline rules |
| **Chat History** | \~1,500 tokens | Variable; needs rolling window truncation |
| **Retrieved Context (RAG)** | \~4,000 tokens | Dynamic ceiling based on history/input |
| **User Query** | \~500 tokens | Input prompt |
| **Output Buffer (Max Tokens)** | \~1,500 tokens | *Crucial*: Reserved space for model generation |

> ⚠️ **Key Rule:** Always reserve enough room for max\_tokens (the output generation length). If Input Tokens \+ Output Tokens \> Context Limit, the model request will fail or truncate abruptly.

### **Truncation & History Management**

* **Sliding Window Chat History:** Prune older turns in the conversation history, retaining only the most recent $N$ turns or fitting history dynamically into its designated token budget.  
* **System Message \+ Recency Bias:** Retain the original system prompt and the latest user query, compressing or dropping middle conversation turns when context fills up.

## **3\. Downstream Strategy: System Architecture**

* **Reranking (Cross-Encoders):** Initial vector searches can return low-relevance chunks that waste token space. Pass the top $K$ results (e.g., $k=20$) through a reranker (like Cohere Rerank or BGE-Rerank) and select only the top 3–5 highest-scoring chunks.  
* **Parent-Child / Hierarchical Retrieval:** Index small chunks (e.g., 100–200 tokens) for fine-grained vector searching, but store references to parent chunks (or summaries) to feed into the prompt only when high semantic relevance is triggered.  
* **Guardrail Token Counting:** Use model-specific tokenizers (e.g., tiktoken for OpenAI, transformers for HuggingFace/Llama) to programmatically check prompt lengths right before API dispatch.

## Code: Token\_Counter (budget)import tiktoken

## 

## def build\_rag\_prompt(system\_prompt, query, chat\_history, chunks, max\_context\=8192, max\_output\=1000):

##     encoder \= tiktoken.get\_encoding("cl100k\_base")

##    

##     \# Calculate available budget for context \+ history

##     sys\_tokens \= len(encoder.encode(system\_prompt))

##     query\_tokens \= len(encoder.encode(query))

##     available\_budget \= max\_context \- max\_output \- sys\_tokens \- query\_tokens \- 100 \# 100 token safety buffer

##    

##     selected\_chunks \= \[\]

##     current\_tokens \= 0

##    

##     \# Pack chunks until budget is reached

##     for chunk in chunks:

##         chunk\_tokens \= len(encoder.encode(chunk))

##         if current\_tokens \+ chunk\_tokens \<= available\_budget:

##             selected\_chunks.append(chunk)

##             current\_tokens \+= chunk\_tokens

##         else:

##             break  \# Stop adding context

##            

##     context\_str \= "\\n\\n".join(selected\_chunks)

##     return f"{system\_prompt}\\n\\nContext:\\n{context\_str}\\n\\nQuery: {query}"

## 

# callback & try-catch

# HyDE (Hypothetical Document Embeddings)

**HyDE (Hypothetical Document Embeddings)** shifts the problem from **Question-to-Answer matching** to **Answer-to-Answer matching**.

Instead of embedding the user's raw question, it runs the query through an LLM first to **hallucinate/generate a hypothetical ideal answer chunk**, embeds that generated text, and then uses *that vector* to query the database.

- used to find chunks (retrievel)

## ---

## Flow

1. **Query Generation Prompt:** The user inputs a query (e.g., *"Why does PostgreSQL throw duplicate key errors on insert?"*).
2. **LLM Drafts a "Fake" Chunk:** An LLM (like GPT-4o-mini or Claude 3.5 Haiku) is prompted to write a hypothetical response:

   *"PostgreSQL raises a duplicate key value violates unique constraint error when an INSERT statement attempts to insert a record into a column with a UNIQUE constraint or PRIMARY KEY that already holds that value..."*

3. **Embed the Fake Chunk:** The vector embedding model generates an embedding for this **generated text block**, rather than the raw original question.
4. **Vector Database Retrieval:** The vector DB performs a cosine similarity search. Since the hypothetical document looks, sounds, and reads like actual technical documentation, its embedding sits much closer to real database chunks than a short query ever could.

---

## Code

from langchain\_core.prompts import PromptTemplate  
from langchain\_openai import ChatOpenAI, OpenAIEmbeddings

\# 1\. Define prompt to generate hypothetical document  
hyde\_prompt \= PromptTemplate.from\_template(  
    "Write a detailed passage or documentation page that answers this question:\\nQuestion: {query}"  
)

llm \= ChatOpenAI(model\="gpt-4o-mini")  
embeddings \= OpenAIEmbeddings()

def execute\_hyde\_retrieval(user\_query: str, vector\_store):  
    \# Step A: Generate hypothetical answer  
    hypothetical\_doc \= (hyde\_prompt | llm).invoke({"query": user\_query}).content  
     
    \# Step B: Embed the hypothetical answer and search vector DB  
    matching\_chunks \= vector\_store.similarity\_search(  
        query\=hypothetical\_doc,  \# Search using the hallucinated answer text  
        k\=5  
    )  
    return matching\_chunks

## ---

## When to use

| Criteria | Use HyDE | Skip HyDE |
| :---- | :---- | :---- |
| **Query Type** | Short, vague, or multi-step questions where user intent is missing context. | Exact keyword searches, product SKUs, or error codes (e.g., ERR\_404\_AUTH). |
| **Domain** | Complex domain context (legal, financial, deep engineering). | Simple FAQ lookups or exact matches. |
| **Latency Budget** | Async or batch operations where an extra 300–800ms LLM call is fine. | Real-time auto-complete or sub-second search requirements. |
| **Risk** | LLM hallucinating *related concepts* is helpful to expand terms. | LLM hallucinating incorrect facts causes the vector search to drift completely off-topic. |

## Limitation

If a query requires hyper-specific private domain knowledge (like an internal corporate API schema, a proprietary financial model, or confidential notes) that the base LLM was never trained on, asking the model to write a "hypothetical answer" forces a **blind hallucination**. The LLM invents fake details, and embedding those fake details can steer your vector search completely off-course. 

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

# Agentic routing

Using an LLM at runtime to decide which RAG strategy to use is a popular pattern called **Agentic Routing** (or Semantic Router / Intent Classification).

It works well for complex systems, but offloading this decision to an LLM introduces specific tradeoffs that you need to design around.

| Advantage | Disadvantage |
| :---- | :---- |
| **High Flexibility:** Handles ambiguous, natural-language queries that rigid regex/rules miss. | **Added Latency:** Adds an extra LLM call (100ms–500ms+) *before* retrieval even starts. |
| **Context Awareness:** Can consider chat history to judge if retrieval is actually needed. | **Cost & Overhead:** Consumes tokens for every single request, even simple ones. |
| **Adaptability:** Easy to add new routing rules via prompt updates without writing new code. | **Nondeterminism:** Small risk of the model picking the wrong path or returning invalid output formats. |

### **Best Practices to Make It Work**

If you choose this route, follow these design patterns to minimize latency and keep execution reliable:

#### **1\. Use Lightweight, Fast Models**

Do **not** use your primary high-capability model (e.g., GPT-4o, Claude Sonnet) just for routing. Use a smaller, ultra-fast model (e.g., GPT-4o-mini, Claude Haiku, or a small local model like Llama-3-8B / Qwen-2.5-7B) dedicated solely to classification.

#### **2\. Enforce Structured Outputs**

Force the routing LLM to return strict JSON or structured schema (e.g., via Pydantic or Function/Tool Calling). This prevents parsing errors in your code.

```python
from pydantic import BaseModel
from typing import Literal

class RAGStrategyDecision(BaseModel):
    strategy: Literal["DIRECT_LLM", "SPARSE_ONLY", "HYBRID_SEARCH", "FULL_PIPELINE"]
    reasoning: str
```

#### **3\. Keep the Prompt Specialized**

Keep the system prompt tightly focused on classification rules:

> **System Prompt Example:**

> You are a query router. Categorize the user's input into one of these strategies:

> * `DIRECT_LLM`: Greetings, meta-questions, or general knowledge requiring no internal docs.  
> * `SPARSE_ONLY`: Exact IDs, error codes, specific source file names, or precise key-value lookups.  
> * `HYBRID_SEARCH`: General semantic queries asking for explanations or concept searches.  
> * `FULL_PIPELINE`: Complex, multi-part analytical queries where top-tier precision is required.

#### **4\. Hybrid Approach: Guardrail Rules FIRST, LLM Second**

Don't send *every* query to the routing LLM. Put deterministic, zero-latency code checks first:

```
[ User Query ]
      |
  1. Regex / Rule Check (0ms)
      ├── Matches exact ID pattern? ──> [ Sparse Search ]
      └── Empty / < 2 words? ────────────> [ Direct LLM ]
      |
  2. No rule matched?
      ▼
  3. LLM Router Node (~100ms) ────────> [ Evaluates strategy & dispatches ]
```























































[image100]: <data:image/png;base64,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>











