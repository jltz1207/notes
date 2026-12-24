---
title: ChromaDB 基本操作
aliases: [ChromaDB CRUD, PersistentClient, collection.query]
tags: [vector-store, chroma]
created: 2026-08-17
related: ["[[02-fastapi-integration]]"]
---

# ChromaDB Code — Basic Operations

## 初始化與 collection 管理（本機）

`PersistentClient(path="./chroma")` 實際做的事：

- **建立本機目錄**：檢查 `./chroma` 存不存在，沒有就建立。
- **初始化 database 檔案**：在目錄裡建立儲存引擎。用本機的 **SQLite** 存 metadata（collection、document、ID 和結構），並建立 vector index 的檔案（用 `hnswlib` 做 Approximate Nearest Neighbor search）。
- **載入既有資料**：目錄裡已經有之前存的 Chroma database 時，會載入原本的 collection 和 embedding，接著用。

**它會建立 connection pool 嗎？**

不會。`PersistentClient` 是 **embedded** database（和 SQLite、DuckDB 一樣，跑在你的應用程式 process 裡），沒有獨立的 database server，也就沒有網路連線要管理。

它的行為是：

- **單一 process 控制**：client 直接開啟本機 SQLite database 和 vector index 檔案的 file handle。
- **用 thread，不用 pool**：ChromaDB 是 thread-safe。多條 thread 用同一個 `PersistentClient` instance 時，共用底層的檔案連線，由 Python 的 SQLite driver 在內部上鎖，確保資料安全。

| 模式 | 指令 | 適合 |
| :--- | :--- | :--- |
| **Ephemeral（in-memory）** | `client = chromadb.Client()` | 快速測試。script 結束時資料會**清掉**。 |
| **Persistent（本機磁碟）** | `client = chromadb.PersistentClient(path="./db")` | 開發應用。資料**存在**電腦的資料夾裡。 |

```python
import chromadb

# 1. Initialize the local database folder
# Chroma will create the "./chroma_data" folder if it doesn't exist
client = chromadb.PersistentClient(path="./chroma_data")

# 2. Create or Get a Collection
# 'get_or_create_collection' is the safest production method
collection = client.get_or_create_collection(
    name="product_knowledge_base",
    metadata={"hnsw:space": "cosine"}  # Define the math at creation
)

# 3. Utility: List all collections
print(client.list_collections())
```

---
## 新增 / 更新 collection 的資料

- **.upsert()**：檢查 ID 存不存在；存在就更新，不存在就新增。適合用來同步資料。
- `collection` 是一個 **collection object**。

```python
collection.upsert(
    ids=["id_001"],
    documents=["iPhone 15 Pro uses Aerospace-grade titanium."],
    metadatas=[{"category": "mobile", "verified": True}]
)
```

```python
# Define text documents
documents = [
    {"id": "doc1", "text": "Hello, world!"},
    {"id": "doc2", "text": "How are you today?"},
    {"id": "doc3", "text": "Goodbye, see you later!"},
]

for doc in documents:
    collection.upsert(ids=doc["id"], documents=[doc["text"]])
```

---
## Query

```python
results = collection.query(
    query_texts=["How do rockets work?"],
    n_results=5,
    where={"source": "nasa_handbook"}  # Only search within this source
)
```

**說明**

`collection.query(...)` 一定要提供其中一個：

- `query_texts=[...]` 或
- `query_embeddings=[...]`

兩個都沒有，就不是有效的 query。

其他都是選填：

- `n_results`（不填會用預設值）
- `where`
- `where_document`
- `include`

各參數的意思：

- `query_texts` 或 `query_embeddings`：你要搜尋的內容。傳 `query_texts` 時，Chroma 會用你的 `embedding_function` 把文字轉成 vector。
- `n_results`：回傳幾個最接近的結果。
- `where`：metadata filter（例如只要 `{"topic": "aws"}` 的 document）。
- `where_document`：依 document 的文字內容過濾。
- `include`：要回傳哪些欄位（`documents`、`metadatas`、`distances` 等）。

要包含 embedding（預設不回傳）：

```python
results = chroma_service.collection.query(
    query_texts=["good"],
    n_results=3,
    include=["documents", "metadatas", "distances", "embeddings"]
)
```

**結果**

- 一個 dictionary：`results['documents']`、`results['distances']` 等。

```python
{
    'ids': [['id_99', 'id_201']],
    'distances': [[0.098, 0.115]],
    'metadatas': [[
        {'year': 2022, 'status': 'published', 'author': 'Dr. Aris'},
        {'year': 2020, 'status': 'published', 'author': 'NASA Team'}
    ]],
    'documents': [[
        "Recent 2022 developments in ion propulsion suggest...",
        "The 2020 Artemis mission guidelines state that..."
    ]],
    # ... other fields ...
}
```

---
## 限制：高並行會碰到 database lock

`PersistentClient` 底層用 SQLite 存 metadata。**多個操作同時**修改 database（尤其是寫入或平行的 async task）時，容易出現 **database lock**（`Timeout` 或 `Locked` 錯誤）。

要跑高並行的 production 系統，就不要用 `PersistentClient`，改用 Chroma 的 **client-server mode**：用 `chromadb.HttpClient()` 連到獨立的 Docker container 或 server，才能穩定處理多個 client 的流量。
