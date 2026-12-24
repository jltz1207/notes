---
title: ThreadPoolExecutor
aliases: [concurrent.futures, ThreadPoolExecutor, Future, as_completed, thread pool]
tags: [python, concurrency, threading]
created: 2026-09-18
related: ["[[01!-thread-basics]]", "[[01-to-thread]]", "[[04-task-and-future]]", "[[02-process-pool-and-workers]]"]
---

# ThreadPoolExecutor（`concurrent.futures`）

## TL;DR
- **thread pool**：預先建立固定數量的 worker thread，重複使用，避免每個任務都開一條新 thread。
- `pool.submit(fn, *args)` → 立即回傳一個 **`Future`**（「未來會有結果」的收據）；`future.result()` 會等待並取得結果，**exception 也會在這裡重新拋出**。
- `pool.map(fn, iterable)` → 結果依**輸入順序**回傳；`as_completed(futures)` → 依**完成順序**回傳。
- 預設 `max_workers = min(32, cpu_count + 4)`。
- `asyncio.to_thread` 背後用的就是 event loop 的 **default `ThreadPoolExecutor`**。

---
## 1. 為什麼要 pool

| | 每個任務開一條 `Thread` | `ThreadPoolExecutor` |
|---|---|---|
| thread 建立成本 | 每次都要付 | 只付一次，之後重複使用 |
| 同時存在的 thread 數 | 沒上限，1000 個任務就 1000 條 | 最多 `max_workers` 條，其餘排隊 |
| 回傳值 | 無 API | `future.result()` |
| exception | 印到 stderr 就消失 | `future.result()` 重新拋出 |

```mermaid
flowchart LR
    subgraph Caller["Main thread"]
        S["submit(task)"]
    end
    Q[["Work queue<br/>task 4, task 5, ..."]]
    subgraph Pool["ThreadPoolExecutor（max_workers=3）"]
        W1["Worker 1<br/>task 1"]
        W2["Worker 2<br/>task 2"]
        W3["Worker 3<br/>task 3"]
    end
    S --> Q
    Q --> W1 & W2 & W3
    W1 & W2 & W3 -->|set_result / set_exception| F["Future"]
```

- 同時最多 3 個 task 在跑，task 4、5 在 queue 裡等 worker 空出來。
- 結果和 exception 都放進 `Future`，呼叫端從那裡拿。

---
## 2. `submit` 與 `Future`

```python
import time
from concurrent.futures import ThreadPoolExecutor

def fetch(url, delay):
    time.sleep(delay)                     # blocking I/O
    if url == "bad":
        raise ValueError(f"cannot fetch {url}")
    return f"{url}: ok"

with ThreadPoolExecutor(max_workers=3) as pool:
    future = pool.submit(fetch, "a", 0.3)
    print(future.done())      # False — still running
    print(future.result())    # blocks until done -> "a: ok"
    print(future.done())      # True
```

`Future` 是一張**收據**：任務交出去了，結果之後再來領。

| method | 說明 |
|---|---|
| `result(timeout=None)` | 等待並回傳結果；任務 raise 的話，這裡**重新拋出同一個 exception** |
| `exception()` | 回傳 exception（沒有就是 `None`），不會拋出 |
| `done()` | 是否已完成（成功、失敗或取消） |
| `cancel()` | 只能取消**還在排隊、尚未開始**的任務；已在執行的無法中斷 |
| `add_done_callback(fn)` | 完成時呼叫 `fn(future)` |

---
## 3. `map` vs `as_completed`

```python
urls, delays = ["a", "b", "c"], [0.3, 0.1, 0.2]

# map: results in INPUT order; total ≈ 0.3s (slowest one)
with ThreadPoolExecutor(max_workers=3) as pool:
    for r in pool.map(fetch, urls, delays):
        print(r)             # a, b, c
```

```python
from concurrent.futures import as_completed

# as_completed: results in COMPLETION order, handle errors per task
with ThreadPoolExecutor(max_workers=3) as pool:
    futures = {
        pool.submit(fetch, u, d): u
        for u, d in [("a", 0.3), ("bad", 0.1), ("c", 0.2)]
    }
    for fut in as_completed(futures):
        url = futures[fut]
        try:
            print("done", url, fut.result())
        except ValueError as e:
            print("fail", url, e)
```

```text
fail bad cannot fetch bad
done c c: ok
done a a: ok
```

| | `map` | `submit` + `as_completed` |
|---|---|---|
| 結果順序 | 輸入順序 | 完成順序 |
| 一個任務失敗 | 迭代到它時拋出，後面的結果拿不到 | 可以逐一 try/except |
| 適用 | 簡單批次、全部都要成功 | 需要逐一處理錯誤、先完成先處理 |

對應 asyncio 的概念：`map` ≈ `asyncio.gather`；`as_completed` ≈ `asyncio.as_completed`。

---
## 4. `max_workers` 怎麼選

- 預設：`min(32, os.cpu_count() + 4)`（3.13 起改用 `os.process_cpu_count()`）。
- 這個預設是為 **I/O-bound** 設計的：thread 大部分時間在等，所以可以比 CPU 核心多。

| 工作類型 | 建議 |
|---|---|
| I/O-bound（HTTP、DB） | 可以開大一點（數十），但要考慮對方的 rate limit 和 connection pool 大小 |
| CPU-bound | thread 沒有幫助（GIL），改用 `ProcessPoolExecutor` |

> [!warning] 排隊效應
> 100 個 1 秒的 blocking 任務，`max_workers=10` → 總時間約 `ceil(100 / 10) = 10` 秒。
> 和 [asyncio.to_thread](../05-event-loop-meets-threads/01-to-thread.md) 的 default pool 上限是同一個問題。

---
## 5. `with` 與 shutdown

```python
with ThreadPoolExecutor() as pool:
    ...
# __exit__ calls pool.shutdown(wait=True): waits for all submitted tasks
```

| 參數 | 說明 |
|---|---|
| `shutdown(wait=True)` | 等所有任務跑完才返回（`with` 的預設行為） |
| `shutdown(cancel_futures=True)` | 3.9+；取消尚未開始的任務 |

---
## 6. 與 asyncio 的關係

```python
import asyncio

async def main():
    # to_thread uses the loop's default ThreadPoolExecutor
    r1 = await asyncio.to_thread(fetch, "a", 0.3)

    # or pass your own pool to run_in_executor
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(max_workers=50) as pool:
        r2 = await loop.run_in_executor(pool, fetch, "b", 0.1)
```

| | `concurrent.futures.Future` | `asyncio.Future` |
|---|---|---|
| 等待方式 | `future.result()`：**阻塞 thread** | `await future`：讓出控制權 |
| thread-safe | 是 | 否，只能在所屬的 event loop thread 操作 |
| 互轉 | `asyncio.wrap_future(cf_future)` → `asyncio.Future` | |

`run_in_executor` 內部做的就是：提交到 pool 取得 `concurrent.futures.Future`，再用 `wrap_future` 包成可以 `await` 的 `asyncio.Future`。見 [Task and Future](../03-asyncio-core/04-task-and-future.md)。
