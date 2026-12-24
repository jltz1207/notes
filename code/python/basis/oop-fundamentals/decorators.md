# Decorators (The @ Syntax)

## Decorators @

- a decorator is a function that "wraps" another function to change its behavior without modifying its code

```python
import time

def log_runtime(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)  # Run your actual function
        print(f"Executed in {time.time() - start:.4f}s")
        return result
    return wrapper

@log_runtime
def fetch_users():
    # Imagine a slow DB call here
    time.sleep(1)
```

---
# @abstractmethod

---
# abstract interface

- use python abc module (python standard library)

- @abstractmethod is a decorator method  
* marks a method as one that subclasses must override

- In python, it doesn’t have a separate **interface** keyword like C\#

| class VectorStore(ABC):     """Common interface for all vector database backends."""     @abstractmethod     def upsert(self, vectors: list\[VectorRecord\]) \-\> None:         """Insert or update vectors in the store."""         ...     @abstractmethod     def query(         self,         embedding: list\[float\],         top\_k: int \= 5,         filters: Optional\[dict\] \= None,     ) \-\> list\[QueryResult\]:         """Return the top\_k most similar vectors, optionally filtered by metadata."""         ... |
| :---- |

```python
from vectorstore.base import VectorStore, VectorRecord, QueryResult

class PineconeStore(VectorStore):
    def __init__(self, api_key: str, index_name: str):
        self.client = Pinecone(api_key=api_key)
        self.index_name = index_name
        self.index = self.client.Index(index_name)

    def upsert(self, vectors: list[VectorRecord]) -> None:
        items = [
            {"id": v["id"], "values": v["embedding"], "metadata": {"text": v["text"]}}
            for v in vectors
        ]
        self.index.upsert(vectors=items)

    def query(
        self, embedding: list[float], top_k: int = 5, filters: dict | None = None
    ) -> list[QueryResult]:
        response = self.index.query(
            vector=embedding,
            top_k=top_k,
            filter=filters or None,
            include_metadata=True,
        )
```

---

## use pass to do nothing

```python
from abc import ABC, abstractmethod

# The abstract blueprint
class Vehicle(ABC):
    @abstractmethod
    def start_engine(self):
        """Must be implemented by all subclasses."""
        pass

    def honk(self):
        """Regular methods can also be included and are inherited as normal."""
        return "Beep beep!"
```

| Why use pass? Python does not allow empty code blocks after statements like if, for, while, def, or class. Leaving these blocks blank throws an IndentationError. Placing pass inside them keeps the code syntactically valid.  |
| :---- |

---
# @classmethod

## @classmethod 

- define a method that is bound to the **class itself**, rather than to individual **instances** (objects) of that class 

- calling with the class  
  ```python
  # Alternative ways
  user2 = User.from_json('{"name": "Bob", "role": "Tester"}')
  user3 = User.create_admin("Charlie")
  ```

---

Usecase 1） Creating Alternative Constructors 

- create a new object instead of using method of old object

```python
import json

class User:
    def __init__(self, name, role):
        self.name = name
        self.role = role

    # Alternative constructor 1: Create a user from a JSON string
    @classmethod
    def from_json(cls, json_string):
        data = json.loads(json_string)
        # cls(...) is exactly the same as calling User(...)
        return cls(name=data["name"], role=data["role"])

    # Alternative constructor 2: Create a default admin user
    @classmethod
    def create_admin(cls, name):
        return cls(name=name, role="Admin")

# --- How you use them ---

# Standard way
user1 = User("Alice", "Developer")

# Alternative ways
user2 = User.from_json('{"name": "Bob", "role": "Tester"}')
user3 = User.create_admin("Charlie")
```

Usecase 2\) Accessing or Modifying Class-Level State

- like what static class do

```python
class DatabaseConnection:
    # Class-level variable shared by all instances
    _timeout = 30

    @classmethod
    def get_timeout(cls):
        return cls._timeout

    @classmethod
    def set_timeout(cls, seconds):
        cls._timeout = seconds

# You don't need to instantiate the class to change or view this state
print(DatabaseConnection.get_timeout())  # Output: 30
DatabaseConnection.set_timeout(60)
print(DatabaseConnection.get_timeout())  # Output: 60
```

---
# @staticmethod

@staticmethod

- a utility function that performs a task related to the class   
- similar to what @classmethod did, but not passing anything (self or cls)

