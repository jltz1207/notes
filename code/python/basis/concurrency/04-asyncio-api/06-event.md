---
title: asyncio.Event
aliases: [Event, asyncio.Event, wait_for event, wake up worker]
tags: [python, concurrency, asyncio]
created: 2026-12-20
related: ["[[Task and Future]]", "[[Timeout and Cancellation]]", "[[asyncio.Queue]]", "[[gather 併發限流（Semaphore）]]"]
---

# asyncio.Event

> [!note] 查證
> 查證日期：2026-12-20。Python 3.12.13。本篇所有輸出都是實際執行的結果。

---
## TL;DR
- `asyncio.Event` 是一個可以被 `await` 的開關：一個 flag 加一份等待名單。
- `await ev.wait()`：flag 關著就等，開著就立刻往下。等待時讓出 event loop。
- `ev.set()` 叫醒**所有**等待者，而且 flag **一直保持開著**，直到 `ev.clear()`。
- 它**不帶資料**，只說「發生了」。要傳資料用 `asyncio.Queue`。
- `await asyncio.wait_for(ev.wait(), timeout=5)`：等訊號，但最多等 5 秒。常用在「有人叫就馬上醒，沒人叫也定期醒來檢查」的背景 worker。

---
## 1. Worker 沒工作時，要怎麼等？

背景 worker 處理上傳的文件。Queue 是空的時候，它要怎麼知道 `doc-A` 來了？

最直覺的做法是每隔 1 秒看一次：

```python
async def polling_worker(jobs):
    while True:
        if jobs:
            return jobs.pop()
        await asyncio.sleep(1.0)   # check again in 1 s
```

改用 Event：上傳的一方 `set()`，worker 在 `wait()` 上等：

```python
async def event_worker(jobs, ev):
    await ev.wait()                # sleeps until someone calls ev.set()
    return jobs.pop()

# upload side
jobs.append("doc-A")
ev.set()
```

兩者都在 200 ms 時上傳 `doc-A`，實測：

```text
  202 ms upload: doc-A queued
 1001 ms polling worker: picked doc-A
  201 ms upload: doc-A queued, ev.set()
  201 ms event worker:   picked doc-A
```

```mermaid
flowchart LR
    U["202 ms：上傳 doc-A"] --> P["polling：1001 ms 才領到"]
    U2["201 ms：上傳 doc-A + ev.set()"] --> E["Event：201 ms 立刻領到"]
    P -.->|"多等 799 ms"| X["延遲最多一個 interval"]
```

- Polling 的延遲取決於剛好卡在 interval 的哪裡，最多一整個 interval。Event 在 `set()` 那一刻就叫醒 worker。

---
## 2. Event 怎麼運作

裡面只有兩樣東西：

- **一個 flag**：`True`（set）或 `False`（not set），一開始是 `False`。
- **一份等待名單**：目前在 `wait()` 上等的 coroutine。

| 方法 | 作用 |
|---|---|
| `await ev.wait()` | flag 是 `True` → 立刻往下；是 `False` → 排進等待名單，讓出 event loop |
| `ev.set()` | flag 設成 `True`，叫醒等待名單上的**所有人** |
| `ev.clear()` | flag 設回 `False`，之後的 `wait()` 又要等 |
| `ev.is_set()` | 讀 flag |

兩個 coroutine 等同一個 Event，1 秒後 `set()`：

```python
async def waiter(name, ev):
    print(f"{name}: waiting")
    await ev.wait()
    print(f"{name}: woken up")

async def main():
    ev = asyncio.Event()
    asyncio.create_task(waiter("A", ev))
    asyncio.create_task(waiter("B", ev))
    await asyncio.sleep(1)
    ev.set()
    await asyncio.sleep(0)
    print(f"is_set={ev.is_set()}")
    await ev.wait()                # already set
```

```text
    0 ms A: waiting
    0 ms B: waiting
 1007 ms main: set()
 1007 ms A: woken up
 1007 ms B: woken up
 1007 ms main: is_set=True
 1007 ms main: wait() on a set event returned at once
```

---
## 3. 三個容易搞錯的地方

- **`set()` 不會自動關回去**：flag 一直是 `True`，直到有人 `clear()`。
    - 所以 `set()` 時沒人在等，之後的 `wait()` 也會立刻返回，訊號不會遺失（上面輸出最後一行）。
- **`set()` 叫醒所有人**：A、B 同時醒來。
    - 要「一次只放一個」，用 `asyncio.Queue` 或 [gather 併發限流（Semaphore）](03-semaphore.md)。
