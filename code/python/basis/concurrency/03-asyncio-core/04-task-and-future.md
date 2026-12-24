---
title: Task and Future
aliases: [asyncio.Task, asyncio.Future, create_task, fire-and-forget]
tags: [python, concurrency, asyncio]
created: 2026-09-18
related: ["[[Coroutine Object]]", "[[Event Loop vs asyncio]]", "[[asyncio.gather]]", "[[TaskGroup]]", "[[ThreadPoolExecutor]]"]
---

# Task and Future

## TL;DR
- **coroutine object**：一個「還沒開始」的函式呼叫。**`await` 它**才會執行，而且是在呼叫方裡**依序**執行。
- **Task**：`asyncio.create_task(coro)` 把 coroutine 交給 event loop **排程**。它會在背景自己往前跑，不用等你 `await`。
- **Future**：一個「之後才會有結果」的佔位物件，底層的 primitive。Task 就是 Future 的 subclass。
- `await coro` = 依序執行；`create_task` + 之後再 `await task` = 並發執行。
- 對 `create_task` 回傳的 Task **一定要保留 reference**，否則可能被 garbage collect。

---

## 1. 三者的關係

```mermaid
classDiagram
    class Awaitable {
        <<protocol>>
        __await__()
    }
    class Coroutine {
        async def 的回傳值
        尚未排程
    }
    class Future {
        result()
        exception()
        done()
        cancel()
        add_done_callback()
    }
    class Task {
        包住一個 coroutine
        由 event loop 驅動
        get_name()
    }
    Awaitable <|-- Coroutine
    Awaitable <|-- Future
    Future <|-- Task
```

- Task 是 Future 的一種，所以 `result()`、`cancel()` 等方法 Task 都有。
- 三者都是 Awaitable，所以都可以 `await`；差別是 coroutine 本身還沒排程。

| | coroutine | Task | Future |
|---|---|---|---|
| 怎麼來 | 呼叫 `async def` 函式 | `asyncio.create_task(coro)` | `loop.create_future()`（很少直接用） |
| 誰驅動它 | `await` 它的呼叫方 | event loop | 由別人呼叫 `set_result()` |
| 不 `await` 會怎樣 | 永遠不執行，並出現 `RuntimeWarning` | **仍會執行** | 就只是等著 |
| 典型用途 | 一般呼叫 | 並發執行 | library 內部橋接 callback / thread |

---

## 2. `await coro` vs `create_task`

```python
import asyncio

async def work(name, delay):
    print(f"{name} start")
    await asyncio.sleep(delay)
    print(f"{name} end")
    return name
```

```python
# Sequential: B does not start until A finishes -> ~0.4s
async def main():
    await work("A", 0.2)
    await work("B", 0.2)
```

```python
# Concurrent: both are scheduled immediately -> ~0.2s
async def main():
    ta = asyncio.create_task(work("A", 0.2))
    tb = asyncio.create_task(work("B", 0.2))
    # Tasks are scheduled but have not run yet:
    # the current coroutine has not yielded control.
    ra = await ta
    rb = await tb
```

```
A start
B start
A end
B end
```

```mermaid
sequenceDiagram
    participant M as main()
    participant L as Event loop
    participant A as Task A
    participant B as Task B
    M->>L: create_task(A)、create_task(B)（放進 ready queue）
    M-->>L: await ta（讓出控制權）
    L->>A: run → await sleep
    L->>B: run → await sleep
    Note over L: 兩個 sleep 同時在等
    L->>A: resume → return
    L->>M: resume，ra = "A"
    M-->>L: await tb
    L->>B: resume → return
    L->>M: resume，rb = "B"
```

- 兩個 task 到 main 第一次 `await` 時才開始跑，`create_task` 當下只是排隊。
- `await ta` 等待期間 B 也在前進，所以輪到 `await tb` 時不用重新等。

> [!important] `create_task` 不會立刻執行
> 它只是把 task 放進 event loop 的 ready queue。要等到目前的 coroutine 碰到 `await`、讓出控制權後，task 才會開始跑。

<br/>

> **「碰到 `await`」指的是哪一個 `await`？**
>
> 不一定要 `await` 這個 task 本身。任何 coroutine 裡、任何一個**真的需要等待**的 `await` 都算：
> - `await asyncio.sleep()`
> - `await db.commit()`
> - uvicorn 內部等待連線的 `await`
>
> 只要有程式碼讓出 event loop，排隊中的 task 就有機會跑。
>
> 實測（Python 3.14.6）：
>
> ```python
> async def worker():
>     print("  [worker] starts")
>
> async def no_wait():
>     return 1  # finishes without ever waiting
>
> async def main():
>     asyncio.create_task(worker())
>     print("[main] task created")
>     time.sleep(1)                # blocks the thread, no await
>     print("[main] after time.sleep(1)")
>     await no_wait()              # await, but nothing to wait for
>     print("[main] after await no_wait()")
>     await asyncio.sleep(0)       # first await that really yields
>     print("[main] after await asyncio.sleep(0)")
> ```
>
> ```
> [main] task created
> [main] after time.sleep(1)
> [main] after await no_wait()
>   [worker] starts
> [main] after await asyncio.sleep(0)
> ```
>
> - `time.sleep(1)` 不是 `await`：整個 thread 停住，event loop 沒機會切換，worker 白等了 1 秒。
> - `await no_wait()` 雖然有 `await`，但 `no_wait()` 沒等任何東西就 return，所以**沒有讓出** event loop。
> - 到 `await asyncio.sleep(0)` 真的讓出，worker 才開始。整段程式都沒有 `await` worker 的 task。
>
> 實際例子：FastAPI lifespan 裡先 `create_task(worker_loop())` 再 `yield`。Worker 要等 uvicorn 開始 `await` 等待連線後才會開始跑（推論：自 AsistAI ingestion worker 的實測，`yield` 後約 20 ms worker 才第一次執行）。Lifespan 見 [lifespan-basics.md](../../../fastapi/lifespan/lifespan-basics.md)。

