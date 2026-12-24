---
title: langchain-chroma 總覽
aliases: [langchain-chroma]
tags: [vector-store, chroma, langchain]
created: 2026-08-17
related: ["[[02-basic-operations]]"]
---

# langchain-chroma

## 和 chromadb 一起使用

在正式的專案裡很常見，本質上就是 **Separation of Concerns** pattern。

在 production 的 **FastAPI** 應用裡，通常不會讓 LangChain 負責真正的 database 連線。做法是自己管理原生的 Chroma client，等 LangChain 要做 AI 相關工作時，再把 client 傳給它。

| 工作 | 誰負責 | 為什麼 |
| :--- | :--- | :--- |
| **連線管理（connection pooling）** | 原生 client | 只要一個連線，和 server 的生命週期一樣長 |
| **Health check** | 原生 client | 使用者登入之前，先檢查 DB 是不是正常 |
| **複雜搜尋 / RAG** | LangChain | 自動處理 embedding、chunking 和相似度計算 |
| **管理 / 清理** | 原生 client | 刪除 collection，或計算整個系統的 vector 總數 |

---
## 基本的 code pattern（學流程用）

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
## 兩者的關係：vector DB vs vector store

- **Vector database**：整套軟體系統（例如 ChromaDB、Pinecone、Weaviate）。負責硬碟儲存、HNSW index 的計算和安全。
- **Vector store**：LangChain 的抽象，讓 LangChain 能和 database 溝通。寫 `vector_store = Chroma(...)` 時，建立的是一個 **vector store object，指向 vector database 裡的某個 collection**。

---
## 只用一個連線來源

這樣做最大的原因：**ChromaDB 是以檔案為基礎的 database**。

- 一個 script 用原生 client 開啟，另一個 script 另外用 LangChain 開啟，就可能出現 **"Database is Locked"** 錯誤。
- 把 `native_client` 直接傳給 LangChain，就能確保同一時間只開**一個連線**，多個使用者同時存取 knowledge base 時，FastAPI 也不會 crash。

---
### Code（單一來源）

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
