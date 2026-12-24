---
title: chromadb 與 langchain-chroma 的分別
aliases: [chromadb vs langchain-chroma]
tags: [vector-store, chroma, langchain]
created: 2026-08-17
related: ["[[ai/vector-store/chroma/langchain-chroma/01-overview]]", "[[ai/vector-store/chroma/concept/00-overview]]"]
---

# chromadb vs. langchain-chroma

## 該用哪一個？

- 專案以 LangChain 生態系為主 → 用 `langchain_chroma`。
- 自己寫 LLM orchestration 邏輯，或想完全控制 database → 用原生的 `chromadb`。

---
## 要不要兩個一起用？

90% 的情況（尤其是本機開發）不需要：把 database 設定直接傳給 LangChain，它就能管理好連線。

```python
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

vector_store = Chroma(
    collection_name="my_collection",
    embedding_function=OpenAIEmbeddings(),
    persist_directory="./chroma_db_folder"  # LangChain handles the connection to this file
)
```

---
### 不到 10% 的情況（另外用 chromadb 建立連線）

- 先用原生 `chromadb` 建立 client。
- 再把這個 client 傳給 LangChain。
- 好處：可以用 LangChain wrapper 沒有開放的進階連線管理。

---
## 差別

- ChromaDB 是真正的 database；`langchain.chroma`（現在正式名稱是 `langchain_chroma`）只是讓 LangChain 和 database 溝通的 wrapper。

| 項目 | 原生 ChromaDB | LangChain Chroma wrapper |
| :--- | :--- | :--- |
| **定位** | 「我是 database。」 | 「我是 AI pipeline 裡的一個元件。」 |
| **易用程度** | 較低（要自己管理 ID / embedding） | 較高（和 loader 直接整合） |
| **效能** | 設定可以完全控制 | 多了抽象層，有少許 overhead |
| **彈性** | 只有 Chroma 自己的功能 | 高（可用所有 LangChain retriever） |
| **Level 3 相容性** | 要自己寫 parent / child 邏輯 | 直接支援 `ParentDocumentRetriever` |

---
### chromadb

- Database 結構：**Tenant → Database → Collection**。

單獨講「ChromaDB」時，指的是 **vector database 軟體本身**。

- **角色**：資料真正存放的地方。它管理硬碟上的 vector、HNSW index（讓搜尋變快的演算法）和 metadata。
- **API**：有自己的 Python client（`import chromadb`）。用這個就要自己處理 ID、embedding、query。
- **控制**：可以直接管理 collection 和系統設定。

---
### langchain-chroma（LangChain 的 wrapper）

```python
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

vector_store = Chroma(
    collection_name="my_isolated_collection",
    embedding_function=OpenAIEmbeddings(),
    persist_directory="./my_local_vector_db",
    tenant="acme_corp_tenant",       # <-- Explicit Tenant
    database="production_database"   # <-- Explicit Database
)
```

在 LangChain 裡用 Chroma，用的是**高階的 wrapper**（抽象層）。

- **角色**：讓 Chroma 能和 LangChain 生態系的其他部分一起運作。
- **方便**：自動處理繁瑣的工作。例如給它一個 list 的 PDF 頁面，它會自動產生 ID、呼叫 embedding。
- **互通**：因為用 LangChain 的標準 interface，要把 Chroma 換成別的 database（例如 Pinecone 或 FAISS），只要改一行 code。

---
## 什麼時候用哪一個

### 用 chromadb

- **沒有用 LangChain**：直接呼叫 OpenAI / Anthropic API，或用 LlamaIndex、DSPy，就不需要 LangChain 的 wrapper。
- **進階的 database 管理**：要管理 database 本身，例如檢查 cluster heartbeat、重設 database、管理 tenant / database namespace。
- **細部的效能控制**：想完全控制 embedding function、distance metric 和 metadata filter，不讓 LangChain 改動 schema。
- **輕量應用**：想讓 dependency 最少。安裝 LangChain 會帶進大量套件，`chromadb` 輕很多。

---
### 用 langchain_chroma

- **用 LangChain 建 RAG pipeline**：已經用了 LangChain 的 `Document` loader、text splitter 和 chain，就直接用它的 Chroma wrapper，可以直接接收 LangChain `Document` object。
- **可以更換 vector database**：LangChain 用標準的 `VectorStore` interface。今天用 `langchain_chroma`，以後要換成 Pinecone、Weaviate 或 FAISS，只要改*一行 code*。
- **用 LangChain retriever**：想直接用進階檢索技巧（例如 Self-Querying、Multi-Query Retriever、Contextual Compression），LangChain 要的是 LangChain `VectorStore` object。
