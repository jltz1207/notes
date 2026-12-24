# langchain-chroma

## Working with chromadb

It is very common in professional environments. Using them together is essentially the **"Separation of Concerns"** pattern.

In a production-ready **FastAPI** application, you rarely want LangChain to be in charge of the actual database connection. Instead, you want to manage the **Engine** (native Chroma) yourself and just hand the **Keys** (the client) to LangChain when it needs to do some AI work.

| Task | Who handles it? | Why? |
| :--- | :--- | :--- |
| **Connection Pooling** | Native Client | You want one single connection that lasts as long as your server is running. |
| **Health Checks** | Native Client | To check if the DB is "alive" before a user tries to log in. |
| **Complex Search/RAG** | LangChain | It handles the embedding, chunking, and similarity math automatically. |
| **Admin/Cleanup** | Native Client | For deleting collections or counting total vectors across the whole system. |

---
## Basic Code Pattern (to learn the flow)

```python
import chromadb
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# 1. THE NATIVE PART (The Engine)
# We create a persistent client that stays open
native_client = chromadb.PersistentClient(path="./my_local_vault")

# 2. THE LANGCHAIN PART (The Driver)
# We "inject" the native client into the LangChain wrapper
embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

vector_db = Chroma(
    client=native_client,
    collection_name="salary_data",
    embedding_function=embeddings
)

# Now they work together
# Native can check the count:
print(f"Total Vectors: {native_client.get_collection('salary_data').count()}")

# LangChain can do the search:
results = vector_db.similarity_search("How much does a senior dev make?")
```

---
## The Relationship: Vector DB vs. Vector Store

**Vector Database (The Engine):** This is the entire software system (like ChromaDB, Pinecone, or Weaviate). It handles the hard drive storage, the HNSW indexing math, and the security.

**Vector Store (The Component):** This is the LangChain-specific abstraction. It is the "plug-in" that allows LangChain to talk to the database. When you code `vector_store = Chroma(...)`, you are creating a **Vector Store object that points to a specific collection inside the Vector Database**.

---
## Single Source

The biggest reason to work this way is that **ChromaDB is a file-based database**.
If you have one script trying to open the database using the Native Client and another script trying to open it via LangChain separately, you might get a **"Database is Locked"** error.

By passing the `native_client` directly into LangChain, you ensure that only **one connection** is open at a time. This prevents your FastAPI app from crashing when multiple users try to access the knowledge base at once.

---
### Code (Single Source)

```python
import chromadb
from fastapi import FastAPI, Depends
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

class VectorDBManager:
    _instance = None

    def __get_connection(self):
        if self._instance is None:
            # ONE native connection for the whole server
            native_client = chromadb.PersistentClient(path="./my_vault")
            embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

            # The LangChain wrapper uses that one connection
            self._instance = Chroma(client=native_client, embedding_function=embeddings)
        return self._instance

db_manager = VectorDBManager()

# This is our "Dependency" function
def get_db():
    return db_manager._VectorDBManager__get_connection()

app = FastAPI()

@app.get("/query")
async def search(user_query: str, db: Chroma = Depends(get_db)):
    # Many users can call this at once. They all share the same 'db' instance.
    results = db.similarity_search(user_query, k=2)
    return {"data": [d.page_content for d in results]}
```
