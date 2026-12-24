---
title: asyncio.to_thread
aliases: [to_thread, run_in_executor]
tags: [python, concurrency, asyncio, threading]
created: 2026-09-17
related: ["[[Python asyncio]]", "[[Event Loop vs asyncio]]", "[[asyncio.gather]]"]
---

# asyncio.to_thread

- 對象
    - to_thread 是給「會 blocking 的 sync function」用的，而且主要是 I/O 類的 blocking。

---
## TL;DR
- `to_thread` 把 **blocking 的 sync function** 丟到 **worker thread** 執行，event loop 不會被卡住。
- 傳入的是 **function 本身**，不是 function 的呼叫結果：`to_thread(f, x)`，不是 `to_thread(f(x))`。
- 適合 **blocking I/O**；**CPU-bound 沒有加速**（GIL）。
- **cancel 不會停止 thread**，function 一定會跑完。

---

## 1. 為什麼需要它

### 1.1 問題：blocking code 會卡住 event loop

event loop 只有一條 thread。coroutine 裡的 blocking call（`time.sleep`、`requests.get`）**不會讓出控制權**，所有其他 task 只能乾等。

```mermaid
flowchart LR
    subgraph Bad["❌ 直接呼叫 blocking function"]
        L1["Event Loop thread"] --> B1["requests.get()<br/>卡住 1.5s"]
        B1 -.->|"其他 task 全部停擺"| X1["ticker / 其他 request"]
    end
    subgraph Good["✅ asyncio.to_thread"]
        L2["Event Loop thread"] -->|"丟出去"| W["Worker thread<br/>requests.get()"]
        L2 --> T2["繼續跑其他 task"]
        W -.->|"完成後通知"| L2
    end
```

- 差別在 `requests.get()` 跑在哪條 thread：在 loop thread 上，其他 task 全部停擺。
- 丟到 worker thread 後，loop thread 是空的，可以繼續服務其他 task。

---
### 1.2 Demo：卡住 vs 不卡住

- blocking_io 是一個sync 的function

```python
import asyncio
import time

def blocking_io(n):
    time.sleep(n)                    # simulate blocking call
    return f"done after {n}s"

async def ticker():
    for _ in range(3):
        print(f"  tick {time.perf_counter() - T0:.1f}")
        await asyncio.sleep(0.5)

async def bad():
    blocking_io(1.5)                 # blocks the event loop

async def good():
    await asyncio.to_thread(blocking_io, 1.5)

async def main():
    global T0
    print("bad:")
    T0 = time.perf_counter()
    await asyncio.gather(bad(), ticker())

    print("good:")
    T0 = time.perf_counter()
    await asyncio.gather(good(), ticker())

asyncio.run(main())
```

輸出：

```
bad:
  tick 1.5      ← ticker waited 1.5s before its first run
  tick 2.0
  tick 2.5
good:
  tick 0.0      ← ticker runs immediately
  tick 0.5
  tick 1.0
```

---
### 1.3 典型用途

| 情境 | 例子 |
|---|---|
| sync HTTP client | `requests` |
| sync DB driver | `pyodbc`、`psycopg2`、sync SQLAlchemy |
| 檔案讀寫 | `open().read()`、`pandas.read_csv()` |
| 只有 sync 版本的 SDK | 部分雲端、vector DB、第三方 API client |

> [!tip] 優先順序
> 有 async library（`httpx`、`aiohttp`、`asyncpg`、`aiofiles`）就用 async library；
> 沒有時才用 `to_thread`。

---
## 2. 基本用法

### 2.1 Signature

```python
result = await asyncio.to_thread(func, /, *args, **kwargs)  # Python 3.9+
```

| 參數 | 說明 |
|---|---|
| `func` | **sync** function 本身（不要加 `()`） |
| `*args` / `**kwargs` | 傳給 `func` 的參數 |
| 回傳 | coroutine；`await` 後得到 `func` 的回傳值 |

- `func` 拋出的 exception 會在 `await` 處重新拋出，可以直接 `try/except`。

---
### 2.2 搭配 `gather` 同時跑多個

```python
async def main():
    # both run concurrently in worker threads
    results = await asyncio.gather(
        asyncio.to_thread(blocking_io, 1),
        asyncio.to_thread(blocking_io, 2),
    )
    print(results)  # ['done after 1s', 'done after 2s'], total ~2s, not 3s
```

---

## 3. 底層運作

### 3.1 CPython 實作（精簡）

