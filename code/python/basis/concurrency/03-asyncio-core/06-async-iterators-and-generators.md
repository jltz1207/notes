---
title: Async Iterators and Generators
aliases: [async for, async generator, AsyncIterator, aclosing, anext, StreamingResponse]
tags: [python, concurrency, asyncio, streaming]
created: 2026-09-18
related: ["[[Coroutine Object]]", "[[Task and Future]]", "[[Timeout and Cancellation]]", "[[asyncio.gather]]"]
---

# Async Iterators and Generators

> 查證日期：2026-09-18（Python 3.14.4、FastAPI 0.141.1、Starlette 1.6.0、uvicorn 0.53.0；下文輸出皆實測）

---
## TL;DR
- **async iterator**：每取下一個值都要 `await` 的 iterator。用 **`async for`** 走訪。
- **async generator**：`async def` 裡面有 `yield`，是寫 async iterator 最簡單的方式。**LLM streaming、FastAPI `StreamingResponse`、LangGraph `astream` 底層都是它。**
- 每一次 `async for` 取值都是一個 **`await` 點**：等待下一個值時，event loop 可以去跑別的 task。
- 用 `break` 提早離開時，generator 的 `finally` **不會立刻執行**。需要確定清理時機的話，用 **`contextlib.aclosing()`**。
- 在 async generator 裡呼叫 blocking code（`time.sleep`、sync 的 HTTP client），一樣會**卡住整個 event loop**。

---

## 1. sync vs async 的 iteration protocol

| | sync | async |
|---|---|---|
| 取得 iterator | `__iter__()` | `__aiter__()` |
| 取下一個值 | `__next__()` | `async __anext__()`（回傳 awaitable） |
| 結束信號 | `raise StopIteration` | `raise StopAsyncIteration` |
| 走訪語法 | `for x in it` | `async for x in it` |
| 內建函式 | `iter()`、`next()` | `aiter()`、`anext()`（3.10+） |
| generator 寫法 | `def` + `yield` | `async def` + `yield` |
| comprehension | `[x for x in it]` | `[x async for x in it]` |

用 class 實作 async iterator：

```python
import asyncio

class Countdown:
    def __init__(self, n):
        self.n = n

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.n == 0:
            raise StopAsyncIteration
        await asyncio.sleep(0.01)      # can await while producing the next value
        self.n -= 1
        return self.n + 1

async def main():
    print([x async for x in Countdown(3)])   # [3, 2, 1]
```

實務上很少手寫 class，幾乎都用 async generator。

---

## 2. async generator

```python
import asyncio, time

async def fake_llm_stream(prompt):
    for token in ["Hello", ",", " world", "!"]:
        await asyncio.sleep(0.1)       # waiting for the next chunk from the network
        yield token

async def main():
    start = time.perf_counter()
    async for tok in fake_llm_stream("hi"):
        print(f"{time.perf_counter() - start:.1f}s {tok!r}")

asyncio.run(main())
```

```
0.1s 'Hello'
0.2s ','
0.3s ' world'
0.4s '!'
```

每個 token **一到就能處理**，不用等全部生成完。這就是 streaming 的意義：使用者看到第一個字的時間（time to first token）從 0.4s 縮短到 0.1s。

---
### 手動取值：`anext()` / `aiter()`

```python
g = fake_llm_stream("x")
type(g).__name__        # 'async_generator'
await anext(g)          # 'Hello'
await anext(g)          # ','
aiter(g) is g           # True
await g.aclose()        # close it explicitly
```

---
### 兩個限制

```python
# 1. Cannot use a plain for loop
for t in fake_llm_stream("x"):
    ...
# TypeError: 'async_generator' object is not iterable

# 2. Cannot return a value
async def g():
    yield 1
    return 5
# SyntaxError: 'return' with value in async generator
```

---

## 3. 和 event loop 的關係

每一次 `async for` 取值，底層就是 `await g.__anext__()`，所以**每一步都可能讓出控制權**：

```mermaid
sequenceDiagram
    participant C as Consumer（async for）
    participant G as Async generator
    participant L as Event loop
    C->>G: await __anext__()
    G->>L: await 網路（讓出控制權）
    Note over L: 去跑其他 task
    L->>G: 資料到了，resume
    G-->>C: yield "Hello"
    C->>C: 處理 token
    C->>G: await __anext__()
    Note over G,L: 重複，直到 StopAsyncIteration
```

