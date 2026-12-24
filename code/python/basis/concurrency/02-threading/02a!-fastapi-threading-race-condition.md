---
title: FastAPI 中的 thread 與 race condition
aliases: [FastAPI threadpool, threading.Lock vs asyncio.Lock, def vs async def endpoint]
tags: [python, fastapi, concurrency, threading, asyncio]
created: 2026-09-17
related: ["[[asyncio.to_thread]]", "[[Python asyncio]]", "[[Event Loop vs asyncio]]"]
---

# FastAPI 中的 thread 與 race condition

## TL;DR
- endpoint 寫成 **`def`** → FastAPI 自動丟到 **threadpool**，多條 thread 並發執行；**不需要自己寫任何 threading code**。
- endpoint 寫成 **`async def`** → 在 event loop 的 **main thread** 上執行。
- 有沒有 race condition，取決於是否**共用可變狀態**，不是取決於有幾條 thread。
- 鎖要選對：**thread 競爭 → `threading.Lock`**；**coroutine 競爭 → `asyncio.Lock`**。
- 多 worker process 時，module-level 變數和 lock **各 process 一份**，跨 process 無效。

---
## 0. Eventloop 的分流
同一個 process 內的所有 `async def` request 都跑在**同一個 event loop** 上。

![100 個 async def 的 POST 進入同一個 uvicorn process：單一 event loop 一次只跑一個 task，Task 2 正在執行，Task 1 在等 DB，Task 98 在等 LLM](images/uvicorn-event-loop.png)
- 100 個 request 進來，會變成 100 個 Task 排在同一個 loop 上。
- 任何時刻只有一個 Task 在執行 Python code，其餘的都停在自己的 `await` 處等待外部回應。因為等待不佔 CPU，這 100 段等待完全重疊，所以總耗時接近最慢的那一個，而不是累加。

**每條連線的完整路徑**

```
Client → kernel 分配連線 → 某個 worker process → 該 process 的唯一 event loop → Task
```

同一個 process 內只有一個 loop，所以「進哪個 loop」等同於「進哪個 process」。

**兩個推論**

- **`async def` 不會產生新的 thread**：`100 個並發 request 仍然只有一條 main thread`，不會有 100 條。
- **一個慢的同步操作會拖累全部**：如果某個 Task 在 loop 上做 blocking 的事，其他 99 個 Task 都要等它做完。這就是 `to_thread` 存在的理由。

多開 worker process 的話，就是這張圖複製 N 份，每份各有自己的 loop 和 task 集合，互不相干。

---
## 1. 範例 function

```python
import threading
import time

balance = 0
lock = threading.Lock()

def deposit_safe():
    global balance
    with lock:                  # acquire; released automatically on exit
        current = balance
        time.sleep(0.001)       # simulate slow work
        balance = current + 1
```

---
### 1.1 沒有 lock 會怎樣：lost update

```python
def deposit_unsafe():
    global balance
    current = balance
    time.sleep(0.001)
    balance = current + 1
```

```
時間   thread-1                thread-2                balance
t0     current = balance (0)                              0
t1                             current = balance (0)      0
t2     sleep...                sleep...                   0
t3     balance = 0 + 1                                    1
t4                             balance = 0 + 1            1   ← 少算一次
```

實測（100 條 thread 各加 1）：

```
unsafe balance: 6          ← 幾乎全部互相覆蓋
safe balance: 100
```

> [!note] 為什麼 `balance += 1` 不是 atomic
> 它其實是三步：**讀取 → 加一 → 寫回**。
> OS 可能在任何一步之間切換 thread（preemptive），所以需要 `Lock` 把三步綁成一個不可分割的區段。

---

## 2. 什麼時候會有多條 thread 進入這個 function

```mermaid
flowchart TD
    R["Incoming requests"] --> Q{"endpoint 型態？"}
    Q -->|"def"| TP["anyio threadpool<br/>（預設上限 40）"]
    Q -->|"async def"| EL["Event loop<br/>main thread"]
    EL -->|"await to_thread(...)"| EX["ThreadPoolExecutor<br/>worker threads"]
    TP --> F["deposit_safe()"]
    EX --> F
    EL -->|"純 async，無 to_thread"| F2["函式在 main thread 執行<br/>（只有一條 thread）"]
```

