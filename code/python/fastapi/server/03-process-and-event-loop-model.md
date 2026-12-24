---
title: Uvicorn Process and Event Loop Model
aliases: [uvicorn workers, event loop per worker, AnyIO thread pool, different event loop]
tags: [python, fastapi, uvicorn, asyncio, concurrency]
created: 2026-09-18
related: ["[[Uvicorn and ASGI]]", "[[Running Uvicorn]]", "[[Event Loop 架構（Async + Sync）]]", "[[Calling Async from Sync]]", "[[Process Pool and Workers]]"]
---

# Uvicorn Process and Event Loop Model

> 查證日期：2026-09-18（uvicorn 0.53.0、FastAPI 0.141.1、Starlette 1.6.0、AnyIO 4.15.1、Python 3.14.4）
> 本篇的輸出都來自實測：用一個 endpoint 回傳 `os.getpid()`、`threading.current_thread().name`，以及 `asyncio.get_running_loop()` 的型別和 id。

---
## TL;DR
- **一個 worker process = 一個 event loop**，跑在該 process 的 main thread 上。
- `--workers 4` → 4 個 process → **4 個 event loop**，各自獨立，**不共享 memory**。
- 同一個 worker 內：
  - `async def` endpoint → 在 **event loop thread**（`MainThread`）上跑
  - `def` endpoint → 丟到 **AnyIO thread pool**（預設上限 **40** 條），那些 thread **沒有 event loop**
- 常見錯誤：在 `def` endpoint 裡 `asyncio.run()` → 會建立**另一個臨時 loop**；使用 lifespan 建立的 async 物件時會出現 `... is bound to a different event loop`。

---

## 1. 全貌

```mermaid
flowchart TB
    C["Clients"] --> SOCK["共用的 listening socket :8000"]
    P["uvicorn parent process<br/>（不處理 request，只管理 worker）"]
    subgraph W1["Worker process 1（pid 36721）"]
        direction TB
        L1["MainThread：event loop<br/>跑所有 async def"]
        T1["AnyIO worker threads（≤40）<br/>跑 def endpoint / def dependency"]
        L1 <-->|"交付 / 回傳結果"| T1
    end
    subgraph W2["Worker process 2（pid 36722）"]
        direction TB
        L2["MainThread：event loop"]
        T2["AnyIO worker threads（≤40）"]
        L2 <--> T2
    end
    P -.->|"spawn / 監控 / 重啟"| W1 & W2
    SOCK --> W1 & W2
```

- 每個 worker process 各有自己的 event loop 和 thread pool，彼此不共用記憶體。
- 共用的只有 listening socket；parent process 不處理 request。

| 層 | 數量 | 負責 |
|---|---|---|
| parent process | 1 | 啟動、監控、重啟 worker；**不跑你的 app** |
| worker process | `--workers` 個 | 各自完整跑一份 app（parallelism） |
| event loop | 每個 worker 1 個 | 所有 `async def`（concurrency） |
| thread pool | 每個 worker 1 個 | `def` endpoint、`def` dependency、`run_in_threadpool` |

---

## 2. 實測：一個 worker 內

```python
def info():
    try:
        loop = asyncio.get_running_loop()
        l = f"{type(loop).__module__}.{type(loop).__name__}#{id(loop)}"
    except RuntimeError:
        l = "NO RUNNING LOOP"
    return {"pid": os.getpid(), "thread": threading.current_thread().name, "loop": l}

@app.get("/async")
async def a():
    return info()

@app.get("/sync")
def s():
    return info()
```

```
/async → {"pid":36628, "thread":"MainThread",          "loop":"uvloop.Loop#1065929664"}
/sync  → {"pid":36628, "thread":"AnyIO worker thread", "loop":"NO RUNNING LOOP"}
```

- 同一個 pid：同一個 process。
- `async def` 在 `MainThread`，loop 是 **uvloop**（因為裝了 `uvicorn[standard]`）。
- `def` 在 AnyIO 的 worker thread，**這條 thread 上沒有 event loop**。

```python
import anyio.to_thread
anyio.to_thread.current_default_thread_limiter().total_tokens   # 40
```

→ 同時最多 **40 個** `def` endpoint 在跑，第 41 個會排隊。這就是為什麼大量 blocking 的 `def` endpoint 會出現「明明 CPU 很閒，request 卻在排隊」的現象。

---

## 3. 實測：`--workers 2`

```
INFO:     Started parent process [36718]
INFO:     Started server process [36721]
[lifespan startup] pid=36721 loop=136712712814640
INFO:     Started server process [36722]
[lifespan startup] pid=36722 loop=136030389006384
```

連打 6 次 `/async`：

```
1 × {"pid":36721, "thread":"MainThread", "loop":"uvloop.Loop#136712712814640"}
5 × {"pid":36722, "thread":"MainThread", "loop":"uvloop.Loop#136030389006384"}
```

觀察：
1. **兩個 pid、兩個不同的 loop**：每個 worker 各有自己的 event loop。
2. **lifespan startup 跑了兩次**：每個 worker 各載入一次（model、connection pool 都會各建立一份）。
3. **分配不平均（1 : 5）**：worker 共用同一個 listening socket，由 OS 決定哪個 worker 接下連線，**不是 round-robin**。

---
### 每個 worker 各一份的東西

| 東西 | 後果 | 對策 |
|---|---|---|
| module 層級的 dict / cache | 各 worker 的內容不同 | 放 Redis 等外部儲存 |
| singleton | 各 worker 各一個 | 設計成 stateless，見 [singleton-race-conditions.md](../patterns/singleton-race-conditions.md) |
| rate limiter 計數器 | 實際上限變成 N 倍 | 用 Redis 做集中計數 |
| lifespan 載入的 model | memory × N | 評估 memory，或改成獨立的 model service |
| DB connection pool | 總連線數 = pool size × N | 設定 pool size 時要乘上 worker 數 |

