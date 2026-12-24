---
title: Process Pool and Workers
aliases: [ProcessPoolExecutor, multiprocessing, uvicorn workers, start method]
tags: [python, concurrency, multiprocessing, fastapi]
created: 2026-09-18
related: ["[[GIL]]", "[[ThreadPoolExecutor]]", "[[Event Loop 架構（Async + Sync）]]", "[[Concurrency vs Parallelism]]"]
---

# Process Pool and Workers

## TL;DR
- **CPU-bound 工作要用滿多核心 → 用 process**。每個 process 有自己的 interpreter 和 GIL。
- `ProcessPoolExecutor` 的 API 和 `ThreadPoolExecutor` 相同（`submit`、`map`、`Future`），只是 worker 換成 process。
- 代價：參數和回傳值都要 **pickle** 跨 process 傳送；process 建立成本高；**memory 不共享**。
- 在 asyncio 裡：`await loop.run_in_executor(process_pool, cpu_fn, arg)`，event loop 不會被卡住。
- Web server 層級的 parallelism：`uvicorn --workers N` = N 個 process，**每個 process 各自有一個 event loop**。

---

## 1. `ProcessPoolExecutor`

```python
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

def cpu_task(n):
    return sum(i * i for i in range(n))

if __name__ == "__main__":          # required: child processes re-import this module
    N = 10_000_000
    for name, Exec in (("threads", ThreadPoolExecutor), ("processes", ProcessPoolExecutor)):
        start = time.perf_counter()
        with Exec(max_workers=4) as pool:
            list(pool.map(cpu_task, [N] * 4))
        print(name, round(time.perf_counter() - start, 2))
```

實測（16 核心、Python 3.14，單一任務約 0.5 秒）：

| | 4 個任務總耗時 | 說明 |
|---|---|---|
| threads | ~1.9s | 受 GIL 限制，等於一個接一個 |
| processes | ~0.75s | 4 核心平行；比 0.5s 多出的部分是 process 啟動與 pickle 成本 |

> [!warning] `if __name__ == "__main__":` 不能省
> 在 `spawn` 或 `forkserver` 模式下，子 process 會重新 import 主 module。沒有這個保護的話，子 process 會再建立 pool，形成無限遞迴或報錯。

---

## 2. process 的代價

```mermaid
flowchart LR
    subgraph Main["Main process"]
        A["args"] -->|pickle| P1
        R2["result"]
    end
    P1[/"bytes"/] --> Child
    subgraph Child["Worker process（獨立 memory）"]
        U["unpickle → cpu_task() → pickle"]
    end
    Child -->|bytes| P2[/"bytes"/]
    P2 -->|unpickle| R2
```

- 兩個 process 不共用 memory，所以參數和結果各要 pickle、unpickle 一次。
- 傳的資料越大，這段來回的成本越高。

| 代價 | 影響 | 對策 |
|---|---|---|
| pickle 參數與結果 | 大物件（DataFrame、大 list）傳送很慢 | 只傳必要資料，例如檔案路徑而不是檔案內容 |
| 不能 pickle 的東西 | lambda、local function、開啟中的連線、lock | 用 module 層級的 function；在子 process 內各自建立連線 |
| process 啟動成本 | 每個 process 數十～數百 ms | 重複使用 pool，不要每次都新建 |
| memory 不共享 | 每個 process 各自載入 model、各自有 cache | 注意總 memory 用量 |

```python
with ProcessPoolExecutor() as pool:
    pool.submit(lambda: 1).result()
# Python 3.14: PicklingError: Can't pickle local object <lambda>
# (older versions raise AttributeError with a similar message)
```

---
### start method

| method | 行為 | 預設平台 |
|---|---|---|
| `fork` | 複製父 process 的 memory（快，但和 thread 混用時不安全） | 3.13 以前的 Linux |
| `spawn` | 啟動全新 interpreter，重新 import module（慢，但乾淨） | Windows、macOS |
| `forkserver` | 由一個乾淨的 server process fork 出子 process | 3.14 起的 Linux |

```python
import multiprocessing as mp
print(mp.get_start_method())   # e.g. "forkserver" on Linux with Python 3.14
```

---

## 3. 在 asyncio 中使用

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor

pool = ProcessPoolExecutor(max_workers=4)   # create once, reuse

