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
