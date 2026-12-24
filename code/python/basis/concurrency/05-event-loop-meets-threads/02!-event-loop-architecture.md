---
title: Event Loop 架構（Async + Sync）
aliases: [event loop architecture, AnyIO thread pool]
tags: [python, asyncio, threading, event-loop]
created: 2026-08-03
related: ["[[01-to-thread]]", "[[03-calling-async-from-sync]]"]
---

# Event Loop 架構（Async + Sync）

## Event Loop（單一 thread）

Event loop 是所有非同步程式（FastAPI、LangGraph 應用）的核心引擎。

本質上它就是一個由 Python 管理的 `while True` 無限迴圈，不斷地：
- 檢查有沒有事情要做
- 執行它
- 在 task 等待外部事件（網路、資料庫）時協調暫停

它在**啟動 server 的那一刻**就開始跑，直到 server 關閉為止。

---
### 一次 loop tick 的四個步驟

```mermaid
graph TD
    A["1. Fetch Next Task<br/>從 Ready Queue 取出一個 task"] --> B["2. Execute Code<br/>一路跑到碰上 await 為止"]
    B --> C["3. Pivot & Archive<br/>把 task 移到 Waiting Pool<br/>立刻釋放 CPU thread"]
    C --> D["4. Check OS Signals<br/>把已被喚醒的 task 從 Pool<br/>搬回 Ready Queue"]
    D --> A
```

重點在第 3 步：碰到 `await` 就把 task 丟去 Waiting Pool，thread **馬上**空出來，而不是卡在那裡等。

---
### 處理 request 的流程

當 client 打到你的 endpoint：

1. Event loop 偵測到新的 incoming socket connection
2. 把 FastAPI route handler 和 LangGraph workflow 包成一個 asynchronous task object
3. 把該 task 丟進 **Ready Queue**，下一個 loop tick 就開始處理

---
## 每個 process 只有 ONE Main Event Loop Thread

預設情況下，**一個 application process 剛好只有 1 條 main event loop thread**。

用 Uvicorn 啟動 FastAPI 時，它開一個 process、在該 process 的 main thread 上建立**唯一一個** event loop，所有 async endpoint 都走這條 thread。

---
### 三個使用者同時打 LLM API 的樣子

```mermaid
graph TD
    subgraph LOOP["THE EVENT LOOP（Main Thread）"]
        E["Loop Engine（Executing）"]
    end

    E --> A["Alice's Task<br/>State: Node 1"]
    E --> B["Bob's Task<br/>State: Node 1"]
    E --> C["Charlie's Task<br/>State: Node 1"]

    A -- "await llm.ainvoke()" --> K
    B -- "await llm.ainvoke()" --> K
    C -- "await llm.ainvoke()" --> K

    subgraph K["OS KERNEL WATCHLIST（Waiting）"]
        K1["Socket #1: Alice"]
        K2["Socket #2: Bob"]
        K3["Socket #3: Charlie"]
    end

    K -- "HTTP Pipe Open" --> X["External Gemini API"]
```

三個 task 全部掛在 OS kernel 的 watchlist 上，loop thread 本身是空的。等待這件事是 **OS kernel 在做**，不是 Python thread 在做。

---
### 時間軸：loop 實際上怎麼在三個人之間穿插

```mermaid
sequenceDiagram
    autonumber
    participant L as Event Loop（Main Thread）
    participant K as OS Kernel
    participant API as Gemini API

    Note over L: 000ms — Alice 連進來
    L->>K: 跑 Alice 的 graph node，碰到 await，註冊 socket → PAUSE Alice
    Note over L: 005ms — Bob 連進來（不等 Alice！）
    L->>K: 跑 Bob 的 node，碰到 await，註冊 socket → PAUSE Bob
    Note over L: 010ms — Charlie 連進來
    L->>K: 跑 Charlie 的 node，碰到 await，註冊 socket → PAUSE Charlie
    Note over L: 015ms — Loop 進入 idle / micro-sleep<br/>三個人都停在 Waiting Pool，thread 吃 0% CPU
    K-->>API: 三條 HTTP pipe 保持開啟
    API-->>K: 200ms — Alice 第一個 token 到了
    K-->>L: 喚醒 Alice 的 task
    L->>L: 處理 on_chat_model_stream chunk，把 token 推給 Alice → 再度 PAUSE
    API-->>K: 205ms — Bob 第一個 token 到了
    K-->>L: 喚醒 Bob 的 task
    L->>L: 處理並 stream 給 Bob → 再度 PAUSE
    API-->>K: 210ms — Charlie 第一個 token 到了
    K-->>L: 喚醒 Charlie 的 task
    L->>L: 處理並 stream 給 Charlie → 再度 PAUSE
    Note over L,API: …每個 token chunk 都重複這種閃電式輪替…
    API-->>L: 2000ms — Alice 的 LLM 生成完畢
    L->>L: 執行 Alice 最後的 graph node state 更新，關閉 HTTP connection，task 完成
```

