# Code

```python
import os
from langchain.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

# 1. Prepare sample data
documents = [
    Document(page_content="The Python programming language is great for data science and AI."),
    Document(page_content="Java is an object-oriented programming language popular in enterprise environments."),
    Document(page_content="The HTTP 500 status code means Internal Server Error."),
    Document(page_content="Snakes are limbless, elongated reptiles of the suborder Serpentes."),
]

# 2. Setup Sparse Retriever (BM25 for keyword search)
bm25_retriever = BM25Retriever.from_documents(documents)
bm25_retriever.k = 2  # Top K results from keyword search

# 3. Setup Dense Retriever (FAISS + OpenAI for semantic search)
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = FAISS.from_documents(documents, embeddings)
dense_retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

# 4. Create Hybrid Search via EnsembleRetriever
# weights control the emphasis [Sparse (Keyword), Dense (Semantic)]
ensemble_retriever = EnsembleRetriever(
    retrievers=[bm25_retriever, dense_retriever],
    weights=[0.5, 0.5]
)

# 5. Perform Queries
print("--- Keyword Query Test ---")
query_1 = "HTTP 500 status code"
results_1 = ensemble_retriever.invoke(query_1)
for doc in results_1:
    print(f"- {doc.page_content}")

print("\n--- Semantic Query Test ---")
query_2 = "Tell me about slithering reptiles"
results_2 = ensemble_retriever.invoke(query_2)
for doc in results_2:
    print(f"- {doc.page_content}")
```