所以多個 stream 可以並發消費：

```python
async def consume(name):
    return [tok async for tok in fake_llm_stream(name)]

await asyncio.gather(consume("a"), consume("b"))
# two 0.4s streams -> 0.40s total (not 0.8s)
```

> [!note] 單一 generator 內部仍是依序的
> 一個 generator 產生下一個值之前，一定要先等上一個 `yield` 被取走。「並發」發生在**多個** generator 或 task 之間，不是同一個 generator 內部。

---

## 4. 陷阱一：提早 `break`，清理不會立刻執行

```python
async def stream_with_cleanup(name):
    print(f"[{name}] open connection")
    try:
        for i in range(5):
            await asyncio.sleep(0.01)
            yield i
    finally:
        print(f"[{name}] close connection")
```

```python
# Without aclosing
async for x in stream_with_cleanup("A"):
    if x == 1:
        break
print("after loop A")
await asyncio.sleep(0)
print("after sleep(0) A")

# With aclosing
from contextlib import aclosing

async with aclosing(stream_with_cleanup("B")) as s:
    async for x in s:
        if x == 1:
            break
print("after loop B")
```

實測輸出：

```
[A] open connection
after loop A
after sleep(0) A            <- A still not closed
[B] open connection
[A] close connection        <- A closed LATER, at a point we didn't choose
[B] close connection        <- B closed exactly when the async with block ended
after loop B
```

| | 沒有 `aclosing` | 有 `aclosing` |
|---|---|---|
| `finally` 何時執行 | generator 被回收時，由 event loop 在**之後某個時間點**排程執行 | 離開 `async with` 區塊時**立即**執行 |
| 可預測性 | 取決於 garbage collection 時機 | 確定 |
| 資源（連線、檔案、DB cursor） | 可能被占用一段時間 | 立即釋放 |

原因：sync generator 被回收時可以直接執行 `finally`，但 async generator 的 `finally` 裡可能有 `await`，必須在 event loop 上跑。asyncio 用 `sys.set_asyncgen_hooks` 攔截 async generator 的回收，**把 `aclose()` 排進 loop 之後才執行**。

> [!tip] 規則
> async generator 持有資源（HTTP 連線、DB cursor、檔案）而且可能被提早中斷時，consumer 端用 `async with aclosing(gen) as g:`（3.10+）包起來。

---

## 5. 陷阱二：在 async context 裡用 blocking 的 generator

```python
def sync_stream():                 # a plain (sync) generator
    for t in ["a", "b"]:
        time.sleep(0.2)            # blocking
        yield t

async def ticker():                # should finish in ~0.5s
    for _ in range(10):
        await asyncio.sleep(0.05)

async def consume_sync():
    return [t for t in sync_stream()]

await asyncio.gather(ticker(), consume_sync())
# ticker finished at 0.85s instead of 0.5s — the loop was blocked for ~0.4s
```

同樣的問題也會發生在 async generator 裡呼叫 `requests.get()`、sync 的 LLM SDK 等 blocking 函式。解法：
- 改用 async library（`httpx.AsyncClient`、async 的 LLM SDK）。
- 或是把每一步 blocking 呼叫包成 `await asyncio.to_thread(...)`。

---

## 6. FastAPI `StreamingResponse`

```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

async def token_stream():
    try:
        for i in range(10):
            await asyncio.sleep(0.2)
            yield f"token{i}\n"
    except asyncio.CancelledError:
        print("client disconnected")
        raise                          # always re-raise
    finally:
        print("cleanup")

@app.get("/stream")
async def stream():
    return StreamingResponse(token_stream(), media_type="text/plain")
```

實測（client 收到 2 行後就中斷連線）：

```
client got: token0 on MainThread
client got: token1 on MainThread
---- server log
[async gen] CancelledError (client disconnected)
[async gen] finally: cleanup
```

| 傳給 `StreamingResponse` 的是 | 在哪裡執行 | 實測 thread |
|---|---|---|
| async generator | event loop 上 | `MainThread` |
| sync generator | Starlette 用 `iterate_in_threadpool` 包起來，每次 `next()` 都丟到 thread pool | `AnyIO worker thread` |

