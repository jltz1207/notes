# Hybrid Search [Good Practice]

**Hybrid Search**

- A technique that combines two distinct paradigms of information retrieval:
  1. **Dense Vector Search (Semantic)**
  2. **Sparse Search (Keyword/Lexical)**

- While standard vector search is great at understanding conceptual meaning, it frequently fails at exact token matching, proper nouns, and alphanumerics (like serial numbers or API endpoint names). Hybrid search bridges this gap to ensure both contextual depth and exact precision.

---

### **A. Dense Retrieval (Semantic Search)**

* **How it works:** Passages and queries are converted into high-dimensional vector embeddings using a pre-trained embedding model (e.g., OpenAI text-embedding-3, BGE, Cohere v3). Retrieval is calculated using distance metrics such as Cosine Similarity, Dot Product, or Euclidean Distance (L2).  
* **Strengths:** Captures synonyms, implicit intent, domain context, and multilingual concepts.  
* **Weaknesses:** Struggles with rare terms, out-of-vocabulary acronyms, part numbers, exact code snippets, and fine-grained metadata filtering.

---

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
## Demo
```
query
  ├─→ BM25Retriever    → 5 docs (依 keyword 相關度排序)
  └─→ dense_retriever  → 5 docs (依 cosine similarity 排序)
              ↓
      RRF 融合 + 去重
              ↓
      5 ~ 10 docs (視兩邊重疊程度)
```