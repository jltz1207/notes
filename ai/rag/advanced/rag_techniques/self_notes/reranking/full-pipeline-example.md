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
