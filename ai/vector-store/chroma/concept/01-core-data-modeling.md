---
title: ChromaDB Core Data Modeling
aliases: [tenant, database, collection]
tags: [vector-store, chroma, data-modeling]
created: 2026-08-17
related: ["[[ai/vector-store/chroma/concept/00-overview]]", "[[02-querying-and-filtering]]"]
---

# Core Data Modeling

## 階層結構

階層是：Tenant → Database → Collection。

![Chroma 的階層：一個 Tenant 底下有多個 Database，每個 Database 有多個 Collection，每個 Collection 有多個 Doc](images/chroma-tenancy-hierarchy.png)

```text
[Tenant: North_America_Region]
  |-- [Database: Retail_Banking]
  |     |-- [Collection: Customer_FAQs]   --> (Vectors for front-line tellers)
  |     `-- [Collection: Loan_Guidelines] --> (Vectors for mortgage officers)
  `-- [Database: Wealth_Management]
        `-- [Collection: Compliance_Rules] --> (Vectors for high-net-worth portfolios)

[Tenant: Europe_Region]
  |-- [Database: Retail_Banking]
  |     |-- [Collection: Customer_FAQs]     --> (Localized in French/German/etc.)
  |     `-- [Collection: GDPR_Regulations]  --> (Vectors for strict EU privacy rules)
  `-- [Database: Investment_Banking]
        `-- [Collection: Market_Research]
```

**1. Tenant**

**Tenant** 是最上層的容器。在 SaaS 應用裡，通常每個企業客戶各用一個 tenant。

- **隔離**：「Company A」的資料，「Company B」在實體和邏輯上都看不到。
- **預設值**：沒有指定時，Chroma 把所有東西放進 `default_tenant`。

**2. Database**

一個 tenant 裡可以有多個 **database**，用來把同一間公司裡特定應用或部門的相關資料放在一起。

- **邏輯分組**：例如一個 database 給 `HR_Documents`，另一個給 `Product_Support`。
- **預設值**：沒有建立時，使用 `default_database`。

**3. Collection**

真正的工作在 **collection** 進行。它相當於 SQL 的 table，或一個裝滿文件的資料夾。

- **「列」**：這裡存放文字、metadata 和 vector。
- **搜尋範圍**：搜尋是在*某一個* collection 裡進行，通常不會同時跨多個 collection。

寫 `chromadb.PersistentClient(path="./my_local_vector_db")` 時，Chroma 預設會把所有東西放到名為 `"default_tenant"` 的 tenant，不會提示。

使用 `default_tenant`：

```python
# Initialize the Persistent Client
# This creates a folder named 'my_local_vector_db' on your machine
client = chromadb.PersistentClient(path="./my_local_vector_db")

# Any collection you create here will be saved inside that folder automatically
collection = client.get_or_create_collection("langchain_notes")

collection.add(
    documents=["Persistent client ensures data survives restarts."],
    ids=["id_001"]
)
```

使用自己定義的 tenant：

```python
# Set your custom tenant here
client = chromadb.PersistentClient(
    path="./my_local_vector_db",
    tenant="acme_corp_tenant"  # <-- Define your tenant name here
)

# This collection is now cleanly isolated under the 'acme_corp_tenant' space
collection = client.get_or_create_collection("langchain_notes")

collection.add(
    documents=["Persistent client ensures data survives restarts."],
    ids=["id_001"]
)
```

---
## Vector Store

可以把 **vector store** instance 理解為**指向某個 collection 的 client interface**。

- **Vector database**：整套軟體系統（例如 ChromaDB、Pinecone、Weaviate）。負責硬碟儲存、HNSW index 的計算和安全。
- **Vector store**：LangChain 的抽象，讓 LangChain 能和 database 溝通。寫 `vector_store = Chroma(...)` 時，建立的是一個 **vector store object，指向 vector database 裡的某個 collection**。

---
## Document object

- 一個 collection 存放一個 list 的 document。

![ChromaDB 架構：System 下有 Tenant A、B；Tenant A 有 Prod、Dev 兩個 Database；Prod 裡的 knowledge_base collection 存放大量 doc，每個 doc 包含 text chunk、vector embedding 和 metadata](images/chroma-collection-documents.png)

- 每個 document = 一個原始文字 chunk（一段文字）。

| 組成 | 必填？ | 是什麼 |
| :--- | :--- | :--- |
| **ID** | 是 | 唯一的字串（例如 `"doc_001"`）。Chroma 用它避免重複。 |
| **Document** | 選填* | 實際的原始文字（例如 "The cat sat on the mat"）。 |
| **Embedding** | 選填* | Vector（一串數字）。沒有提供時，Chroma 會從 Document 產生。 |
| **Metadata** | 選填 | 額外資訊的 dictionary（例如 `{"author": "John", "page": 12}`）。 |

