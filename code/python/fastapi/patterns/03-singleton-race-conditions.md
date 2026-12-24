---
title: Singleton 的 race condition
aliases: [singleton race condition, stateless singleton]
tags: [python, fastapi, singleton, concurrency]
created: 2026-08-03
related: ["[[03-process-and-event-loop-model]]", "[[01-static-vs-singleton]]"]
---

# singleton (Race Condition)

## State vs stateless

### State

- 會發生 race condition
- User A 和 User B 在同一毫秒呼叫 singleton 更新同一個變數時，會互相覆寫資料，造成難以預測的 bug

---
### Stateless

- 多條 thread 可以同時執行同一個 method，互不干擾
- 沒有 race condition

---
## 避免 race condition 的方法

1. 保持 stateless（最佳做法）
2. Lock / synchronization
3. Thread-safe 的 collection

---
## Code 範例（race condition）

```python
class store_indexer:
    def __init__(self):
        self.collections = Collection_manager()

    def add_documents(self, docs: list[Document], user_id: str, metadata: dict | None = None):
        metadata = metadata or {}
        user_collection = self.collections.get_or_create_collection(user_id)
        user_collection.add_documents([Document(page_content = doc.page_content, metadata= metadata | doc.metadata) for doc in docs])

    def query(self, query: str, user_id: str):
        user_collection = self.collections.get_or_create_collection(user_id)
        user_collection.query

@lru_cache(maxsize=1)
def get_vector_store_indexer() -> store_indexer:
    return store_indexer()
```

---
### 說明

- lru_cache(maxsize=1) → 讓它變成 singleton
* 一定要回傳同一個 store_index()

---
### 修正

1. Lock
