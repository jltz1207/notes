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

class store\_indexer:  
    def \_\_init\_\_(self):  
        self.collections \= Collection\_manager()

    def add\_documents(self, docs: list\[Document\], user\_id: str, metadata: dict | None \= None):  
        metadata \= metadata or {}  
        user\_collection \= self.collections.get\_or\_create\_collection(user\_id)  
        user\_collection.add\_documents(\[Document(page\_content \= doc.page\_content, metadata\= metadata | doc.metadata) for doc in docs\])  
     
    def query(self, query: str, user\_id: str):  
        user\_collection \= self.collections.get\_or\_create\_collection(user\_id)  
        user\_collection.query

@lru\_cache(maxsize\=1)  
def get\_vector\_store\_indexer() \-\> store\_indexer:  
    return store\_indexer()

---
### Explanation

- lru\_cache(maxisize=1) \=\> makes it become a singleton  
* must return same store\_index()

---
### Fix

1. Lock  
     
2. 