- 會有多條 thread 同時進入的是兩條路：`def` endpoint，和 `async def` 裡的 `to_thread`。
- 純 `async def` 只有 main thread 在執行，不會有 thread 層級的競爭。

---
### 情境 A：`def` endpoint（最常見）

```python
@app.post("/deposit")
def deposit():                       # sync endpoint -> runs in threadpool
    deposit_safe()
    return {"balance": balance}
```

- FastAPI 把 sync endpoint 丟到 **anyio threadpool**（預設上限 40 條 thread）。
- 同時進來 20 個 request → 最多 20 條 thread **同時執行** `deposit_safe()`。

> [!warning] 觸發門檻很低
> 只差 `def` / `async def` 一個字，而且只要**同時有兩個以上 request** 就會發生。
> 正式環境中，多使用者、前端平行請求、health check、retry 都可能撞在一起。

---
### 情境 B：`async def` + `to_thread`

```python
@app.post("/deposit")
async def deposit():
    await asyncio.to_thread(deposit_safe)    # runs in a pool worker thread
    return {"balance": balance}
```

endpoint 本身在 main thread，但 `deposit_safe` 被丟到 `ThreadPoolExecutor` 的 worker（見 [[asyncio.to_thread]]）。同時 10 個 request → 最多 10 條 worker thread 進入。

---
### 情境 C：sync BackgroundTask

```python
from fastapi import BackgroundTasks

@app.post("/deposit")
async def deposit(bg: BackgroundTasks):
    bg.add_task(deposit_safe)        # sync task -> also runs in threadpool
    return {"queued": True}
```

---
### 情境 D：sync dependency 與 sync generator

容易被忽略，但同樣走 threadpool：

```python
def get_config():                    # sync dependency -> threadpool
    ...

@app.get("/report")
def report():
    return StreamingResponse(sync_generator())   # sync generator -> threadpool
```

---
### 情境 E：純 `async def`（不會有多條 thread，但仍有 race）

```python
@app.post("/deposit")
async def deposit():
    global balance
    current = balance
    await asyncio.sleep(0.001)       # ← yields control here
    balance = current + 1            # another request may have updated it
```

> [!warning] 只有一條 thread，不代表安全
> `await` 會讓出控制權，另一個 request 可能在這個空檔讀到舊的 `balance`。
> 這裡要用 **`asyncio.Lock`**，`threading.Lock` 在此無效（而且會卡住整個 event loop）。

```python
lock = asyncio.Lock()

async def deposit():
    global balance
    async with lock:
        current = balance
        await asyncio.sleep(0.001)
        balance = current + 1
```

---
## 2b.  ⭐ 當sync function 在Async Endpoint 
- sync function 在 event loop 上執行時，event loop 在那段時間內完全不能做別的事。

---
## 3. 該用哪一種 lock

| 情況 | 競爭來源 | 用哪種 lock |
|---|---|---|
| `def` endpoint | 多條 worker thread | `threading.Lock` |
| `async def` + `to_thread` | 多條 worker thread | `threading.Lock` |
| 純 `async def` | 同一條 thread 在 `await` 處交錯 | `asyncio.Lock` |
| 兩者混用 | 兩種都有 | 兩個 lock，或把狀態移出程式 |

> [!tip] 判斷方式
> 看競爭發生在**哪一層**：
> - 被 OS 隨時切換 → thread 層 → `threading.Lock`
> - 在 `await` 處交錯 → coroutine 層 → `asyncio.Lock`

---

## 4. 什麼情況才真的有風險

多條 thread 執行同一個 function **本身沒有問題**，前提是它們讀寫**同一份資料**。

| 情況 | 有沒有 race |
|---|---|
| 只讀寫 local 變數、參數 | ❌ 安全，每條 thread 各有自己的 stack |
| 呼叫 DB、Redis、外部 API | ❌ 相對安全，狀態在外部，由對方處理並發 |
| 讀寫 module-level 的 `dict`、`list`、counter | ✅ 有風險 |
| 共用非 thread-safe 物件（sync DB session、某些 client） | ✅ 有風險 |

絕大多數 endpoint 屬於前兩類，所以平常不加 lock 也相安無事。

---
### 4.1 實務踩雷點一：in-memory cache