- 三個人都是連進來就註冊、馬上 PAUSE，所以 Bob 不用等 Alice 的 2 秒生成完。
- Loop thread 只在 token 到的那一瞬間工作，其他時間都在等 kernel 叫醒。

---
## 隱藏的 Thread Pool（ThreadPoolExecutor）

單 thread 的 event loop 完全依賴 **cooperative multitasking（協同式多工）**：task 必須主動用 `await` 交出 thread 控制權。

但有兩類操作沒辦法「協同」：

**1. Blocking I/O — OS 層面就不支援 async 的操作**（例如從硬碟讀檔）

```python
def blocking_io_task():
    # 1. Local File I/O: Reading a large file synchronously
    with open("large_log_file.txt", "r") as f:
        data = f.read()
```

**2. CPU-bound 操作 —** CPU 正在物理性地忙著算，根本沒空停下來去看有沒有網路封包

```python
def cpu_bound_task():
    # Calculating millions of password hashes (Intense CPU work)
    # The CPU core is trapped inside this loop for a few seconds
    counter = 0
    for i in range(10_000_000):
        hashlib.sha256(b"secure_password_string").hexdigest()
        counter += 1

    return f"Processed {counter} heavy calculations"
```

這兩種東西如果直接跑在 main event loop thread 上，**整個 application 會鎖死**。解法是：event loop 維護一個真正的 OS background thread pool，把這些問題 task 委派出去。

---
### Handoff 的完整過程

```mermaid
sequenceDiagram
    participant M as MAIN EVENT LOOP THREAD<br/>（單一 thread）
    participant W as HIDDEN THREAD POOL<br/>Worker Thread 1

    Note over M: User request 抵達<br/>執行 async code（FastAPI routes 等）
    M->>W: 1. await asyncio.to_thread(heavy_task)<br/>「我知道這段會凍住我，我一行都不自己跑」
    Note over W: 2. Worker thread 進入 BLOCKED / Busy<br/>做重運算或 blocking I/O
    Note over M: Main loop 保持 FREE & Unblocked<br/>檢查自己的 Ready Queue，<br/>開始跑排隊中的下一個 task<br/>（追蹤其他 user／stream AI token／處理網路 I/O）
    W-->>M: 3. 運算完成，回傳資料<br/>結果丟進 Ready Queue
    Note over M: 喚醒並接住回傳值<br/>把最終 response 送回 client<br/>（Loop 繼續）
```

注意：worker thread 完成時**不會立刻喚醒 main thread**，只是把結果放進 Ready Queue，等 loop 下一輪自己來拿。

---
## 給同步程式碼用的 Thread Pool

### 內部 Thread Pool（多條 threads）

- **適用對象：** 用一般 `def` 定義的 endpoint（blocking / 同步程式碼），或明確呼叫 `anyio.to_thread.run_sync()` 時
- **機制：** 由 AnyIO / Starlette 管理的 thread pool，預設上限 **40** 條 worker threads（實測 `anyio.to_thread.current_default_thread_limiter().total_tokens == 40`）
- **行為：** Blocking。當 request 打到同步 endpoint，FastAPI 把整個 function 的執行丟到 pool 裡的獨立 worker thread。這樣就把 blocking call 隔離起來，**不會凍住 main async event loop thread**

```python
from fastapi import FastAPI
import asyncio
import time

app = FastAPI()

# ---------------------------------------------------
# 1. RUNS ON THE SINGLE ASYNC EVENT LOOP THREAD
# Non-blocking: Freezes nothing. Thousands of users can hit this concurrently.
# ---------------------------------------------------
@app.get("/async-endpoint")
async def handle_async():
    await asyncio.sleep(1)  # Yields control back to the event loop thread
    return {"status": "success"}


# ---------------------------------------------------
# 2. RUNS ON A THREAD FROM THE THREAD POOL
# Blocking: Consumes 1 thread from the pool until finished, but keeps
# the main event loop free for async requests.
# ---------------------------------------------------
@app.get("/sync-endpoint")
def handle_sync():
    time.sleep(1)  # Blocks only THIS worker thread in the pool
    return {"status": "success"}
```

一句話總結：寫 `async def`，FastAPI 就把它註冊並執行在 event loop 的 main thread 上；寫 `def`，就丟去 thread pool。

---
## 其實有兩個 thread pool：asyncio default executor vs AnyIO

上面兩節提到的 thread pool **不是同一個**。在 FastAPI / uvicorn 的一個 worker process 裡，實際上有兩個互相獨立的 pool：

| | asyncio default executor | AnyIO thread pool |
|---|---|---|
| 誰會用 | `asyncio.to_thread()`、`loop.run_in_executor(None, ...)` | `def` endpoint、`def` dependency、`starlette.concurrency.run_in_threadpool`、`anyio.to_thread.run_sync()` |
| 由誰管理 | event loop（`concurrent.futures.ThreadPoolExecutor`） | AnyIO（capacity limiter 控制同時數量） |
| 上限 | `min(32, cpu_count + 4)` | 40 |
| thread 名稱（實測） | uvloop 下是 `ThreadPoolExecutor-0_N`；純 asyncio loop 下是 `asyncio_N` | `AnyIO worker thread` |
| 建立時機 | 第一次呼叫 `to_thread` 時 | 第一次需要時 |

