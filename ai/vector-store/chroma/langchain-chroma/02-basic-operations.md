---
title: langchain-chroma 基本操作
aliases: [add_documents, similarity_search]
tags: [vector-store, chroma, langchain]
created: 2026-08-17
related: ["[[ai/vector-store/chroma/langchain-chroma/01-overview]]", "[[03-get-documents]]"]
---

# 基本操作的 code

## 初始化與載入

### (A) 只用 langchain_chroma

```python
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# Initialize the embedding model
embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

# Load (or create) the persistent database
vector_store = Chroma(
    collection_name="salary_knowledge_base",
    embedding_function=embeddings,
    persist_directory="./chroma_db"  # Files are saved here
)
```

---
### (B) 和 chromadb 共用同一個 client

- chromadb 當作主要的 vector database。
- 確保應用程式只有一個連線接到 database 檔案，避免前面提過的 "Database is Locked" 錯誤。

```python
import chromadb
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

# 1. Initialize the Native Engine (The "Heart" of the DB)
# This opens the connection to the files on your disk.
native_client = chromadb.PersistentClient(path="./chroma_db")

# 2. Initialize the Embedding Model
embeddings = GoogleGenerativeAIEmbeddings(model="models/text-embedding-004")

# 3. Connect LangChain to the EXISTING Client
# Notice we pass 'client' instead of 'persist_directory'
vector_store = Chroma(
    client=native_client,
    collection_name="salary_knowledge_base",
    embedding_function=embeddings
)

# --- Why this is better ---
# You can now use the native client for admin tasks:
print(f"Items in collection: {native_client.get_collection('salary_knowledge_base').count()}")

# And use LangChain for the AI logic:
results = vector_store.similarity_search("How are bonuses calculated?")
```

---
## 新增 document

- 有兩種方式：純文字，或正式的 **Document** object（包含 metadata）。

```python
from langchain_core.documents import Document

# Method A: Adding formal Document objects (Recommended for RAG)
new_docs = [
    Document(
        page_content="Senior DevOps bonus is 15% for 2026.",
        metadata={"source": "hr_update_v2.pdf", "section": "bonuses"}
    )
]
vector_store.add_documents(documents=new_docs)

# Method B: Adding simple strings (Quick & Dirty)
vector_store.add_texts(texts=["Junior devs get a free monitor."])
```

---
## 刪除 document

```python
# Delete by ID
# Note: You must provide the IDs you used when adding the docs
# If you didn't provide IDs, LangChain generates UUIDs you can find via vector_store.get()
vector_store.delete(ids=["some_unique_id_123"])
```

---
## 進階搜尋

```python
query = "How much is the DevOps bonus?"

# A. Simple Similarity Search
results = vector_store.similarity_search(query, k=2)

# B. Similarity Search with Scores (Distance)
# Lower score = closer match (more relevant)
results_with_score = vector_store.similarity_search_with_score(query, k=2)

for doc, score in results_with_score:
    print(f"Match found (Score: {score:.4f}): {doc.page_content}")
    print(f"Source: {doc.metadata.get('source')}\n")
```

加上 **metadata** filter：

```python
# A. Search with a Metadata Filter
# "Only look inside the 'hr_update_v2.pdf' file"
filtered_results = vector_store.similarity_search(
    query,
    k=2,
    filter={"source": "hr_update_v2.pdf"}
)
```

---
### 回傳的 object：results_with_score

`List[Tuple[Document, float]]`

```python
[
    # Tuple 1: The Best Match
    (
        Document(
            page_content="DevOps engineers receive a 15% annual bonus.",
            metadata={"source": "salary_2026.pdf", "page": 12}
        ),
        0.1245  # The Score (Distance)
    ),

    # Tuple 2: The Second Best Match
    (
        Document(
            page_content="Senior Backend roles have a 10% bonus structure.",
            metadata={"source": "salary_2026.pdf", "page": 14}
        ),
        0.4582  # The Score (Higher distance = less similar)
    )
]
```

---
### Nearest neighbours（k=2）

- Neighbour 就是最接近的 document。

**1. 怎麼運作**

把每個文字 chunk 看成 3D 空間裡的一個點，你的問題也是一個點。

- **搜尋**：系統找出問題那個點的位置。
- **k=2**：取**最接近的 2 個點**，忽略其他幾千個。

```python
# Returns ONLY the top 2 matches
results = vector_store.similarity_search("DevOps bonus", k=2)

# Result 1: "DevOps get 15% bonus." (Score: 0.1)
# Result 2: "Senior roles get 10% bonus." (Score: 0.3)
# (Result 3 was ignored because k=2)
```

---

- **Distance**：接近 0 → 相似。
- **Similarity score**：接近 0 → 不相似；`similarity = 1 / (1 + distance)`。