- **不帶資料**：只說「發生了」，不說「發生了什麼」。
    - 等待者醒來後要自己去看共享狀態（例如 queue、DB table）。要直接傳資料用 [asyncio.Queue](05-queue.md)。

<br/>

> **`asyncio.Event` 和 `threading.Event` 的差別**：
>
> | | 等待時 | 適用 |
> |---|---|---|
> | `asyncio.Event().wait()` | 讓出 event loop，其他 task 照跑 | 同一個 event loop 裡的 coroutine 之間 |
> | `threading.Event().wait()` | 卡住整個 thread | thread 之間 |
>
> `asyncio.Event` 不是 thread-safe。要從別的 thread `set()`，寫 `loop.call_soon_threadsafe(ev.set)`（引自官方文件，未實測）。

---
## 4. 等待加上時間上限：`wait_for(ev.wait(), timeout)`

只寫 `await ev.wait()`，沒人 `set()` 時就會永遠等下去。背景 worker 通常要「有人叫就馬上醒，沒人叫也定期醒來檢查」，所以會包一層 `wait_for`：

```python
with contextlib.suppress(TimeoutError):            # ④ timeout is normal, not an error
    await asyncio.wait_for(                         # ② add a time limit
        ev.wait(),                                  # ① wait for set()
        timeout=5,                                  # ③ at most 5 s
    )
```

1. `ev.wait()`：本身沒有時間上限。
2. `asyncio.wait_for(aw, timeout)`：時間到還沒完成，就取消 `aw` 並丟出 `TimeoutError`。基本用法見 [04-timeout-and-cancellation.md](04-timeout-and-cancellation.md) <u>Section 3.2</u>。
3. `timeout`：最多等幾秒。
4. `contextlib.suppress(TimeoutError)`：逾時是正常情況，吞掉後繼續往下。

---
### 4.1 三種結果

timeout 設 1 秒，實測：

```text
 1007 ms case 1 (nobody sets): TimeoutError
 1222 ms case 2 (set after 0.2 s): returned after 215 ms
 1222 ms case 3 (already set): returned after 0 ms
```

| 情況 | 結果 |
|---|---|
| 沒人 `set()` | 等滿 timeout，丟出 `TimeoutError` |
| 等待中有人 `set()` | `set()` 那一刻立刻返回 |
| 開始等之前已經 `set()` | 立刻返回，等 0 ms |

> 不管哪一種，等待者接下來都該**自己去檢查狀態**，而不是假設「醒來 = 有工作」。

---
### 4.2 用 `asyncio.timeout()` 也可以

3.11+ 可以改寫成 context manager，效果相同：

```python
with contextlib.suppress(TimeoutError):
    async with asyncio.timeout(0.5):
        await ev.wait()
```

```text
 1723 ms asyncio.timeout(0.5) + ev.wait(): gave up after 501 ms
```

---
## 5. 實例：背景 worker 的叫醒迴圈

AsistAI 專案的 ingestion worker（`app/ingestion/worker.py`）就是這個模式。上傳文件的 endpoint 寫一筆 `PENDING` 後呼叫 `_wake.set()`；worker 迴圈：

```python
while True:
    self._wake.clear()                     # 1. clear first
    if await self.run_once():              # 2. check the DB table, process one job
        continue                           #    got one: check again at once
    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(self._wake.wait(), timeout=5)   # 3. sleep until set() or 5 s
```

用 app 真正的 worker class、把 DB 換成記憶體 dict、poll interval 改成 1 秒實測（Python 3.12.13），節錄：

```text
   516 ms  [upload  ] INSERT doc-A PENDING, commit
   517 ms  [upload  ] notify_ingestion_worker() -> return 202      # _wake.set()
   532 ms  [worker  ] claim_next -> doc-A PENDING -> PROCESSING
  2041 ms  [upload  ] (landed in another process: no notify here) -> return 202
  2757 ms  [worker  ] claim_next -> doc-D PENDING -> PROCESSING   # woke on timeout
```

```mermaid
flowchart TD
    C["clear()"] --> R{"run_once()：table 裡有 PENDING？"}
    R -->|"有：doc-A"| C
    R -->|"沒有"| W["wait_for(wake.wait(), timeout=5)"]
    W -->|"upload set()：516 → 532 ms 領到 doc-A"| C
    W -->|"逾時醒來：doc-D 等了約 0.7 秒"| C
```

- **`clear()` 放在開頭，不在 `wait` 之後**：處理 `doc-B` 期間有人 `set()`，flag 會留到下一次 `wait()`，讓它立刻返回，不會漏掉。
- **`timeout` 是保底**：`set()` 只在同一個 process 有效。另一個 process 收到的上傳（`doc-D`）、或需要定期重試的工作，靠逾時醒來檢查。
