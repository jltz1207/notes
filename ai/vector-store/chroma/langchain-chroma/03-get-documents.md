---
title: LangChain Vector Store — 取得全部 documents
aliases: [vectorstore.get, get all documents]
tags: [vector-store, chroma, langchain]
created: 2026-08-22
related: ["[[02-basic-operations]]"]
---

# LangChain Vector Store — 取得全部 documents

## TL;DR

`VectorStore` 這個抽象介面**沒有** `get_all()`。要撈全部 documents 必須往下打穿到底層 client，做法因 vector store 而異。

如果你發現自己經常需要這個操作，通常代表架構有問題 → 見 [架構層面的反思](#5-架構層面的反思)。

---
## 1. 為什麼 LangChain 不提供這個方法

這不是疏漏，是刻意的設計決策。

`VectorStore` 的介面契約只涵蓋三件事：

| 操作 | 方法 |
|---|---|
| 寫入 | `add_documents()` / `add_texts()` |
| 相似度檢索 | `similarity_search()` / `max_marginal_relevance_search()` |
| 刪除 | `delete()` |

「列出全部」是**資料庫**的職責，不是**檢索索引**的職責。不同 backend 對這件事的支援差異極大：

- FAISS 是純向量索引，原文靠外掛的 `docstore` 存，沒有分頁概念
- Pinecone 早期版本根本無法列舉全部 vectors
- Qdrant 有原生 cursor-based scroll
- PGVector 底層是 PostgreSQL，`SELECT *` 就完事

要在介面層統一這些，只能取最小公分母（幾乎等於什麼都不能保證），或是強迫每個 backend 實作它做不到的事。LangChain 選擇不定義。

> [!note] 設計原則
> 抽象層應該只承諾所有實作都能履行的契約。無法統一的能力，留給使用者直接呼叫底層 client。

---
## 2. Chroma

### 2.1 基本用法

```python
# Returns a dict, NOT a list of Document objects
data = vectorstore.get()

print(data.keys())
# dict_keys(['ids', 'embeddings', 'documents', 'uris', 'data', 'metadatas', 'included'])
```

回傳的是**平行陣列組成的 dict**，不是 `list[Document]`：

| Key | 內容 | 預設回傳 |
|---|---|---|
| `ids` | document id 清單 | ✅ 一律回傳 |
| `documents` | 原文字串 | ✅ |
| `metadatas` | metadata dict | ✅ |
| `embeddings` | 向量 | ❌ 需明確要求 |

`embeddings` 預設不回傳是因為記憶體考量 —— 1000 筆 × 1024 維 float32 約 4MB，資料量大時會很痛。

---
### 2.2 轉回 Document 物件

```python
from langchain_core.documents import Document

data = vectorstore.get(include=["documents", "metadatas"])

docs = [
    Document(page_content=content, metadata=meta or {})
    for content, meta in zip(data["documents"], data["metadatas"])
]
```

`meta or {}` 是必要的防禦 —— Chroma 對沒有 metadata 的紀錄會回傳 `None`，直接傳給 `Document` 會炸。

---
### 2.3 加上 filter

`.get()` 支援跟 `similarity_search()` 相同的 `where` 語法：

```python
data = vectorstore.get(
    where={"knowledge_base_id": "kb_123"},
    include=["documents", "metadatas"],
)
```

也支援全文比對條件：

```python
data = vectorstore.get(
    where={"knowledge_base_id": "kb_123"},
    where_document={"$contains": "annual leave"},
)
```

---
### 2.4 分頁

```python
def iter_all_docs(vectorstore, kb_id: str, page_size: int = 500):
    """Yield batches of records instead of loading everything at once."""
    offset = 0
    while True:
        batch = vectorstore.get(
            where={"knowledge_base_id": kb_id},
            limit=page_size,
            offset=offset,
            include=["documents", "metadatas"],
        )
        if not batch["ids"]:
            break
        yield batch
        offset += page_size
```

> [!warning] offset 分頁的隱患
> `limit` / `offset` 分頁**不保證跨頁一致性**。如果分頁過程中有其他 process 在寫入或刪除，可能造成漏讀或重複讀。批次 ingestion 期間做全量匯出要特別注意。
>
> `[VERIFY]` Chroma 是否對 `.get()` 的排序有明確保證，官方文件沒有明說。實測時可比對兩次相同查詢的 `ids` 順序是否一致。

---
### 2.5 只要數量

```python
count = vectorstore._collection.count()
```

底線前綴代表 private attribute，版本升級可能改動。不要寫進 production 邏輯，需要 count 的話建議自己維護在 PostgreSQL 那側。

---
## 3. 各 vector store 對照

| Vector store | 取得全部的方式 | 支援 filter | 支援分頁 | 備註 |
|---|---|---|---|---|
| **Chroma** | `vectorstore.get()` | ✅ | ✅ `limit`/`offset` | 官方 public API |
| **FAISS** | `vectorstore.docstore._dict` | ❌ | ❌ | private，回傳 `{id: Document}`，全部在記憶體 |
| **InMemoryVectorStore** | `vectorstore.store` | ❌ | ❌ | dict，值含 vector |
| **PGVector** | 直接 SQL 查 `langchain_pg_embedding` | ✅ SQL WHERE | ✅ SQL LIMIT | 最乾淨的選項 |
| **Qdrant** | `client.scroll(collection_name=...)` | ✅ | ✅ cursor-based | 原生 cursor，無 offset 一致性問題 |
| **Pinecone** | `index.list()` 逐批取 id 再 `fetch()` | 部分 | ✅ | 兩階段，較繁瑣 |

---
### FAISS 的特殊性

```python
# FAISS keeps vectors in the index and raw text in a separate docstore
all_docs = list(vectorstore.docstore._dict.values())
```

FAISS 本身**只存向量**，`page_content` 和 metadata 存在外掛的 `InMemoryDocstore` 裡。這個設計意味著：

- 沒有 filter 能力（要自己在 Python 端過濾）
- 全部資料常駐記憶體
- 沒有 server，所以也沒有並行寫入的一致性問題

適合小規模、read-heavy 的場景，不適合當多租戶系統的主要 store。

---
## 4. 多租戶場景的注意事項

> [!danger] `.get()` 會繞過 retriever 層的 scope filter
> 如果租戶隔離是在 retriever wrapper（例如 `_scope_filter`）實作的，直接呼叫 `vectorstore.get()` 就跳過了那道防線。這是很容易被忽略的資料外洩路徑。

---
### 建議做法：強制注入 tenant 條件

```python
class KnowledgeBaseStore:
    def __init__(self, vectorstore):
        self._vs = vectorstore

    def list_documents(self, kb_id: str, limit: int = 500, offset: int = 0):
        """Tenant filter is injected here and cannot be overridden by callers."""
        if not kb_id:
            raise ValueError("kb_id is required")
        return self._vs.get(
            where={"knowledge_base_id": kb_id},
            limit=limit,
            offset=offset,
            include=["documents", "metadatas"],
        )
```

把裸的 `vectorstore` 物件包在 service class 裡，不讓上層直接碰到。這跟「用 hook 做 deterministic enforcement，而不是靠 prompt 提醒」是同一個思路 —— **能用結構強制的，就不要靠約定**。

---
## 5. 架構層面的反思

如果「列出全部 documents」是高頻需求，代表 vector store 被當成 source of truth 在用了。

---
### 建議的職責切分

| 層 | 存什麼 | 負責哪些查詢 |
|---|---|---|
| **PostgreSQL** | document 原文、metadata、ingestion 狀態、chunk 對應關係 | 列出檔案、顯示狀態、統計、審計 |
| **ChromaDB** | embedding + 最小必要 metadata（`doc_id`, `knowledge_base_id`, `chunk_index`） | 語意檢索 |

---
### 這樣切的好處

**1. 各取所長**
「列出使用者的所有文件」本來就是關聯式資料庫的強項 —— 有 index、有 transaction、有 JOIN。硬要用向量資料庫做這件事是在跟工具對抗。

**2. 索引可重建**
換 embedding model、調整 chunking 策略時，可以直接 truncate Chroma collection，再從 PostgreSQL 重跑一次 ingestion。如果原文只存在 Chroma 裡，這個操作等於資料遺失。

**3. UI 狀態查詢不受向量檢索延遲影響**
NotebookLM-style 產品需要即時顯示 ingestion 進度（processing / ready / failed），這是 Postgres + Celery 的工作，不該汙染向量層。

**4. 刪除語意清楚**
soft delete、版本管理、audit trail 在 SQL 是成熟問題，在向量資料庫都要自己造輪子。