```python
async def to_thread(func, /, *args, **kwargs):
    loop = asyncio.get_running_loop()
    ctx = contextvars.copy_context()
    func_call = functools.partial(ctx.run, func, *args, **kwargs)
    return await loop.run_in_executor(None, func_call)
```

三件事：
1. 複製目前的 `contextvars`。
2. 用 `functools.partial` 把 `kwargs` 包進去。
3. 交給 `run_in_executor(None, ...)`，`None` 代表使用 **default `ThreadPoolExecutor`**。

---
### 3.2 執行流程

```mermaid
sequenceDiagram
    participant C as Coroutine
    participant L as Event Loop thread
    participant P as ThreadPoolExecutor
    participant W as Worker thread
    C->>L: await to_thread(func)
    L->>P: submit(func)
    P->>W: 分配 worker 執行 func
    L-->>C: 回傳 Future，coroutine 暫停
    Note over L: 繼續跑其他 task
    W->>W: func 執行中（blocking）
    W-->>L: 完成，call_soon_threadsafe 設定結果
    L->>C: resume，拿到回傳值
```

- Coroutine 暫停、loop 繼續跑；真正 blocking 的只有 worker thread。
- Worker 不能直接改 loop 的狀態，要用 `call_soon_threadsafe` 通知。

---
### 3.3 為什麼有 GIL 還能加速 I/O？

> GIL 的完整說明見 [04-gil.md](../01-foundations/04-gil.md)。

- GIL 限制同一時間**只有一條 thread 執行 Python bytecode**。
- 但 blocking I/O（`time.sleep`、socket、檔案讀寫）**等待時會釋放 GIL**。
- 所以多條 thread 的**等待時間可以重疊**，道理和 [[asyncio.gather]] 的 concurrency 一樣。

---
### 3.4 Default thread pool

| 項目 | 說明 |
|---|---|
| 建立時機 | 第一次使用時才建立（lazy） |
| `max_workers` | `min(32, cpu_count + 4)`；3.13 起 `cpu_count` 改用 `os.process_cpu_count()` |
| 生命週期 | `asyncio.run()` 結束時會關閉 default executor |
| 共用 | 同一個 loop 內所有 `to_thread` 共用同一個 pool |
| thread 名稱 | 純 asyncio loop：`asyncio_N`；uvloop（uvicorn）：`ThreadPoolExecutor-0_N` |

> [!note] 在 FastAPI 裡，這不是唯一的 thread pool
> `def` endpoint 走的是另一個 **AnyIO thread pool**（上限 40），和 `to_thread` 的 pool 互不共用；開多個 uvicorn worker 時，每個 worker 各有一套，也不會跨 worker 借用 thread。
> 詳見 [02!-event-loop-architecture.md](02!-event-loop-architecture.md) 的「其實有兩個 thread pool」一節。

---
### 3.5 `contextvars` 會被帶進 thread

```python
import contextvars

request_id = contextvars.ContextVar("request_id", default="-")

def log(msg):
    print(f"[{request_id.get()}] {msg}")

async def main():
    request_id.set("req-42")
    await asyncio.to_thread(log, "inside worker thread")

asyncio.run(main())
# [req-42] inside worker thread
```

> [!note] 用途
> logging 的 request ID、tracing context 等，在 worker thread 內依然讀得到。
> 直接用 `run_in_executor` **不會**自動複製 context。

---
### 3.6 `to_thread` vs `run_in_executor`

| | `asyncio.to_thread` | `loop.run_in_executor` |
|---|---|---|
| Python 版本 | 3.9+ | 3.4+ |
| 傳 `kwargs` | 直接傳 | 需 `functools.partial` |
| 複製 `contextvars` | ✅ | ❌ |
| 指定 executor | ❌（只用 default） | ✅（thread 或 process pool） |
| 適用 | 一般 blocking I/O | 自訂 pool、CPU-bound（process pool） |

```python
# run_in_executor equivalent, with kwargs
loop = asyncio.get_running_loop()
result = await loop.run_in_executor(
    None, functools.partial(fetch, url, timeout=5)
)
```

---

## 4. 注意事項

### 4.1 ❌ CPU-bound 沒有加速

純 Python 計算不會釋放 GIL，多條 thread 只能輪流跑。

```python
def cpu(n):
    total = 0
    for i in range(n):
        total += i
    return total

# sequential:  ~0.60s
# to_thread x2: ~0.56s   ← almost no speedup
```

改用 process pool：