| Replace `@staticmethod` with `@classmethod` but simply ignore or don't use the `cls` argument inside the method, your code will run completely fine without throwing any errors.  |
| :---- |

```python
class Document:
    def __init__(self, content, metadata):
        self.content = content
        self.metadata = metadata

    # 1. Normal Method (Needs instance state 'self')
    def summary(self):
        return f"Doc length: {len(self.content)} characters."

    # 2. Class Method (Needs class blueprint 'cls' to create a new object)
    @classmethod
    def from_json(cls, json_str):
        data = json.loads(json_str)
        return cls(content=data["text"], metadata=data["meta"])

    # 3. Static Method (Pure utility. Doesn't need 'self' or 'cls')
    @staticmethod
    def is_valid_json(string):
        try:
            json.loads(string)
            return True
        except ValueError:
            return False
```

---
# @property

@property

- turn a class method into a **read-only attribute**  
- call a method *without using ( )*

```python
class DocumentChunk:
    def __init__(self, text: str):
        self.text = text

    # Turns this method into a property attribute
    @property
    def token_count(self) -> int:
        # A simple estimation: 1 token ~= 4 characters
        return len(self.text) // 4

# --- How you use it ---
chunk = DocumentChunk("Hello world, this is an AI pipeline.")

# NOTICE: No parentheses () used here! It looks like a simple property.
print(chunk.token_count)  # Output: 9

# If we change the text, the property automatically updates next time we access it
chunk.text = "Short text."
print(chunk.token_count)  # Output: 2
```

---

@property.setter 

- When you use `@property`, that attribute becomes read-only by default (`chunk.token_count = 10` would crash)   
    
- *let* users to be able to modify it, you couple it with a matching `.setter` decorator 

```python
class APIClient:
    def __init__(self, timeout: int):
        self._timeout = timeout

    @property
    def timeout(self):
        return self._timeout

    # This intercepts any attempt to write data to 'timeout'
    @timeout.setter
    def timeout(self, value: int):
        if value <= 0:
            raise ValueError("Timeout must be a positive integer!")
        self._timeout = value

# --- How you use it ---
client = APIClient(30)

client.timeout = 60     # Works perfectly fine
client.timeout = -5     # CRASHES safely with: ValueError: Timeout must be a positive
```

---
# @lru\_cache & singleton

## @lru\_cache 

- The default size is 128  
- Python’s built-in `functools` module   
- `LRU` stands for **Least Recently Used**.   
- built-in **caching mechanism** that tracks the inputs and outputs of a function   
    
- \[CACHE\] If you call a function with the **exact same arguments** more than once, `@lru_cache` skips executing the function code entirely and instantly returns the result from memory 

- Once the cache fills up to its maximum size, it automatically discards the data that hasn't been requested in the longest time (the "least recently used" data).   
* suppose singleton’s argument won’t change

---

## Example (maxsize=20)

```
[ Mechanic / App Code ]            [ Tool Rack / @lru_cache(maxsize=20) ]            [ Vault / Heavy Source ]

-- 1. GetTool("10mm Wrench") ----------------->
      (Cache Miss - Slot 1 empty)                 --- 2. Fetch from Vault ------------->
                                                   <-- 3. Return Physical Wrench -------
<-- 4. Receives Wrench -------------------------                                       -[ Stores in Slot 1 ("10mm Wrench") ]

-- 5. GetTool("Screwdriver") ------------------>
                                                   -- 6. Fetch from Vault ------------->
                                                   <-- 7. Return Physical Screwdriver ---
<-- 8. Receives Screwdriver ---------------------                                      -[ Stores in Slot 2 ("Screwdriver") ]

-- 9. GetTool("10mm Wrench") ------------------>
      (CACHE HIT! - Matches Slot 1)
<-- 10. Returns Cached Wrench --------------------                                     (Instantly grabbed off the shelf)

—— 11. [Time Passes: 18 more unique tools are requested. All 20 slots fill up completely] ——

-- 12. GetTool("Spark Plug Gapper") ---------->
      (Cache Miss - All 20 slots full)            -- 13. [Eviction Policy Enforced]
                                                        Identifies Least Recently
                                                        Used tool (e.g., "Old Hammer"
                                                        in Slot 3) and drops it.

                                                   -- 14. Fetch from Vault ------------->
                                                   <-- 15. Return Spark Plug Gapper -----
<-- 16. Receives Spark Plug Gapper --------------                                       -[ Stores in newly freed slot ]
```

