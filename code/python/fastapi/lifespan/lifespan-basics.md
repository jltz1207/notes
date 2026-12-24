---
title: FastAPI lifespan
aliases: [lifespan, startup, shutdown]
tags: [python, fastapi, lifespan]
created: 2026-08-03
related: ["[[04-task-and-future]]"]
---

# lifespan

## lifespan

- **lifespan** 是 FastAPI 的功能，讓你定義在整個應用程式**啟動時執行一次、關閉時執行一次**的 code，不是每個 request 都執行

**FastAPI 會：**

* Server 啟動時呼叫 `lifespan(app)`
* `yield` **之前**的部分當作啟動邏輯執行
* `yield` **之後**的部分當作關閉邏輯執行
* 停**在** `yield` 時，app 持續處理 request

**為什麼不會結束？**

```python
# FastAPI does something like this internally:
async with lifespan(app):
    await serve_requests_forever()  # <-- blocks here until Ctrl+C
# exits here only when serve_requests_forever() finishes
```

**流程：**

1. 執行到 async with lifespan(app)
2. 第一個 yield
3. 第二個 yield
4. await serve_requests_forever()，直到關閉
5. 關閉
6. 執行剩下的 code（yield 之後的部分）

---
### 例子

**client.py**

```python
@asynccontextmanager
async def checkpointer_lifespan():
    global _saver
    clean_url = settings.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")
    async with AsyncPostgresSaver.from_conn_string(clean_url) as saver:
        await saver.setup()
        _saver = saver
        yield
        _saver = None
```

- 啟動時，執行到 **yield** 為止
- 關閉時，從 **yield** 繼續執行

**main.py**

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with checkpointer_lifespan():
        yield

app = FastAPI(openapi_tags=tags_metadata, lifespan=lifespan)
```

---
### 兩個 yield 的運作

```text
FastAPI enters lifespan(app)
|
├── lifespan() hits:  async with checkpointer_lifespan()
|       |
|       └── checkpointer_lifespan() runs startup:
|               - opens DB connection
|               - saver.setup()
|               - _saver = saver
|               - hits yield  <-- PAUSES here, hands control back to lifespan()
|
├── lifespan() resumes, hits its own yield
|       |
|       └── PAUSES here, hands control back to FastAPI
|
|   === APP IS LIVE, SERVING REQUESTS ===
|
├── FastAPI shuts down, resumes lifespan() after its yield
|
├── lifespan() exits  async with checkpointer_lifespan()
|       |
|       └── checkpointer_lifespan() resumes after its yield:
|               - _saver = None
|               - DB connection closes
|
└── done
```
