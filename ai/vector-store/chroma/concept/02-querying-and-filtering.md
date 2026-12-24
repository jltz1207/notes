---
title: ChromaDB 查詢與過濾
aliases: [metadata filter, where_document, distance metric]
tags: [vector-store, chroma, retrieval]
created: 2026-08-17
related: ["[[01-core-data-modeling]]", "[[03-embedding-pipeline]]"]
---

# Advanced Querying & Filtering

## 1. Metadata filter（where）

Query 會回傳一個 dictionary。

---
### 常用的運算子

- **$eq / $ne**：等於 / 不等於
- **$gt / $gte**：大於 / 大於或等於
- **$lt / $lte**：小於 / 小於或等於

---
### 例子 1：單一條件

```python
results = collection.query(
    query_texts=["How do rockets work?"],
    n_results=5,
    where={"source": "nasa_handbook"}  # Only search within this source
)
```

```python
{
    'ids': [['id_102', 'id_445']],
    'distances': [[0.124, 0.256]],
    'metadatas': [[
        {'source': 'nasa_handbook', 'page': 12},
        {'source': 'nasa_handbook', 'page': 88}
    ]],
    'embeddings': None,
    'documents': [[
        "Rockets operate on Newton's Third Law of Motion...",
        "The combustion of fuel in the engine creates thrust..."
    ]],
    'uris': None,
    'data': None,
    'included': ['metadatas', 'documents', 'distances']
}
```

---
### 例子 2：邏輯運算子（$and / $or）

```python
results = collection.query(
    query_texts=["How do rockets work?"],
    where={
        "$and": [
            {"year": {"$gte": 2020}},
            {"status": {"$eq": "published"}}
        ]
    }
)
```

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

例子 3：多層條件

```python
# The user's attributes (usually from your Auth system/JWT)
current_user_dept = "engineering"
current_user_clearance_levels = ["low", "medium"]  # They can see low AND medium

results = collection.query(
    query_texts=["What are our company goals for the next quarter?"],
    n_results=5,
    where={
        "$and": [
            # Requirement 1: Must be in their department OR be 'general'
            {
                "$or": [
                    {"dept": {"$eq": current_user_dept}},
                    {"dept": {"$eq": "general"}}
                ]
            },
            # Requirement 2: Clearance level must be in their allowed list
            {
                "clearance": {"$in": current_user_clearance_levels}
            }
        ]
    }
)
```

#### 權限 filter 的建議

##### 處理「公開」資料

Metadata 裡一定要有 "public" 或 "global" 標記。這樣 query 邏輯比較簡單，因為可以固定用 `$or` 把使用者自己的權限和 `{"is_public": True}` 合起來。

##### 「空」結果的問題

在重視安全的應用裡，使用者沒有任何權限時，filter 會回傳 `None`。UI 要好好處理這種情況：

```python
if not results['ids'] or len(results['ids'][0]) == 0:
    print("Access Denied: No documents found within your permission level.")
```

---
## 依文件內容過濾（where_document）

有時想依**文字本身**過濾，不想對全部資料做 vector search。例如「找出提到 'Internal Use Only' 的 document，再在這些裡面做 vector search」。

- **$contains**：回傳包含特定字串的 document。
- **$not_contains**：回傳不包含該字串的 document。

```python
results = collection.query(
    query_texts=["security protocols"],
    where_document={"$contains": "confidential"}
)
```

---
## Distance metric

前面看過 `{"hnsw:space": "cosine"}`，這裡說明各種算法*為什麼*會影響 query 結果。

**Cosine similarity（文字最常用）**

- **看什麼**：方向。
- **邏輯**：一份 100 個單字、另一份 1,000 個單字沒關係。講同一個主題，兩個 vector 之間的**角度**就小。
- **適合**：大多數 NLP 和 chatbot 工作。

**L2（Euclidean distance）**

- **看什麼**：長度 / 直線距離。
- **邏輯**：把 vector 當成地圖上的點。(0, 0) 到 (3, 4) 剛好是 5 個單位。
- **適合**：圖片搜尋，或資料的「強度」、「長度」是關鍵特徵時。

**Inner product（IP）**

- **看什麼**：投影。
- **邏輯**：常用於推薦系統（例如 Netflix、Amazon），「熱門程度」或「權重」已經包含在 vector 裡。

---
## 直接用 vector 查詢

有時沒有「文字問題」，而是已經有 vector（可能來自另一次搜尋或另一個 model），想直接找相符的結果。

```python
# Instead of query_texts, use query_embeddings
results = collection.query(
    query_embeddings=[[0.1, 0.2, 0.3, ...]],
    n_results=3
)
```