---

## Example (maxsize=1)

- singleton when using the same argument (cached one only)

```python
# We set maxsize=1. The cache will only store the results of ONE file at a time.
@lru_cache(maxsize=1)
def load_config_file(filename):
    print(f"\n[System] Reading and parsing {filename} from disk...")
    time.sleep(1.5)  # Simulating a slow disk/network read
    return {"status": "success", "file": filename, "loaded_at": time.time()}

# --- Let's test the cache behavior ---

# 1. First call: Cache miss (takes 1.5 seconds)
print(load_config_file("config_v1.json"))

# 2. Second call (same file): Cache hit (instant!)
print(load_config_file("config_v1.json"))

# 3. Third call (different file): Cache miss (takes 1.5 seconds)
# Because maxsize=1, this completely ejects "config_v1.json" from memory.
print(load_config_file("config_v2.json"))

# 4. Fourth call (back to original file): Cache miss again!
# Since we evicted "config_v1.json" in step 3, we must read it from disk again.
print(load_config_file("config_v1.json"))
```


**Race Condition Problem**

```python
@lru_cache(maxsize=1)
def fetch_cached_value():
    # In a real app, this reads from a database or file
    return shared_database_value

def add_one_to_total(thread_name):
    global shared_database_value

    # 1. READ the value from the cache
    local_copy = fetch_cached_value()
    print(f"[{thread_name}] Read cached value: {local_copy}")

    # Simulating a tiny delay where the CPU switches threads
    time.sleep(0.01)

    # 2. WRITE the incremented value back to the database
    shared_database_value = local_copy + 1
    print(f"[{thread_name}] Saved new value: {shared_database_value}")

# --- Run two threads trying to add 1 at the same time ---

t1 = threading.Thread(target=add_one_to_total, args=("Thread-1",))
t2 = threading.Thread(target=add_one_to_total, args=("Thread-2",))

t1.start()
t2.start()
t1.join()
t2.join()

print(f"\nFinal Value in Database: {shared_database_value}")
```

```
[Thread-1] Read cached value: 0
[Thread-2] Read cached value: 0   <--- CACHE HIT! Thread-2 gets the exact same 0.
[Thread-1] Saved new value: 1
[Thread-2] Saved new value: 1   <--- Blindsides Thread-1 and overwrites the data.

Final Value in Database: 1
```

Two Main Scenario

1\. The State IS Supposed to Be Updated

- The Goal: Multiple threads legitimately need to change a shared value (like updating a bank balance or a counter).
- Solution: Block when thread A is accessing read-write lock (database server) queue

\- \- \- \- \- \- \- \-

2\. The State is NOT Supposed to Be Updated

- The Goal: The cache is just serving read-only data (like a configuration file or a theme setting). Threads need to look at it, but they shouldn't be changing the global copy.
- Solution: return immutable object instead (so user can mutate the cached object) deep copy of the returned object, before mutation


---

## For Higher Performance

In caching, the ultimate goal is a high **Hit Rate** (the percentage of times the system finds what it needs in the cache instead of recalculating or querying the database). 

---
### ![Cache size 與 hit rate 的折線圖：size 16 時約 75%，到 128 時約 96%，之後加到 1024 只升到約 99%](../images/image76.png)

If `maxsize` is too small (e.g., `1`):
You risk **Cache Thrashing**. If your code rotates between processing three different accounts (`101`, `202`, `303`), a cache size of `1` means every single call evicts the previous one. You end up paying the CPU overhead of managing the cache, but you get a **0% hit rate**. The app runs slower than it would without `@lru_cache`.

If `maxsize` is perfectly sized:
It fits your application's "working set" (the collection of data most frequently accessed at any given time). Your hit rate climbs toward **90%+**, drastically reducing CPU execution time.

The Law of Diminishing Returns:
As shown in the graph above, once your cache is large enough to hold your active working set (e.g., `128`), increasing it further (to `1024` or more) yields almost no speed improvement, while consuming significantly more RAM.

| Example for a function with no parameters, `maxsize=1` and `maxsize=128` behave exactly the same in terms of your application's output and speed. Because there are no arguments, the cache only ever has one unique key to store: an empty tuple `()`. |
| :---- |


