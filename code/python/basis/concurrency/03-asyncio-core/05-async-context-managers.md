---
title: Async Context Manager（async with）
aliases: [async with, __aenter__, asynccontextmanager]
tags: [python, asyncio, context-manager]
created: 2026-08-03
related: ["[[04-task-and-future]]", "[[06-async-iterators-and-generators]]"]
---

# async (syntax)

---
# async with

## with (Synchronous Context Manager )

```python
with open("log.txt", "w") as file:
    file.write("Hello")
```

- open and close automatically

When Python enters the block, it calls `__enter__()`. When it leaves the block (or crashes), it calls `__exit__()`. However, both of these operations are blocking. If `__enter__()` takes 2 seconds to open a network socket, your entire server thread freezes. 

---
## async with (Asynchronous Context Manager)

```python
async with httpx.AsyncClient() as client:
    response = await client.get("https://api.example.com")
```

The `async with` syntax replaces those synchronous hooks with two asynchronous magic methods: **`__aenter__()`** and **`__aexit__()`**. Because these methods are asynchronous, they can use the `await` keyword internally. 

Using `async with`, the class must have:

- `__aenter__(self)`
- `__aexit__(self, exc_type, exc_val, exc_tb)`

Build your own asynchronous context manager from scratch:

```python
import asyncio

class AsyncDatabaseConnection:
    def __init__(self, db_url: str):
        self.db_url = db_url
        self.connection = None

    async def __aenter__(self):
        """
        Runs when entering the 'async with' block.
        Must return the object you want to bind to the 'as' variable.
        """
        print("Connecting to database non-blockingly...")
        await asyncio.sleep(1) # Simulating network latency
        self.connection = f"Active connection to {self.db_url}"

        return self.connection # This goes into the 'as' variable

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """
        Runs when leaving the 'async with' block (or on a crash).
        Receives error information if an exception occurred inside the block.
        """
        print("Closing database connection non-blockingly...")
        await asyncio.sleep(0.5) # Simulating socket cleanup

        # Error handling behavior:
        if exc_type is not None:
            print(f"An error occurred inside the block: {exc_val}")
        # Returning True suppresses the error.
        # Returning False (or None) allows the error to bubble up and crash saf...
        return False
```

---

![get_graph() 在 async with get_graph_checkpointer() 裡 yield compiled_graph：執行先暫停並把 graph 交給 caller，caller 用完才恢復，之後 context manager 才安全關閉](images/image85.png)

- if using “return” in this block, the return line will end the lifecycle of checkpointer.  
- the graph will become a zombie (without checkpointer)

---
# @asynccontextmanager 

- **Convertion**

**From: Asynchronous Generator**  (`yield`)   
**To: Asynchronous Context Manager** (an object that implements `__aenter__` and `__aexit__`) 

- wraps your generator inside an internal utility class called `_AsyncGeneratorContextManager` 

**Main Purpose**

Using `@asynccontextmanager` allows you to completely bypass writing a custom class, initializing it, and manually overriding the verbose low-level dunder methods:

- `__aenter__(self)`
- `__aexit__(self, exc_type, exc_val, exc_tb)`

---
## Logic

| 進入階段 (`__aenter__`)： when running `async with template()` , Decorator intercepts, and 啟動Generator execute codes in the blocks，until `yield` 那一行 交出控制權 (`yield`)： Generator 會在 `yield` 這一行立刻凍結它的狀態機 `yield` 右邊的物件會被 `__aenter__` 捕獲，並直接賦值給 `as` 後面的變數。 沙盒執行中： 此時，run `async with` code block此時 Generator 在記憶體中處於暫停（凍結）狀態，它完整地保留了當下的區域變數、資料庫連線或 Socket 控制權。 結束階段 (`__aexit__`)： finished running  `async with` code block（或者中間突然崩潰噴出 Error） 控制權會一秒跳回 Generator。它會從剛才 `yield` 凍結的地方解凍（喚醒），並繼續執行 `yield` 以下的所有清理程式碼。  |
| :---- |