```mermaid
flowchart TB
    subgraph W["一個 uvicorn worker process"]
        L["MainThread：event loop<br/>跑所有 async def"]
        subgraph A["asyncio default executor（≤ min(32, cpu+4)）"]
            A1["ThreadPoolExecutor-0_0"]
            A2["ThreadPoolExecutor-0_1"]
        end
        subgraph B["AnyIO thread pool（≤ 40）"]
            B1["AnyIO worker thread"]
            B2["AnyIO worker thread"]
        end
        L -->|"await asyncio.to_thread(fn)"| A
        L -->|"def endpoint / run_in_threadpool"| B
    end
```

**兩個 pool 的名額互不共用：**
- `to_thread` 用的是 asyncio 的 pool，不會吃掉 AnyIO 的 40 個名額。
- `def` endpoint 把 AnyIO pool 塞滿時，`to_thread` 仍然有自己的 thread 可用，反過來也一樣。

---
### 不會跨 worker 借 thread

開 `--workers N` 時，**每個 worker 都有自己的一套 event loop 和這兩個 pool**。worker 的 event loop 呼叫 `to_thread` 時，**只會用自己 process 裡的 thread**。

實測（FastAPI 0.141.1、uvicorn 0.53.0、uvloop、`--workers 2`；同時打 100 次呼叫 `to_thread` 的 `async def` endpoint，以及 20 次 `def` endpoint）：

```text
50 × to_thread：loop 在 pid 38608 的 MainThread → fn 跑在 ThreadPoolExecutor-0_N，同一個 pid
50 × to_thread：loop 在 pid 38609 的 MainThread → fn 跑在 ThreadPoolExecutor-0_N，同一個 pid
10 × def：pid 38608 的 AnyIO worker thread
10 × def：pid 38609 的 AnyIO worker thread
```

100 次裡，**跨 pid 的次數是 0**。原因是 thread 屬於 process，而 worker 之間的 memory 互相隔離，worker 1 看不到也用不到 worker 2 的 thread。

---
### 總量估算

```text
blocking 用的 thread 上限 ≈ worker 數 × (40 + min(32, cpu_count + 4))
```

| 注意 | 原因 |
|---|---|
| thread 總數隨 worker 數成倍增加 | 每個 worker 各有一套 pool |
| 對 CPU 密集工作沒幫助 | GIL 是每個 process 一把，同一個 worker 內的 thread 共用它 |
| DB connection 可能被用爆 | 同步 DB driver 在 `def` endpoint 裡，每條 thread 可能各拿一條連線；連線上限要按「worker 數 × 同時在跑的 thread 數」估算 |

---
## 如何撐住大量使用者

正式環境要安全地處理大規模 concurrency，會在 event loop 之上疊好幾層機制：

```mermaid
graph TD
    LB["Load Balancer<br/>AWS ALB / Nginx"]

    subgraph N1["Node / Server 1"]
        W1["Worker 1（Evt Loop）<br/>Process / Core 1"]
        TP["ThreadPool<br/>Background Threads"]
        W2["Worker 2（Evt Loop）<br/>Process / Core 2"]
        W1 -- "sync" --> TP
    end

    subgraph N2["Node / Server 2"]
        W3["Worker 1（Evt Loop）"]
    end

    LB --> N1
    LB --> N2
```

- 三層擴展：load balancer 分到多台機器，每台跑多個 worker process，每個 worker 一個 event loop。
- Sync 的工作另外丟到 thread pool，不佔用 event loop。

---
### A. Multi-Processing（繞開 Python 的 GIL）

因為 Python 有 GIL（Global Interpreter Lock），同一個 process 內的多條 threads 沒辦法在不同 CPU core 上平行執行 Python bytecode。

正式環境用 Uvicorn / Gunicorn 這類 ASGI server 跑**多個 process worker**：

- 8 核心的 server，就跑 8 個 Uvicorn worker process
- 每個 process 擁有自己的 CPU core、Python interpreter、以及專屬的 event loop thread

---
### B. 給同步程式碼的內部 Thread Pool

- 用一般 `def`（沒有 async）定義的 endpoint，FastAPI 會自動把它丟進 **Starlette 內部 thread pool**（預設約 40 條）執行，而不是跑在 main event loop 上
- 這樣 blocking 程式碼就不會把 async event loop 卡死

---
### C. 水平叢集擴展（Horizontal Cluster Scaling）

要服務到數億使用者，就把 application 容器化（Docker / Kubernetes），在 load balancer（AWS ALB、Nginx）後面橫向擴展到數十甚至數百台虛擬機。