```text
Collection: [ langchain_documentation ]
  Embedding Model Matrix: [ text-embedding-3-small ]
    [ Entry 01 ]
      ID: "lc_chunk_001"
      Document: "LangChain is a framework for developing applications powered by
                 large language models (LLMs). It simplifies..."
      Metadata: {"source": "intro.md", "chunk_index": 0, "category": "overview"}

    [ Entry 02 ]
      ID: "lc_chunk_002"
      Document: "The core building blocks of LangChain include Components
                 (modular abstractions for LLMs) and Chains (configur..."
      Metadata: {"source": "architecture.md", "chunk_index": 1, "category": "core"}

    [ Entry 03 ]
      ID: "lc_chunk_003"
      Document: "LangGraph is an extension of LangChain designed to build stateful,
                 multi-actor applications with LLMs by model..."
      Metadata: {"source": "langgraph_intro.md", "chunk_index": 0, "category": "advanced"}
```

---
## ID

### 用 hash 當 ID

資料來自檔案（PDF、文字檔、Markdown）時，這是最好的做法。不要把 chunk 命名為 `id_1`，而是把 chunk 的文字丟進 **SHA-256** 之類的 hash 演算法。

**為什麼比較好：**

- **自動去重**：同一份文件上傳兩次，hash 會一樣。Chroma 發現 ID 已存在，就直接 upsert（覆寫），不會多一筆相同的資料。
- **一致**：文字只要改了一個逗號，hash 就會變，系統就知道這是新的或更新過的版本。

```python
import hashlib

def generate_id(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

text_chunk = "ChromaDB is an AI-native vector database."
unique_id = generate_id(text_chunk)
# Result: '7a8b9c...' (a long unique string)
collection.add(ids=[unique_id], documents=[text_chunk])
```

---
### 用既有的資料庫 ID

在既有的應用（例如 CRM 或 blog）上加 AI 功能時，資料已經有 source of truth，就是你的 SQL database（PostgreSQL、MySQL 等）。

**為什麼比較好：**

- **容易找**：使用者在應用裡刪除一則留言（ID：`comment_882`），可以馬上呼叫 `collection.delete(ids=["comment_882"])`，不用先「搜尋」它。
- **同步 metadata**：不需要把*所有東西*存進 Chroma。Chroma 只存 vector 和 ID，再用 ID 從 SQL database 取完整的 user profile 或價目表。

> **建議**：把 SQL table 裡的長文件切成 chunk 時，用複合 ID：`{SQL_ID}_{CHUNK_INDEX}`（例如 `user_post_45_chunk_1`）。

**總結：該用哪一種？**

| 情況 | 建議的 ID 策略 |
| :--- | :--- |
| 靜態檔案（PDF / 網頁） | 內容的 **SHA-256 hash** |
| 應用資料（使用者 / 留言 / 產品） | **既有的 SQL primary key** |
| 串流資料 / 對話記錄 | **UUID4** 或**以時間戳為基礎的 ID** |

---
## Collection（相當於 table）

**1. Metadata 很彈性：不需要 schema**

在 MySQL 這種傳統 database，要加一個 "Price" 欄位，就要改整個 table 結構。在 Chroma，**metadata** 只是 key-value 的 dictionary，每個 document 都可以不同。

- **Document A**：`{"author": "Alice", "year": 2024}`
- **Document B**：`{"category": "Science", "tags": ["physics", "quantum"]}`
- **Document C**：`{}`（完全沒有 metadata）

Chroma 不會限制，給什麼就存什麼。這對 RAG 很有用，因為不同的資料來源（例如 Slack 訊息和 PDF 章節）要記錄的屬性通常不同。

---
### 1b) hnsw:space 設定

建立 collection 時，就決定了搜尋空間用哪一種**距離算法**。

```python
collection = client.create_collection(
    name="research_papers",
    metadata={"hnsw:space": "cosine"}
)
```

在 collection metadata 加上 `{"hnsw:space": "cosine"}`，就是告訴 Chroma：計算 vector 有多接近時，用它們之間的角度，不用直線距離。

**`modify()` method**

拼錯 collection 名稱，或想改變用途時，用 `.modify()`。

- **可以改**：collection 的名稱，以及 collection 本身的 metadata。
- **不能改**：加入 document 之後，就不能改 `hnsw:space`（distance metric）或 embedding function。要改就必須建立新的 collection，重新 index 資料。

---

**2. Embedding 很嚴格：維度固定**

**Embedding** 就是一長串數字（vector），「維度」就是這串數字的長度。

- **OpenAI（`text-embedding-3-small`）**：產生 **1,536** 個數字。
- **HuggingFace（`all-MiniLM-L6-v2`）**：產生 **384** 個數字。

**為什麼不能混用：**

就像計算 2D 的點 (x, y) 和 3D 的點 (x, y, z) 之間的距離：2D 的點沒有 z，算不出來。

用某個 model 把第一個 document 加進 collection 之後，Chroma 就把這個 collection 固定在該 model 的維度。之後加入不同長度的 vector，Chroma 會拋出 `ValidationError`。
