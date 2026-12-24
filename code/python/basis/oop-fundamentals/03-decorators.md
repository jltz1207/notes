---
title: Decorators
aliases: [decorator, classmethod, staticmethod, property, lru_cache]
tags: [python, oop, decorator]
created: 2026-08-03
related: ["[[02-inherit]]"]
---

# Decorators (The @ Syntax)

## Decorators @

- decorator 是一個 function，它「包住」另一個 function，不改原本的 code 就能改變行為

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

- 使用 Python 的 abc module（Python standard library）
- @abstractmethod 是一個 decorator，標記這個 method 必須由 subclass override
- Python 不像 C# 有獨立的 **interface** keyword

```python
class VectorStore(ABC):
    """Common interface for all vector database backends."""

    @abstractmethod
    def upsert(self, vectors: list[VectorRecord]) -> None:
        """Insert or update vectors in the store."""
        ...

    @abstractmethod
    def query(
        self,
        embedding: list[float],
        top_k: int = 5,
        filters: Optional[dict] = None,
    ) -> list[QueryResult]:
        """Return the top_k most similar vectors, optionally filtered by metadata."""
        ...
```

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
## 用 pass 表示什麼都不做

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

> **為什麼要用 pass？** Python 不允許 if、for、while、def、class 這些語句後面的 code block 是空的，留空會拋出 IndentationError。放一個 pass，語法就有效。

---
# @classmethod

## @classmethod

- 定義一個綁定在 **class 本身**的 method，而不是綁定在各個 **instance**（object）上
- 用 class 呼叫

  ```python
  # Alternative ways
  user2 = User.from_json('{"name": "Bob", "role": "Tester"}')
  user3 = User.create_admin("Charlie")
  ```

---

用法 1）建立另一種 constructor

- 建立新的 object，而不是用舊 object 的 method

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

用法 2）讀取或修改 class 層級的 state

- 類似 static class 的作用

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

- 和 class 相關的工具 function
- 類似 @classmethod，但不會傳入任何東西（沒有 self 或 cls）

> 把 `@staticmethod` 換成 `@classmethod`，再多加一個 `cls` 參數但不使用它，code 一樣能正常執行，不會出錯。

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

- 把 class 的 method 變成**唯讀的 attribute**
- 呼叫 method 時*不用寫 ( )*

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

- 用 `@property` 時，attribute 預設是唯讀（`chunk.token_count = 10` 會 crash）
- 要*允許*使用者修改，就搭配對應的 `.setter` decorator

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
# @lru_cache & singleton

## @lru_cache

- 預設大小是 128
- 在 Python 內建的 `functools` module
- `LRU` 代表 **Least Recently Used**
- 內建的 **cache 機制**，記錄 function 的輸入和輸出
- **[CACHE]** 用**完全相同的參數**再次呼叫時，`@lru_cache` 會跳過 function 的 code，直接從記憶體回傳結果
- Cache 滿了之後，自動丟掉最久沒被使用的資料（least recently used）
- 用來做 singleton 時，前提是參數不會改變

---
## 例子（maxsize=20）

```text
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
## 例子（maxsize=1）

- 用相同的參數時就是 singleton（只 cache 一個）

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

**Race condition 問題**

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

```text
[Thread-1] Read cached value: 0
[Thread-2] Read cached value: 0   <--- CACHE HIT! Thread-2 gets the exact same 0.
[Thread-1] Saved new value: 1
[Thread-2] Saved new value: 1   <--- Blindsides Thread-1 and overwrites the data.

Final Value in Database: 1
```

兩種主要情況：

1. State **應該**要更新

- 目標：多條 thread 都有正當理由修改共用的值（例如更新銀行餘額或計數器）。
- 解法：thread A 存取時擋住其他 thread（read-write lock、database server、queue）。

2. State **不應該**更新（NOT）

- 目標：cache 只提供唯讀資料（例如設定檔或主題設定）。Thread 需要讀，但不應該改到全域的那一份。
- 解法：改成回傳 immutable object，或在修改之前先對回傳的 object 做 deep copy，才不會改到 cache 裡的 object。

---
## 提高效能

Cache 的最終目標是高的 **hit rate**：在 cache 裡找到需要的東西，不用重算或查 database 的比例。

![Cache size 與 hit rate 的折線圖：size 16 時約 75%，到 128 時約 96%，之後加到 1024 只升到約 99%](images/image76.png)

`maxsize` 太小（例如 `1`）：
- 可能出現 **cache thrashing**。
- 如果 code 輪流處理三個帳戶（`101`、`202`、`303`），cache 大小是 `1`，每次呼叫都會把前一個踢掉。
- 結果付出管理 cache 的 CPU 成本，**hit rate 卻是 0%**，比沒有 `@lru_cache` 還慢。

`maxsize` 大小剛好：
- 放得下應用程式的 working set（某段時間最常存取的資料）。
- Hit rate 會升到 **90%+**，CPU 執行時間大幅減少。

報酬遞減：
- 如上圖，cache 大到放得下 working set 之後（例如 `128`），再加大（到 `1024` 或更多）幾乎不會更快，卻會用掉更多 RAM。

> 沒有參數的 function，`maxsize=1` 和 `maxsize=128` 的輸出和速度完全一樣。因為沒有參數，cache 永遠只有一個 key：空的 tuple `()`。