---

## 4. 常見錯誤：以為整個 app 只有一個 loop

### 4.1 在 `def` endpoint 裡 `asyncio.run()`

```python
@asynccontextmanager
async def lifespan(app):
    state["queue"] = asyncio.Queue()
    state["waiter"] = asyncio.create_task(state["queue"].get())  # binds the queue to the main loop
    yield

@app.get("/bad")
def bad():                                         # runs in an AnyIO worker thread
    asyncio.run(asyncio.wait_for(state["queue"].get(), 0.1))   # a NEW, temporary loop
```

```
RuntimeError: <Queue at 0x72f0acc71450 maxsize=0 _getters[1]> is bound to a different event loop
```

- `def` endpoint 所在的 thread 沒有 loop，所以 `asyncio.run()` **不會報錯，而是另外建立一個臨時 loop**。
- lifespan 裡建立的 async 物件（`asyncio.Queue`、`Lock`、async DB engine、`httpx.AsyncClient`…）綁定的是**主 loop**，拿到臨時 loop 上用就會出錯。
- 就算沒出錯，每個 request 建立和銷毀一個 loop 也很浪費。

**正確做法：**

```python
# Option 1 (best): make the endpoint async
@app.get("/good")
async def good():
    return await fetch()

# Option 2: stay sync, but run the coroutine on the MAIN loop
import anyio.from_thread

@app.get("/good-sync")
def good_sync():
    return anyio.from_thread.run(fetch)     # executes on MainThread's loop
```

實測 `anyio.from_thread.run` 內部的 coroutine 回報的是 `"thread":"MainThread"`，loop 的 id 和 `/async` 相同，也就是回到了主 loop。

---
### 4.2 在 `async def` endpoint 裡 `asyncio.run()`

```
RuntimeError: asyncio.run() cannot be called from a running event loop
```

`async def` 已經在主 loop 上執行，直接 `await` 就好。

---
### 4.3 測試時的 loop 不同

```python
with TestClient(app) as client:
    client.get("/async").json()
# {'thread': 'asyncio-portal-...', 'loop': 'asyncio.unix_events._UnixSelectorEventLoop#...'}
```

`TestClient` 會**另開一條 portal thread**，用自己的 asyncio loop 跑 app（不是 uvloop，也不在 `MainThread`）。在 test 裡先建立 async 物件再傳進 app，同樣可能出現 different loop 的錯誤。需要在同一個 loop 上測試時，改用 `httpx.AsyncClient` 搭配 `ASGITransport`。

---

## 5. 選擇 `async def` 還是 `def`

```mermaid
flowchart TD
    Q{"endpoint 裡做什麼？"}
    Q -->|"await 非同步 library<br/>（httpx.AsyncClient、asyncpg、async SQLAlchemy）"| A["async def"]
    Q -->|"呼叫 blocking library<br/>（requests、同步 SQLAlchemy、boto3）"| S["def<br/>（自動丟到 thread pool）"]
    Q -->|"async def 裡需要呼叫少量 blocking code"| T["async def + await asyncio.to_thread(...)"]
    Q -->|"大量 CPU 計算"| P["async def + run_in_executor(process_pool)"]
```

- 判斷依據是 endpoint 裡呼叫的 library：非同步的用 `async def`，blocking 的用 `def`。
- 兩種混用時，留在 `async def`，把 blocking 的部分丟給 `to_thread`。

> [!danger] 最糟的組合
> 在 `async def` 裡直接呼叫 blocking code（`requests.get`、`time.sleep`）→ 卡住該 worker 唯一的 event loop，**這個 worker 上所有的 request 都會停住**。

---

## 延伸閱讀

- event loop、thread pool 的底層原理：[02!-event-loop-architecture.md](../../basis/concurrency/05-event-loop-meets-threads/02!-event-loop-architecture.md)
- sync ↔ async 的橋接方式：[03-calling-async-from-sync.md](../../basis/concurrency/05-event-loop-meets-threads/03-calling-async-from-sync.md)
- process pool 與 worker 的擴展：[02-process-pool-and-workers.md](../../basis/concurrency/06-scaling-and-ecosystem/02-process-pool-and-workers.md)

---

## Self-Test
1. `uvicorn --workers 4` 下，總共有幾個 process？幾個 event loop？
2. `def` endpoint 跑在哪條 thread？那條 thread 上有 event loop 嗎？
3. 同一個 worker 內，同時最多能跑幾個 `def` endpoint？
4. 在 `def` endpoint 裡 `asyncio.run()` 使用 lifespan 建立的 `httpx.AsyncClient`，為什麼可能出錯？該怎麼改？
5. `--workers 4` 時，module 層級的 in-memory cache 有幾份？lifespan startup 會跑幾次？
6. 用 `TestClient` 測試時，app 跑在哪個 loop 上？

<details>
<summary>答案</summary>

1. 5 個 process（1 個 parent + 4 個 worker）；4 個 event loop（parent 不跑 app）。
2. AnyIO 的 worker thread；沒有 event loop。
3. 40 個（AnyIO 預設的 thread limiter），超過的排隊。
4. `asyncio.run()` 在 worker thread 上建立了另一個臨時 loop，而 client 綁定的是主 loop。改成 `async def` 直接 `await`，或用 `anyio.from_thread.run()` 回到主 loop 執行。
5. 4 份；跑 4 次。
6. `TestClient` 另開的 portal thread 上的 asyncio loop，不是正式環境的主 loop。

</details>
