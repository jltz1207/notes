# asyncio

`asyncio` 是 Python 內建的函式庫,用來透過 **async/await** 語法撰寫 concurrent 程式碼。

---
## asyncio 提供什麼

### 1. 語法生態系(async / await)

- `async def`
- `await`

### 2. Task 管理器

- 把多個操作綁在一起,讓 event loop 同時追蹤它們

```python
# 三個 DB/API call 同時交給 event loop
results = await asyncio.gather(
    fetch_web_search(query),
    query_vector_db(query),
    check_local_cache(query)
)
```

### 3. 底層 OS 連接器

`asyncio` 內含直接與作業系統網路介面溝通的邏輯(如 Windows IOCP、Linux epoll)。當 `aiohttp` 從 Gemini 讀取 bytes 時,並非直接呼叫 OS,而是透過 `asyncio` 內部的 **Transports / Protocols** 處理底層 socket 通訊。

---
## Pipeline

一次 `await llm.ainvoke(...)` 呼叫實際經過的四層:

```
[你的程式碼: await llm.ainvoke("Hello")]
        |
        v
Layer 1: Python Coroutine(LangChain ainvoke)
組成 JSON payload: {"model": "...", "messages": [...]}
        |
        v
Layer 2: Async HTTP Client(httpx / aiohttp)
建立非阻塞 TCP socket,連到 OpenAI / 雲端 API
        |
        v
Layer 3: asyncio Event Loop(Selectors / uvloop)
向 OS kernel 註冊 socket 的 file descriptor
        |
        v  (讓出 CPU 控制權!)
Layer 4: OS Kernel(Linux epoll / macOS kqueue)
送出網路封包給 LLM server,並等待資料回傳
```

---
## Event Loop vs asyncio

**Event Loop(概念與引擎)**

- 本質是一種 design pattern——一個持續運作的 `while` 迴圈,監聽事件(如網路資料抵達)並在事件發生時執行 callback。
- 幾乎存在於所有軟體工程領域:瀏覽器裡的 JavaScript、Node.js、GUI 框架(如 Flutter)背後都有 event loop。
- 在 Python 中,event loop 是直接掛勾 OS kernel(`epoll`、`kqueue`、`IOCP`)、監控 file descriptor 的底層工具。

**`asyncio`(Python 工具箱,內建)**

- Python 3.4 引入的標準函式庫,是圍繞 event loop 打造的完整框架。
- 提供開發者與底層引擎互動的高階工具:沒有 `asyncio` 就沒有 `async`/`await` 語法、`asyncio.Task`,也沒有 `asyncio.gather()`、`asyncio.to_thread()` 這類輔助函式。

**`asyncio` = 高階層**:提供 `async/await` 語法、`Task` 物件,以及 `asyncio.to_thread()` 這類好用的函式,讓你不用直接處理系統記憶體或網路 socket。

**Event Loop = 低階層**:貼近底層的實際執行機制,直接跟 OS kernel 打交道,監控 binary file descriptor、追蹤 socket 狀態,並在 CPU thread 上逐行執行程式碼。

# gather

## `asyncio.gather(*tasks, return_exceptions=False)`

- 讓多個 task 同時執行(concurrently):

```
[Event Loop Started]
        |
   -----+-----
   |    |    |
   v    v    v
 Task1 Task2 Task3   <-- 同時被排程!
(DB讀取)(DB讀取)(DB讀取)
   |    |    |
[同時等待 I/O ...]
   |    |    |
   v    v    v
 Result1 Result2 Result3

回傳: [Res1, Res2, Res3](保留原本傳入順序)
```

- 保證回傳的 list 順序與傳入的 task 順序一致,**不管哪個 task 先完成**。
  - `gather` 會等到所有 task 都結束。
  - 輸出:`[Result_Task1, Result_Task2, Result_Task3]`。

- `return_exceptions`:
  - `False`(預設):任一 task 拋出的第一個 exception 會立刻往外傳給呼叫者;其他 task 仍在背景繼續跑,但不會被處理。
  - `True`:exception 會被當成正常結果放進回傳的 list 裡。

---

## 常見錯誤

### Bug #1:呼叫同步(blocking)的 DB driver

如果 vector database driver 不支援 `async/await`(例如標準的 `requests` 或同步 DB client):

```python
# BUG: 這會阻塞 event loop!Task 2 要等 Task 1 完全結束才能開始
async def bad_search(query):
    return sync_vector_db.search(query)  # Blocking call!

# 實際上是 100% 依序執行!
results = await asyncio.gather(bad_search("Q1"), bad_search("Q2"))
```

- 修法:改用支援 async 的 DB client(如 `httpx` 或 async vector DB SDK),或把同步呼叫丟給 thread:

```python
# 修法:讓同步 driver 跑在 thread 裡
async def fixed_search(query):
    return await asyncio.to_thread(sync_vector_db.search, query)
```

### Bug #2:在丟給 `gather` 前先 `await`

不小心在建立 list 時就加了 `await`:

```python
# BUG: 每個 task 會被逐一 await,gather 根本看不到 concurrent 執行的機會!
results = await asyncio.gather(
    await search("Q1"),  # 先在這裡等...
    await search("Q2")   # 再等這裡...
)

# 修法:直接把 coroutine / Task 物件丟進去,不要加 'await'
results = await asyncio.gather(
    search("Q1"),
    search("Q2")
)
```

# to_thread

## `asyncio.to_thread(func, *args, **kwargs)`

- 第一個參數:傳函式本身的參考(不要加 `()`)
- 第二個以後的參數:要傳給該函式的任意 positional / keyword 參數

## 問題

在 `async def` 函式(例如 FastAPI route 或 async RAG pipeline)裡,直接呼叫舊有工具、同步 DB driver 或一般 Python 函式,會凍結主要的 event loop thread。

```python
@app.post("/search")
async def search_documents(query: str):
    # 阻塞主 thread!
    # event loop 凍結 200ms,其他使用者都連不上
    results = sync_vector_db.search(query)
    return results
```

## 解法

```python
@app.post("/search")
async def search_documents(query: str):
    # 安全且不阻塞
    # 把這 200ms 的搜尋丟到背景 thread 執行
    # event loop 對其他使用者保持 100% 暢通
    results = await asyncio.to_thread(sync_vector_db.search, query)
    return results
```
