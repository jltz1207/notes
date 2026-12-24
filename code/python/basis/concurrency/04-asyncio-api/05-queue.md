---
title: asyncio.Queue
aliases: [Queue, producer-consumer, backpressure, worker pool]
tags: [python, concurrency, asyncio]
created: 2026-09-18
related: ["[[Task and Future]]", "[[TaskGroup]]", "[[gather 併發限流（Semaphore）]]", "[[Thread Basics]]"]
---

# asyncio.Queue

## TL;DR
- `asyncio.Queue` 是 coroutine 之間傳遞資料的 FIFO queue，最常用於 **producer-consumer** 模式。
- `await q.put(x)` / `await q.get()`：queue 滿了或空了會**暫停（不阻塞 thread）**，等到有空間或有資料再繼續。
- `maxsize` 提供 **backpressure**：producer 太快時自動放慢，memory 不會無限增長。
- `q.task_done()` + `await q.join()`：等待「所有放進去的項目都**處理完**」。
- 3.13+ 有 `q.shutdown()`，可以乾淨地通知 consumer 結束。
- `asyncio.Queue` **不是 thread-safe**；跨 thread 請用 `queue.Queue`。

---

## 1. 為什麼需要 Queue

| 做法 | 問題 |
|---|---|
| `gather(*[process(x) for x in items])` | 一次建立全部 task；items 很多時 memory 爆掉 |
| `gather` + `Semaphore` | 限制了同時執行數，但 **task 仍然一次全部建立** |
| **固定數量的 worker + Queue** | 同時只有 N 個 worker，資料用串流方式送進來 |

```mermaid
flowchart LR
    P1["Producer<br/>（讀檔、爬分頁、收 webhook）"] -->|await put| Q[["asyncio.Queue<br/>maxsize=100"]]
    Q -->|await get| W1["Worker 1"]
    Q -->|await get| W2["Worker 2"]
    Q -->|await get| W3["Worker 3"]
    W1 & W2 & W3 --> R["呼叫 LLM / 寫 DB"]
```

- Producer 和 worker 只透過 queue 溝通，worker 數量固定為 3。
- `maxsize=100` 讓 producer 在 queue 滿時停下來等，memory 不會一直長大。

---

## 2. 基本模式：worker pool

```python
import asyncio

async def producer(q, n):
    for i in range(n):
        await q.put(i)              # pauses when the queue is full

async def worker(q, name):
    while True:
        item = await q.get()        # pauses when the queue is empty
        try:
            await asyncio.sleep(0.1)   # stands in for real I/O
            print(f"{name} processed {item}")
        finally:
            q.task_done()           # always mark done, even on error

async def main():
    q = asyncio.Queue(maxsize=2)
    workers = [asyncio.create_task(worker(q, f"w{i}")) for i in range(2)]

    await producer(q, 5)
    await q.join()                  # wait until every item is task_done()

    for w in workers:               # workers loop forever -> cancel them
        w.cancel()
    await asyncio.gather(*workers, return_exceptions=True)

asyncio.run(main())
```

```mermaid
sequenceDiagram
    participant P as Producer
    participant Q as Queue (maxsize=2)
    participant W as Workers
    P->>Q: put 0、put 1（滿了）
    P-->>Q: put 2 → 暫停等待空間
    W->>Q: get 0、get 1
    Q-->>P: 有空間，put 2 繼續
    W->>W: 處理 → task_done()
    Note over Q: 未完成計數歸零
    Q-->>P: await q.join() 返回
```

- `put 2` 會暫停，因為 queue 已滿；worker 拿走之後才繼續。
- `q.join()` 等的是每一項都呼叫過 `task_done()`，不是 queue 變空。

---

## 3. 關鍵 API

| API | 說明 |
|---|---|
| `Queue(maxsize=0)` | `0` = 無上限；設上限才有 backpressure |
| `await put(item)` | 滿了就等待 |
| `await get()` | 空了就等待 |
| `put_nowait()` / `get_nowait()` | 不等待；滿或空時拋出 `QueueFull` / `QueueEmpty` |
| `task_done()` | 標記一個項目處理完成，未完成計數 −1 |
| `await join()` | 等到未完成計數歸零 |
| `qsize()` / `empty()` / `full()` | 查詢狀態 |
| `shutdown(immediate=False)` | 3.13+；之後 `put` 拋出 `QueueShutDown`，`get` 在 queue 取空後也拋出 |

> [!warning] `task_done()` 要放在 `finally`
> 處理過程中如果 raise 了卻沒呼叫 `task_done()`，未完成計數永遠不會歸零，`await q.join()` 會**永遠卡住**。

---

## 4. 結束 worker 的三種方式

| 方式 | 做法 | 備註 |
|---|---|---|
| cancel | `join()` 之後 `w.cancel()` | 上面的範例；最常見 |
| sentinel | 放入 N 個 `None`，worker 收到就 `return` | 所有版本都適用 |
| `shutdown()` | 3.13+，worker 捕捉 `QueueShutDown` 後結束 | 最乾淨，可搭配 TaskGroup |

```python
# Python 3.13+: shutdown + TaskGroup
async def worker(q, name):
    try:
        while True:
            item = await q.get()
            try:
                print(name, item)
            finally:
                q.task_done()
    except asyncio.QueueShutDown:
        pass

async def main():
    q = asyncio.Queue()
    async with asyncio.TaskGroup() as tg:
        for i in range(2):
            tg.create_task(worker(q, f"c{i}"))
        for i in range(3):
            await q.put(i)
        await q.join()
        q.shutdown()                # workers exit, TaskGroup block can finish
```

---

## 5. 其他 queue 類型

| 類型 | 取出順序 | 用途 |
|---|---|---|
| `asyncio.Queue` | FIFO | 一般工作佇列 |
| `asyncio.PriorityQueue` | 最小的優先（放 `(priority, item)`） | 付費用戶優先 |
| `asyncio.LifoQueue` | LIFO | 深度優先的爬蟲 |

| | `asyncio.Queue` | `queue.Queue` |
|---|---|---|
| 使用對象 | 同一個 event loop 內的 coroutine | 多條 thread |
| 等待方式 | `await`（讓出控制權） | 阻塞 thread |
| thread-safe | ❌ | ✅ |

---

## Self-Test
1. `Semaphore` + `gather` 和「worker + Queue」在 memory 使用上有什麼差別？
2. `maxsize` 如何提供 backpressure？
3. `await q.join()` 在等什麼？為什麼 `task_done()` 要放在 `finally`？
4. 要讓無限迴圈的 worker 結束，有哪些方式？
5. 可以在 worker thread 裡呼叫 `asyncio.Queue.put_nowait()` 嗎？

<details>
<summary>答案</summary>

1. `Semaphore` + `gather` 仍然一次建立全部 task；Queue 模式只有固定 N 個 worker，資料用串流方式進入，memory 使用量穩定。
2. queue 滿了之後，producer 的 `await put()` 會暫停，直到 consumer 取走資料，producer 的速度自然被限制住。
3. 等所有放進 queue 的項目都被標記 `task_done()`。如果處理時 raise 而漏掉 `task_done()`，`join()` 會永遠卡住。
4. `join()` 之後 cancel worker；放 sentinel（`None`）；3.13+ 用 `q.shutdown()`。
5. 不行；`asyncio.Queue` 不是 thread-safe。應該用 `loop.call_soon_threadsafe(q.put_nowait, item)`，或改用 `queue.Queue`。

</details>
