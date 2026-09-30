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

![Alternative Text][1789724456885]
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

### 情境 B：`async def` + `to_thread`

```python
@app.post("/deposit")
async def deposit():
    await asyncio.to_thread(deposit_safe)    # runs in a pool worker thread
    return {"balance": balance}
```

endpoint 本身在 main thread，但 `deposit_safe` 被丟到 `ThreadPoolExecutor` 的 worker（見 [[asyncio.to_thread]]）。同時 10 個 request → 最多 10 條 worker thread 進入。

### 情境 C：sync BackgroundTask

```python
from fastapi import BackgroundTasks

@app.post("/deposit")
async def deposit(bg: BackgroundTasks):
    bg.add_task(deposit_safe)        # sync task -> also runs in threadpool
    return {"queued": True}
```

### 情境 D：sync dependency 與 sync generator

容易被忽略，但同樣走 threadpool：

```python
def get_config():                    # sync dependency -> threadpool
    ...

@app.get("/report")
def report():
    return StreamingResponse(sync_generator())   # sync generator -> threadpool
```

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

### 4.1 實務踩雷點一：in-memory cache

```python
cache = {}

@app.get("/data/{key}")
def get_data(key: str):
    if key not in cache:              # two threads can both see "not in"
        cache[key] = expensive_call() # computed twice
    return cache[key]
```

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
    P1 -.->|記憶體隔離，lock 互不影響| P2
```

- lock 只鎖得住**自己 process 內**的 thread。
- 每個 process 的 counter 各自累加，總數永遠對不上。
- 所以 **in-memory counter 在正式環境幾乎都是錯的**。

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
    A{"有共用可變狀態嗎？"} -->|沒有| OK["不需要 lock"]
    A -->|有| B{"能不共用嗎？"}
    B -->|可以| C["每個 request 各建一份<br/>（dependency / local 變數）"]
    B -->|不行| D{"要跨 process 嗎？"}
    D -->|要| E["移到 Redis / DB"]
    D -->|不用| F{"競爭發生在哪一層？"}
    F -->|thread| G["threading.Lock"]
    F -->|coroutine| H["asyncio.Lock"]
```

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


[1789724456885]:data:image/png;base64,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