Starlette 原始碼（`starlette/concurrency.py`）：

```python
async def iterate_in_threadpool(iterator):
    as_iterator = iter(iterator)
    while True:
        try:
            yield await anyio.to_thread.run_sync(_next, as_iterator)
        except _StopIteration:
            break
```

重點：
- **client 斷線時，async generator 會在目前的 `await` 處收到 `CancelledError`**，`finally` 會執行。這是停止上游 LLM 呼叫、避免繼續計費的時機。
- 捕捉 `CancelledError` 做完紀錄後**一定要 `raise`**，見 [04-timeout-and-cancellation.md](../04-asyncio-api/04-timeout-and-cancellation.md)。
- sync generator 不會卡住 loop（因為 Starlette 把它丟進 thread pool），但會占用 AnyIO thread pool 的名額（上限 40）。

---

## 7. 常見 streaming 模式

### 7.1 轉發 LLM stream（async generator 串 async generator）

```python
async def relay(prompt):
    async with httpx.AsyncClient() as client:
        async with client.stream("POST", LLM_URL, json={"prompt": prompt}) as r:
            async for line in r.aiter_lines():     # upstream is an async iterator too
                if line:
                    yield f"data: {line}\n\n"      # Server-Sent Events format
```

`async with` 寫在 generator 裡：client 斷線 → `CancelledError` → 離開 `async with` → 上游連線跟著關閉。

---
### 7.2 LangGraph / LangChain

`graph.astream(...)`、`astream_events(...)` 回傳的都是 async iterator，所以要用 `async for` 消費：

```python
async for chunk in graph.astream(inputs, stream_mode="updates"):
    ...
```

---

## 8. 選擇指南

| 需求 | 工具 |
|---|---|
| 逐步產生資料，每一步都要等 I/O | async generator |
| 需要保存複雜狀態、或要實作特定介面 | class 實作 `__aiter__` / `__anext__` |
| producer 和 consumer 速度不同，需要 buffer 和 backpressure | `asyncio.Queue`，見 [05-queue.md](../04-asyncio-api/05-queue.md) |
| 多個 producer 同時產生、一個 consumer 收集 | 多個 task + `asyncio.Queue` |

---

## 延伸閱讀

- LLM／LangGraph streaming：[ai/agent/06-streaming/](../../../../../ai/agent/06-streaming/01-streaming-and-invoke.md)（`astream`、`astream_events`、HTTP streaming response）
- FastAPI 的 async 與 streaming：[async-and-streaming.md](../../../fastapi/async-streaming/async-and-streaming.md)

---

## Self-Test
1. async iterator 需要實作哪兩個 method？結束時要拋出什麼？
2. 用一般的 `for` 走訪 async generator 會怎樣？
3. 為什麼兩個 0.4 秒的 stream 用 `gather` 同時消費，總共只要約 0.4 秒？
4. `async for` 裡 `break` 之後，generator 的 `finally` 何時執行？怎樣才能讓它立刻執行？
5. 在 async generator 裡呼叫 `time.sleep(1)` 有什麼後果？
6. FastAPI 的 client 在 streaming 中途斷線，server 端的 async generator 會發生什麼事？
7. 傳 sync generator 給 `StreamingResponse`，它在哪條 thread 上跑？

<details>
<summary>答案</summary>

1. `__aiter__()` 和 `async __anext__()`；結束時拋出 `StopAsyncIteration`。
2. `TypeError: 'async_generator' object is not iterable`，必須用 `async for`。
3. 每一步取值都是 `await`；一個 stream 在等下一個 token 時，event loop 可以推進另一個 stream，等待時間重疊。
4. 由 event loop 在 generator 被回收後的某個時間點排程執行，時機不確定。用 `async with contextlib.aclosing(gen)` 包起來，離開區塊時就會立即執行。
5. 卡住整個 event loop 1 秒，同一個 loop 上的所有 task 都停住。
6. 在目前的 `await` 處收到 `CancelledError`，`finally` 會執行，可以在這裡關閉上游連線。
7. Starlette 用 `iterate_in_threadpool` 把每次 `next()` 丟到 AnyIO thread pool，實測是 `AnyIO worker thread`。

</details>
