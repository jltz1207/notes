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