`asyncio.gather(coro_a, coro_b)` 做的事，基本上就是替每個 coroutine 建立 Task，再等全部完成，見 [[asyncio.gather]]。

---

## 3. Task 的狀態與結果

```python
async def boom():
    raise ValueError("x")

async def main():
    t = asyncio.create_task(boom())
    await asyncio.sleep(0.01)
    print(t.done())          # True
    print(t.exception())     # ValueError('x')
    # await t  -> would re-raise ValueError here
```

| method | 說明 |
|---|---|
| `await task` | 等待並取得結果；task 的 exception 會在這裡重新拋出 |
| `task.done()` | 是否已結束（成功、失敗或取消） |
| `task.result()` | 已完成才能呼叫，否則拋出 `InvalidStateError` |
| `task.exception()` | 取得 exception（沒有就是 `None`） |
| `task.cancel()` | 請求取消，見 [[Timeout and Cancellation]] |
| `task.add_done_callback(fn)` | 完成時呼叫 `fn(task)` |
| `task.get_name()` / `set_name()` | debug 用 |

> [!warning] Task exception was never retrieved
> task 失敗了，但沒有任何人 `await` 它或呼叫 `.exception()` 的話，task 被回收時，asyncio 會印出：
> ```
> Task exception was never retrieved
> ```
> 這代表錯誤被**默默吞掉**了。

---

## 4. fire-and-forget 的陷阱

```python
# BAD: the event loop only keeps a weak reference to tasks
async def handler():
    asyncio.create_task(send_analytics())   # may be garbage-collected mid-run
```

官方文件的建議：**自己保留 reference**，完成後再移除。

```python
background_tasks = set()

async def handler():
    task = asyncio.create_task(send_analytics())
    background_tasks.add(task)
    task.add_done_callback(background_tasks.discard)
```

更好的做法通常是用 [[TaskGroup]]：由 `async with` 區塊負責這些 task 的生命週期，不會有漏掉的 task。

---

## 5. Future：底層的「結果佔位」

大多數時候**不需要自己建立 Future**。它是 asyncio 內部，以及 library 用來把 callback 或 thread 橋接成 `await` 的工具。

```python
async def main():
    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    loop.call_later(0.1, fut.set_result, "hello")   # someone else fills it later
    print(await fut)                                # "hello"
```

`asyncio.to_thread` 就是這樣運作的：worker thread 做完後，透過 `call_soon_threadsafe` 在 event loop thread 上呼叫 `set_result`，喚醒正在 `await` 的 coroutine。見 [[asyncio.to_thread]]。

| | `asyncio.Future` | `concurrent.futures.Future` |
|---|---|---|
| 等待方式 | `await`（不阻塞 thread） | `.result()`（阻塞 thread） |
| thread-safe | 否，只能在 event loop thread 操作 | 是 |
| 互轉 | `asyncio.wrap_future(cf_future)` | `asyncio.run_coroutine_threadsafe()` 回傳這種 |

---

## Self-Test
1. `await work()` 和 `asyncio.create_task(work())` 的差別是什麼？
2. `create_task` 之後，task 什麼時候真正開始執行？
3. 建立 task 但從不 `await`，task 會執行嗎？如果它 raise 了會怎樣？
4. 為什麼 fire-and-forget 的 task 要保留 reference？
5. Task 和 Future 是什麼關係？
6. 為什麼不能在 worker thread 裡直接呼叫 `asyncio.Future.set_result()`？

<details>
<summary>答案</summary>

1. `await work()` 在目前位置依序執行完；`create_task` 立即排程，讓它和目前的 coroutine 並發執行。
2. 目前的 coroutine 碰到 `await`、讓出控制權之後。
3. 會執行。若 raise 了且沒人取結果，被回收時會印出 "Task exception was never retrieved"，錯誤被吞掉。
4. event loop 只對 task 保留 weak reference，沒有其他 reference 的 task 可能在執行中被 garbage collect。
5. Task 是 Future 的 subclass：一個由 event loop 驅動 coroutine、並把結果填進自己的 Future。
6. `asyncio.Future` 不是 thread-safe；要用 `loop.call_soon_threadsafe(fut.set_result, value)`。

</details>
