---
title: Retriever 參數：search_type 與 search_kwargs
aliases: [search_type, search_kwargs, MMR, similarity_score_threshold]
tags: [rag, langchain, retrieval]
created: 2026-08-03
related: ["[[01-retriever-interface]]"]
---

# Parameter

---
# Parameter

## *search_type

### A) similarity

- 直接比對，最常見也最快
- 找數學上和使用者問題「最接近」的 chunk

**結果**：拿到最相關的資訊，但可能**重複**。如果有三個段落都寫「DevOps gets a 15% bonus」，它可能三個都給你，沒有空間留給其他重要細節。

```python
# Standard "Closest Match" Logic
retriever_sim = vector_store.as_retriever(
    search_type="similarity",
    search_kwargs={
        "k": 3  # Just give me the top 3 closest chunks
    }
)

# Example Usage:
# docs = retriever_sim.invoke("What is the DevOps salary?")
```

---
### B) mmr

- 找和問題相似、但彼此*不同*的 chunk
- MMR 確保結果有多樣性

```python
# Diversity-Focused Logic
retriever_mmr = vector_store.as_retriever(
    search_type="mmr",
    search_kwargs={
        "k": 3,              # Final number of chunks to show the AI
        "fetch_k": 20,       # Initial pool to pick from (the 'wide net')
        "lambda_mult": 0.5   # 0.5 is a balance; 0.1 is very diverse, 0.9 is very similar
    }
)
```

---
### C) similarity_score_threshold

- 使用者問了不相關的問題時，這個 retriever 會回傳空的 list，不會硬給一個差的結果。

```python
# Quality-Controlled Logic
retriever_threshold = vector_store.as_retriever(
    search_type="similarity_score_threshold",
    search_kwargs={
        "k": 3,
        "score_threshold": 0.6  # Only return if the match is 60% 'good' or better
    }
)

# Note: If no docs meet the 0.6 threshold, this returns an empty list []
```

---
## 各 search_type 的 search_kwargs 詳解

### k vs fetch_k

k

- 用在 **search_type="similarity"**
- 指定 retriever 最後回傳幾個 Document object

fetch_k

- 用在 **search_type="mmr"**
- 套用過濾或最佳化演算法之前，先取回的候選 document 數量
- 要求：*fetch_k 一定要明顯大於 k*

---
### score_threshold

- 用在 **search_type="similarity_score_threshold"**
- **過濾雜訊**：不會盲目回傳 top k（即使和 prompt 完全無關），而是先算 similarity score（通常正規化到 0 到 1 之間）再決定。

---
### filter（pre-filtering）

- 簡單的 key-value

```python
retriever = vector_store.as_retriever(
    search_kwargs={
        "k": 4,
        "filter": {"notebook_id": "notebook_rag_learning_001"}
    }
)
```

- 進階的邏輯運算子

```python
retriever = vector_store.as_retriever(
    search_kwargs={
        "k": 5,
        "filter": {
            "$and": [
                {
                    "$and": [
                        {"tenant_id": "internal_engineering"},  # Explicit $eq is removed
                        {"status": {"$in": ["published", "active"]}}
                    ]
                },
                {
                    "page_number": {"$gte": 1}  # Operators like $gte are allowed
                }
            ]
        }
    }
)
```

**用 Chroma 內建的 object builder**：應用變大、巢狀 dictionary 難以維護時，可以用 Chroma 內建的 `K` object 語法，自動產生正確的 JSON，不用自己管巢狀結構：

```python
from chromadb import K

# This compiles directly into the nested dictionary structure shown above
chroma_filter = (
    (K("tenant_id") == "internal_engineering") &
    (K("status").is_in(["published", "active"])) &
    (K("page_number") >= 1)
)

retriever = vector_store.as_retriever(
    search_kwargs={"k": 5, "filter": chroma_filter}
)
```

**單階段（pre-filtering）vs 兩階段（post-filtering）**

用 `search_kwargs` 傳入 `filter` 時，vector database 怎麼處理這個 filter，會決定應用的速度和準確度。

**Pre-filtering（單階段）：*現代的 vector database***

現代的 database（例如 Qdrant、Chroma）解析 `search_kwargs` 裡的 `filter`，在執行以 graph 為基礎的 Approximate Nearest Neighbor（ANN）search *同時*或*之前*就套用。

- 過程：先把搜尋範圍縮小到符合 filter 的 vector，再在這個子集合裡走 HNSW graph。
- 結果：效能好；只要存在足夠的資料，保證剛好拿到 *k* 個結果。

**Post-filtering（兩階段）：*陽春或舊的做法***

舊的做法或簡單的 wrapper 先做 vector search，再過濾結果。

- 過程：先從整個 database 找出最接近的 *k* 個 vector，再丟掉不符合 filter 的。
- 結果：要求 *k* = 5，但其中 4 個屬於別的 tenant 或 notebook 時，retriever 只會回傳 1 個 document 給 node，context pipeline 就壞了。

---
## 任何 search_type 都可以加 metadata filter

- 在上面任一種 search type 加 filter，把搜尋限制在特定的文件或部門。

```python
# Combined Logic: Diversity + Metadata Filter
retriever_filtered = vector_store.as_retriever(
    search_type="mmr",
    search_kwargs={
        "k": 3,
        "filter": {"department": "Engineering"}  # Only look in Engineering docs
    }
)
```