```python
class ManualAsyncContextManager:
    def __init__(self, func, *args, **kwargs):
        # 儲存我們寫的非同步 Generator
        self.gen = func(*args, **kwargs)

    async def __aenter__(self):
        try:
            # 推進 Generator，執行到第一個 yield 並拿到資源
            return await self.gen.__anext__()
        except StopAsyncIteration:
            raise RuntimeError("Generator 沒有 yield 任何資源！")

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # 情況 A：如果 async with 內部的程式碼「平安無事」地執行完了
        if exc_type is None:
            try:
                # 再次推進 Generator，讓 yield 後面的清理程式碼執行
                await self.gen.__anext__()
            except StopAsyncIteration:
                return False  # 正常結束
            raise RuntimeError("Generator 在清理後沒有正常結束！")

        # 情況 B：如果 async with 內部的程式碼「崩潰噴錯」了
        else:
            try:
                # 關鍵：把內部的錯誤，直接「丟回 (Throw)」Generator 當時停在 yield 的那一行！
                await self.gen.athrow(exc_type, exc_val, exc_tb)
            except StopAsyncIteration:
                return True  # 錯誤在 Generator 內部被成功捕獲/吞掉了
            except Exception as e:
                if e is exc_val:
                    return False  # 讓原本的錯誤繼續往上拋，正常引發程式崩潰
                raise  # 在清理過程中引發了新的錯誤
```

---
## Demo Code 

### Pattern A \- 純粹清理模式 (`try...finally`) 

- 當你**不想隱瞞或處理錯誤**，但**鐵定要保證**資源（如資料庫 socket）不論如何都必須關閉時使用

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def database_session_pool(engine):
    # 1. 進入時執行 Setup
    connection = await engine.connect()
    try:
        # 2. 交出連線物件
        yield connection
    finally:
        # 3. 離開時執行 Cleanup（不論內部有沒有噴錯，finally 鐵定會執行）
        # 這能百分之百防止資料庫連線洩漏 (Connection Leak)
        await connection.close()
```

---
### Pattern B \- 事務攔截模式 (`try...except...finally`) 

- 如果你的上下文管理器需要主動**監聽錯誤**，並在崩潰時執行資料庫**回滾 (Rollback)** 事務時使用

```python
@asynccontextmanager
async def transactional_context(session_factory):
    session = session_factory()
    await session.begin()  # 開啟 Transaction 事務
    try:
        yield session
        # 如果 async with 裡面的程式碼沒事，順利走完，就 Commit 寫入
        await session.commit()
    except Exception as e:
        # 如果 async with 裡面的程式碼炸了，控制權會一秒跳到這裡！
        print(f"業務程式碼崩潰: {e}。立即執行 ROLLBACK。")
        await session.rollback()
        raise e  # 重新把錯誤丟出去，讓 FastAPI 拋出 500 錯誤或記錄 Log
    finally:
        # 最後不管成功失敗，一定要關閉 session 釋放 Socket 回 Pool 裡
        await session.close()
```

---
# complicated flow demo

![巢狀 lifespan 的執行順序（手寫編號 1 到 9）：先依序進入 lifespan 和 checkpointer_lifespan 的 aenter()，在 yield 交出控制權、server 開始運行；關閉時再逐層執行 aexit()](images/image90.png)  

---

![@asynccontextmanager 的 checkpointer_lifespan()：yield 之前的 code 等於 __aenter__()，yield 之後的 code 等於 __aexit__()](images/image91.png)

---
# 帶 yield 的 function 何時結束？

> 查證日期：2026-12-18｜Python 3.10.12

在 `async with` 裡使用 `@asynccontextmanager` function 時，function 會**一直停在 `yield`**，等 `async with` 區塊執行完才繼續往下跑，最後才結束。

```python
@asynccontextmanager
async def resource():
    print("1. setup")
    try:
        yield "conn"              # 暫停，把 "conn" 交給 as 後面的變數
    finally:
        print("3. cleanup")       # 區塊結束後才會跑到這裡

async def main():
    async with resource() as r:
        print("2. using", r)
        await asyncio.sleep(0.1)  # 交還 event loop，但 resource() 仍停在 yield
    print("4. after block")
```

實測輸出：

```text
1. setup
2. using conn
3. cleanup
4. after block
```

- **出錯時**：exception 會在 `yield` 那一行被丟回 function。沒有 `try/finally` 的話，`yield` 後面的 cleanup 不會執行（已實測）。
- **只能 `yield` 一次**：`yield` 兩次會出現 `RuntimeError: generator didn't stop`（已實測）。