```python
from concurrent.futures import ProcessPoolExecutor

async def main():
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor() as pool:
        results = await asyncio.gather(
            loop.run_in_executor(pool, cpu, 10_000_000),
            loop.run_in_executor(pool, cpu, 10_000_000),
        )
```

> [!note]
> - process pool 的 function 和參數必須可以 **pickle**（通常要是 module-level function）。
> - NumPy 等 C extension 在運算時可能釋放 GIL，這種情況 thread 仍有效果。

---
### 4.2 ⚠️ cancel 不會停止 thread

Python 無法強制終止 thread。cancel 只是讓 `await` 端不再等待，**function 仍會跑完**。

```python
def slow():
    time.sleep(1)
    print("[thread] slow() finished anyway")

async def main():
    task = asyncio.create_task(asyncio.to_thread(slow))
    await asyncio.sleep(0.3)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print("[main] task cancelled")
    await asyncio.sleep(1)

asyncio.run(main())
```

輸出：

```
[main] task cancelled
[thread] slow() finished anyway     ← still runs to completion
```

**影響**：timeout（`asyncio.wait_for`）後，背景 thread 仍在呼叫 API、佔用 pool、可能繼續計費。

**解法**：讓 function 自己定期檢查停止旗標（cooperative cancellation）。

```python
import threading

def process_batches(batches, stop: threading.Event):
    for batch in batches:
        if stop.is_set():
            return "stopped early"
        handle(batch)                 # each step should be short
    return "done"

async def main():
    stop = threading.Event()
    try:
        await asyncio.wait_for(
            asyncio.to_thread(process_batches, batches, stop), timeout=5
        )
    except TimeoutError:              # asyncio.TimeoutError before 3.11
        stop.set()                    # ask the thread to stop
```

另一個做法：盡量給底層 blocking call 設 timeout（例如 `requests.get(url, timeout=10)`），避免 thread 無限期卡住。

---
### 4.3 ⚠️ thread safety

worker thread 和 event loop 是**不同的 thread**，存取共享狀態時可能出現 race condition。

| 規則 | 說明 |
|---|---|
| 共享可變狀態要加鎖 | 使用 `threading.Lock`（不是 `asyncio.Lock`） |
| 不共用非 thread-safe 物件 | 例如 sync DB connection / session，每個 thread 各用一個 |
| 不要在 worker thread 呼叫 asyncio API | 要回到 loop 請用 `loop.call_soon_threadsafe()` 或 `asyncio.run_coroutine_threadsafe()` |

```python
import threading

lock = threading.Lock()
counter = 0

def increment():
    global counter
    with lock:            # threading.Lock, not asyncio.Lock
        counter += 1
```

---
### 4.4 ⚠️ thread pool 有上限

default pool 只有 `min(32, cpu_count + 4)` 個 worker，超過的任務會**排隊**。

```python
# 100 blocking calls of 1s each
await asyncio.gather(*(asyncio.to_thread(blocking_io, 1) for _ in range(100)))
# total ≈ ceil(100 / max_workers) seconds
# e.g. 8 cores → 12 workers → ~9s
```

解法一：換掉 default executor（影響之後所有 `to_thread`）。

```python
from concurrent.futures import ThreadPoolExecutor

async def main():
    loop = asyncio.get_running_loop()
    loop.set_default_executor(ThreadPoolExecutor(max_workers=100))
    # the same 100 calls now take ~1s
```

解法二：用 `asyncio.Semaphore` 主動限流，避免同時打爆下游服務（例如 API rate limit）。

```python
sem = asyncio.Semaphore(10)

async def limited(n):
    async with sem:
        return await asyncio.to_thread(blocking_io, n)
```

> [!warning]
> worker 不是越多越好：每條 thread 都佔記憶體，也可能超過下游的連線上限或 rate limit。

---

## 5. 常見 Bug

### 5.1 先呼叫 function 再傳進去

```python
# BUG: blocking_io(1) runs in the event loop thread (blocking!),
# then its return value (a str) is passed as func -> TypeError
await asyncio.to_thread(blocking_io(1))

# FIX: pass the function and its args separately
await asyncio.to_thread(blocking_io, 1)
```

> [!warning] 兩個後果
> 1. `blocking_io(1)` 在 **event loop thread** 上執行，loop 照樣被卡住。
> 2. 拋出 `TypeError: 'str' object is not callable`。

和 [[asyncio.gather]] 的「先 `await` 再傳入」屬於同一類錯誤：**傳進去的應該是「待執行的東西」，而不是結果**。

