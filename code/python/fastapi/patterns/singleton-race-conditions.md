# singleton (Race Condition)

## State vs Stateless

### State

- Race Condition happens  
- If User A and User B call the singleton at the exact same millisecond to update a variable, they will overwrite each other's data, leading to unpredictable bugs 

---
### Stateless

- Multiple threads can execute the same method at the same time without interfering with each other  
- No Race Conditions

---

## Strategy against Race Condition

1. keep it stateless (Best practice)  
2. Locking/Synchronization  
3. Thread-Safe Collections 

---

## Example Code (Race Condition)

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
### Explanation

- lru\_cache(maxisize=1) \=\> makes it become a singleton  
* must return same store\_index()

---
### Fix

1. Lock  
     
2. 
