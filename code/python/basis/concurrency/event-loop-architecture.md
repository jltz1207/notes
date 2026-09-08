# Event Loop 架構（Async + Sync）

## Event Loop（單一 thread）

Event loop 是所有非同步程式（FastAPI、LangGraph 應用）的核心引擎。

本質上它就是一個由 Python 管理的 `while True` 無限迴圈，不斷地：
- 檢查有沒有事情要做
- 執行它
- 在 task 等待外部事件（網路、資料庫）時協調暫停

它在**啟動 server 的那一刻**就開始跑，直到 server 關閉為止。

### 一次 loop tick 的四個步驟

```mermaid
graph TD
    A["1. Fetch Next Task<br/>從 Ready Queue 取出一個 task"] --> B["2. Execute Code<br/>一路跑到碰上 await 為止"]
    B --> C["3. Pivot &amp; Archive<br/>把 task 移到 Waiting Pool<br/>立刻釋放 CPU thread"]
    C --> D["4. Check OS Signals<br/>把已被喚醒的 task 從 Pool<br/>搬回 Ready Queue"]
    D --> A
```

重點在第 3 步：碰到 `await` 就把 task 丟去 Waiting Pool，thread **馬上**空出來，而不是卡在那裡等。

### 處理 request 的流程

當 client 打到你的 endpoint：

1. Event loop 偵測到新的 incoming socket connection
2. 把 FastAPI route handler 和 LangGraph workflow 包成一個 asynchronous task object
3. 把該 task 丟進 **Ready Queue**，下一個 loop tick 就開始處理

---

## 每個 process 只有 ONE Main Event Loop Thread

預設情況下，**一個 application process 剛好只有 1 條 main event loop thread**。

用 Uvicorn 啟動 FastAPI 時，它開一個 process、在該 process 的 main thread 上建立**唯一一個** event loop，所有 async endpoint 都走這條 thread。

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
- **機制：** 由 AnyIO / Starlette 管理的 thread pool，預設約 40+ 條 worker threads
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

### A. Multi-Processing（繞開 Python 的 GIL）

因為 Python 有 GIL（Global Interpreter Lock），同一個 process 內的多條 threads 沒辦法在不同 CPU core 上平行執行 Python bytecode。

正式環境用 Uvicorn / Gunicorn 這類 ASGI server 跑**多個 process worker**：

- 8 核心的 server，就跑 8 個 Uvicorn worker process
- 每個 process 擁有自己的 CPU core、Python interpreter、以及專屬的 event loop thread

### B. 給同步程式碼的內部 Thread Pool

- 用一般 `def`（沒有 async）定義的 endpoint，FastAPI 會自動把它丟進 **Starlette 內部 thread pool**（預設約 40 條）執行，而不是跑在 main event loop 上
- 這樣 blocking 程式碼就不會把 async event loop 卡死

### C. 水平叢集擴展（Horizontal Cluster Scaling）

要服務到數億使用者，就把 application 容器化（Docker / Kubernetes），在 load balancer（AWS ALB、Nginx）後面橫向擴展到數十甚至數百台虛擬機。