```python
cache = {}

@app.get("/data/{key}")
def get_data(key: str):
    if key not in cache:              # two threads can both see "not in"
        cache[key] = expensive_call() # computed twice
    return cache[key]
```

---
### 4.2 實務踩雷點二：共用 DB session

```python
session = SessionLocal()              # BUG: shared across threads

@app.get("/users")
def list_users():
    return session.query(User).all()  # session is not thread-safe
```

> [!note] 這裡的解法不是加 lock
> 正確做法是**每個 request 各開一個 session**（用 dependency 管理）。
> 加 lock 只會把並發打回序列執行，效能全失。

---

## 5. 最大的陷阱：多 worker process

```bash
uvicorn app:app --workers 4
```

`balance` 和 `lock` 都是 module-level 變數，**4 個 process 各有一份**。

```mermaid
flowchart TB
    LB["Requests"] --> P1["Process 1<br/>balance=25 / lock"]
    LB --> P2["Process 2<br/>balance=23 / lock"]
    LB --> P3["Process 3<br/>balance=26 / lock"]
    LB --> P4["Process 4<br/>balance=26 / lock"]
    P1 -.->|"記憶體隔離，lock 互不影響"| P2
```

- lock 只鎖得住**自己 process 內**的 thread。
- 每個 process 的 counter 各自累加，總數永遠對不上。
- 所以 **in-memory counter 在正式環境幾乎都是錯的**。

---
### 5.1 跨 request 的共享狀態應該放外部

| 方案 | 說明 |
|---|---|
| Redis | `INCR` 本身就是 atomic；分散式鎖可用 `SET NX` |
| 資料庫 | transaction、`SELECT ... FOR UPDATE`、或直接用 SQL 累加 |

`threading.Lock` 的適用範圍很窄：**單一 process 內、多條 thread 共用的記憶體狀態**，例如 in-process cache、連線池的內部計數器。**跨 request 的業務資料不屬於這一類。**

---

## 6. 決策流程

```mermaid
flowchart TD
    A{"有共用可變狀態嗎？"} -->|"沒有"| OK["不需要 lock"]
    A -->|"有"| B{"能不共用嗎？"}
    B -->|"可以"| C["每個 request 各建一份<br/>（dependency / local 變數）"]
    B -->|"不行"| D{"要跨 process 嗎？"}
    D -->|"要"| E["移到 Redis / DB"]
    D -->|"不用"| F{"競爭發生在哪一層？"}
    F -->|thread| G["threading.Lock"]
    F -->|coroutine| H["asyncio.Lock"]
```

- 先試著不要共用，能避開就不需要 lock。
- 跨 process 時 `threading.Lock` 和 `asyncio.Lock` 都沒有用，要移到 Redis 或 DB。

---

## Self-Test
1. 什麼都不寫，只把 endpoint 從 `async def` 改成 `def`，會有什麼改變？
2. `balance += 1` 為什麼不是 atomic？
3. 純 `async def` 只有一條 thread，為什麼仍可能有 race condition？該用哪種 lock？
4. 哪些 FastAPI 元件會被丟到 threadpool 執行？
5. 多條 thread 執行同一個 function，一定有問題嗎？判斷關鍵是什麼？
6. 共用一個 sync DB session 出問題，為什麼加 lock 不是好解法？
7. `uvicorn --workers 4` 時，module-level 的 `threading.Lock` 有什麼限制？
8. 需要跨 request 的計數器，應該怎麼做？

<details>
<summary>答案</summary>

1. FastAPI 會把它丟到 anyio threadpool，多個並發 request 會在不同 worker thread 上同時執行。
2. 它是「讀取 → 加一 → 寫回」三步，OS 可能在中間切換 thread，造成 lost update。
3. `await` 會讓出控制權，另一個 request 可能在空檔讀到舊值；要用 `asyncio.Lock`。
4. `def` endpoint、sync dependency、sync BackgroundTask、sync generator 的 `StreamingResponse`。
5. 不一定；關鍵是有沒有讀寫共用的可變狀態。只用 local 變數或只打外部服務通常安全。
6. session 本來就應該 per-request 建立；加 lock 會讓所有 request 序列化，效能全失。
7. 只鎖得住自己 process 內的 thread；4 個 process 各有一份 lock 和變數，互相看不見。
8. 放到外部儲存，例如 Redis `INCR` 或資料庫 transaction。

</details>