---
### 5.2 傳入 async function

```python
async def fetch():
    ...

# BUG: returns a coroutine object instead of running it
result = await asyncio.to_thread(fetch)
print(result)   # <coroutine object fetch at 0x...>
# RuntimeWarning: coroutine 'fetch' was never awaited
```

async function 直接 `await fetch()` 即可，不需要 `to_thread`。

---
### 5.3 忘記 `await`

```python
asyncio.to_thread(blocking_io, 1)   # BUG: nothing runs
```

`to_thread` 本身是 coroutine function，沒有 `await`（或 `create_task`）就不會執行，並出現 `RuntimeWarning: coroutine ... was never awaited`。

---

## 6. 怎麼選

```mermaid
flowchart TD
    Q{"要在 async 程式中<br/>執行什麼？"}
    Q -->|"I/O，有 async library"| A["直接 await async library"]
    Q -->|"I/O，只有 sync 版本"| B["asyncio.to_thread"]
    Q -->|"CPU-bound 計算"| C["run_in_executor +<br/>ProcessPoolExecutor"]
    B --> D{"數量很多？"}
    D -->|"是"| E["自訂 executor /<br/>Semaphore 限流"]
    D -->|"否"| F["直接用 default pool"]
```

- 有 async library 就直接 `await`，`to_thread` 是沒有 async 版本時的替代。
- CPU-bound 不要用 `to_thread`，要用 process pool。

---

## 7. 實務：FastAPI

| endpoint 寫法 | 行為 |
|---|---|
| `def endpoint()` | FastAPI 自動丟到 threadpool 執行，可以直接寫 blocking code |
| `async def endpoint()` | 在 event loop 上執行，**裡面的 blocking call 必須用 `to_thread`** |

```python
from fastapi import FastAPI
import requests

app = FastAPI()

@app.get("/data")
async def get_data():
    # sync SDK inside an async endpoint -> offload it
    resp = await asyncio.to_thread(requests.get, "https://example.com", timeout=10)
    return {"status": resp.status_code}
```

> [!note]
> FastAPI / Starlette 也提供 `starlette.concurrency.run_in_threadpool`，作用類似，使用的是 AnyIO 的 thread pool（預設上限 40）。

---

## Self-Test
1. 為什麼在 coroutine 裡直接呼叫 `requests.get()` 是錯的？
2. `to_thread(blocking_io(1))` 會發生什麼事？
3. `to_thread` 和 `run_in_executor` 的主要差異有哪些？
4. 有 GIL 的情況下，為什麼 `to_thread` 對 blocking I/O 仍然有效？
5. 用 `to_thread` 跑兩個純 Python 計算，會變快嗎？應該怎麼做？
6. `wait_for` timeout 後，worker thread 裡的 function 會停止嗎？如何讓它提早結束？
7. 同時丟 100 個各需 1 秒的 blocking call 給 `to_thread`，為什麼可能遠超過 1 秒？如何改善？
8. 在 worker thread 裡想保護共享變數，應該用 `threading.Lock` 還是 `asyncio.Lock`？
9. FastAPI 的 `def` 和 `async def` endpoint，哪一種需要自己處理 blocking call？

<details>
<summary>答案</summary>

1. `requests.get()` 是 blocking call，不會讓出控制權，整個 event loop 會被卡住。
2. `blocking_io(1)` 先在 event loop thread 上執行（卡住 loop），然後回傳的 `str` 被當成 function 傳入，拋出 `TypeError: 'str' object is not callable`。
3. `to_thread` 可直接傳 `kwargs`、會複製 `contextvars`，但只能用 default executor；`run_in_executor` 可指定 executor（包括 process pool）。
4. blocking I/O 在等待時會釋放 GIL，多條 thread 的等待時間可以重疊。
5. 不會；純 Python 計算不釋放 GIL。改用 `run_in_executor` + `ProcessPoolExecutor`。
6. 不會停止。可傳入 `threading.Event`，讓 function 定期檢查並自行結束；也可為底層 blocking call 設 timeout。
7. default pool 只有 `min(32, cpu_count + 4)` 個 worker，其餘任務排隊。可用 `set_default_executor` 加大 pool，並視下游限制用 `Semaphore` 限流。
8. `threading.Lock`；`asyncio.Lock` 不是 thread-safe，只適用於同一個 event loop 內的 coroutine。
9. `async def`；`def` endpoint 會被 FastAPI 自動丟到 threadpool 執行。

</details>