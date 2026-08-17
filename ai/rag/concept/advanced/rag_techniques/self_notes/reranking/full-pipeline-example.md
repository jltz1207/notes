# Context Retrieval + Hybrid Search + Rerank

Context retrieval + hybrid search + reranking.
Reranking must be more accurate, at the cost of more time.

```text
[ Raw Documents ]
       │
  1. Contextual Encoding / Ingestion
       │  (Inject chunk-level summary or global context before indexing)
       ▼
[ Indexed Corpus ]
       │
  2. Hybrid Search (Recall Phase)
       ├──> Dense Vector Search (Semantic meaning)
       └──> Sparse BM25 Search (Exact keywords, IDs, acronyms)
       │
       ▼  (Top ~50–100 merged candidate chunks via RRF / weighted score)
  3. Reranking (Precision Phase)
       │  (Cross-Encoder computes deep Query <-> Document joint relevance)
       ▼
[ Top 3–5 Pristine Chunks ] ──> LLM Prompt
```

## Code

```python
from langchain_community.document_compressors import FlashrankRerank
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_classic.retrievers import ContextualCompressionRetriever

# ==========================================
# 1. Setup Sample Data & Embeddings
# ==========================================
# Sample corpus representing chunks in a database
raw_documents = [
    Document(page_content="To resolve database deadlock errors, ensure transactions access tables in a consistent order."),
    Document(page_content="Python FastAPI is a modern, fast web framework for building APIs with Python 3.8+."),
    Document(page_content="Database locks happen when one process holds access to a resource, blocking others."),
    Document(page_content="Vector databases store high-dimensional embeddings for fast similarity search."),
    Document(page_content="When troubleshooting database timeouts, check your connection pool limits and slow queries."),
    Document(page_content="LangChain provides abstractions for combining LLMs with retrievers and vector stores."),
]

# Small lightweight embedding model for Stage 1
embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Populate vector store
vector_store = InMemoryVectorStore.from_documents(raw_documents, embedding_model)

# ==========================================
# 2. STEP 1: Fast Base Retrieval (Bi-Encoder)
# ==========================================
# Configure base retriever to fetch a broad candidate set (e.g., top 5)
base_retriever = vector_store.as_retriever(search_kwargs={"k": 5})

# ==========================================
# 3. STEP 2: Reranking (Cross-Encoder)
# ==========================================
# Flashrank uses a fast locally-hosted Cross-Encoder model (ms-marco-TinyBERT-L-6-v2)
compressor = FlashrankRerank(top_n=2)

# Combine Base Retriever + Compressor into a Retrieve-Then-Rerank pipeline
retrieve_then_rerank_pipeline = ContextualCompressionRetriever(
    base_compressor=compressor,
    base_retriever=base_retriever
)

# ==========================================
# 4. Execution & Comparison
# ==========================================
query = "How do I fix database deadlock issues?"

print(f"--- QUERY: '{query}' ---\n")

# --- FIRST PASS ONLY (Stage 1) ---
print("=== Stage 1: Base Vector Retrieval (Top 5 Raw Candidates) ===")
stage1_results = base_retriever.invoke(query)
for i, doc in enumerate(stage1_results, 1):
    print(f"[{i}] {doc.page_content}")

print("\n" + "="*50 + "\n")

# --- RETRIEVE-THEN-RERANK (Stage 1 + Stage 2) ---
print("=== Stage 2: After Cross-Encoder Reranking (Top 2 Refined Results) ===")
final_results = retrieve_then_rerank_pipeline.invoke(query)
for i, doc in enumerate(final_results, 1):
    # Flashrank adds the cross-encoder relevance score into metadata
    score = doc.metadata.get("relevance_score", "N/A")
    print(f"[{i}] (Score: {score:.4f}) {doc.page_content}")
```