async def handle(n):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(pool, cpu_task, n)   # loop stays free
```

| 工作 | 工具 |
|---|---|
| blocking I/O | `asyncio.to_thread` |
| CPU-bound | `loop.run_in_executor(process_pool, ...)` |

`to_thread` 只能用 default 的 thread pool，所以 CPU-bound 工作必須改用 `run_in_executor` 並傳入 process pool。見 [[asyncio.to_thread]] <u>Section 3.6</u>。

---

## 4. Web server 層級：uvicorn workers

- 一個 process 永遠只有一條 main thread
```
Process 1 ── main thread ── event loop ── + anyio threadpool
Process 2 ── main thread ── event loop ── + anyio threadpool
Process 3 ── ...
Process 4 ── ...
```

```bash
uvicorn app.main:app --workers 4
```

```mermaid
flowchart TB
    C["Clients"] --> S["Port 8000（由 uvicorn 分派連線）"]
    subgraph W1["Worker process 1"]
        L1["Event loop"] --- TP1["Thread pool<br/>（sync def endpoints）"]
    end
    subgraph W2["Worker process 2"]
        L2["Event loop"] --- TP2["Thread pool"]
    end
    subgraph W3["Worker process 3"]
        L3["Event loop"] --- TP3["Thread pool"]
    end
    subgraph W4["Worker process 4"]
        L4["Event loop"] --- TP4["Thread pool"]
    end
    S --> W1 & W2 & W3 & W4
```

三層並發疊在一起：

| 層級 | 機制 | 處理什麼 |
|---|---|---|
| process（parallelism） | `--workers N` | 用滿多核心，繞過 GIL |
| event loop（concurrency） | 每個 process 一個 | 大量 `async def` 的 I/O 等待 |
| thread pool | 每個 process 一個（FastAPI 的 `def` endpoint 走 AnyIO thread pool，預設上限 40） | sync / blocking 的 endpoint 與 dependency |

> [!warning] worker 之間不共享 memory
> - in-memory cache、singleton、rate limiter 的計數器：**每個 worker 各一份**。
> - 需要共享的狀態 → 放到 Redis、DB 等外部儲存。
> - lifespan 的 startup 會在**每個 worker 各跑一次**（例如各自載入一份 model）。

| 部署方式 | 常見做法 |
|---|---|
| 單機 / VM | `uvicorn --workers N`，N 從 CPU 核心數開始調整 |
| Kubernetes / 容器 | 每個 container 跑 **1 個 worker**，用 replica 數量水平擴展，讓 orchestrator 管理 process |

見 [[Event Loop 架構（Async + Sync）]] 的「如何撐住大量使用者」一節。

uvicorn worker 的實測細節（每個 worker 的 loop、AnyIO thread pool、different loop 錯誤）見 [03-process-and-event-loop-model.md](../../../fastapi/server/03-process-and-event-loop-model.md)。

---

## Self-Test
1. 為什麼 CPU-bound 工作用 `ProcessPoolExecutor` 會變快，用 `ThreadPoolExecutor` 不會？
2. 為什麼 `ProcessPoolExecutor` 不能直接傳 lambda？
3. `if __name__ == "__main__":` 在使用 process pool 時為什麼必要？
4. 在 FastAPI 的 `async def` endpoint 裡要跑一段 2 秒的 CPU 計算，該怎麼做？
5. `uvicorn --workers 4` 下，一個 module 層級的 dict cache 有幾份？
6. 在 Kubernetes 上部署時，為什麼常建議每個 container 只跑 1 個 worker？

<details>
<summary>答案</summary>

1. 每個 process 有自己的 GIL，可以真正平行使用多個核心；thread 共用一把 GIL。
2. 參數要 pickle 後送到子 process，而 lambda 和 local function 無法 pickle。
3. `spawn` 和 `forkserver` 模式下，子 process 會重新 import 主 module；沒有保護會導致子 process 又去建立 pool。
4. `await loop.run_in_executor(process_pool, cpu_fn, ...)`，pool 在啟動時建立一次並重複使用。
5. 4 份，每個 worker process 各一份。
6. 把 process 管理和擴展交給 orchestrator（依 replica 數水平擴展、健康檢查、重啟），資源限制與監控也比較單純。

</details>
