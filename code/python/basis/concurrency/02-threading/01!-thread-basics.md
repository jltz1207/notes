---
title: Thread Basics
aliases: [threading, threading.Thread, daemon thread]
tags: [python, concurrency, threading]
created: 2026-09-18
related: ["[[Process vs Thread vs Coroutine]]", "[[GIL]]", "[[Race Condition and Lock]]", "[[ThreadPoolExecutor]]"]
---

# Thread Basics（`threading`）

## TL;DR
- `threading.Thread(target=fn, args=(...))` 建立 thread，`start()` 開始執行，`join()` 等它結束。
- 每個 Python 程式一開始就有一條 **main thread**；其他都是你開的 **worker thread**。
- `Thread` **沒有回傳值 API**，thread 內的 exception 也**不會傳回 main thread**。需要這兩者時，改用 [[ThreadPoolExecutor]]。
- **daemon thread** 會在 main thread 結束時被強制終止，適合背景任務，不適合需要善後的工作。

---

## 1. 基本用法

```python
import threading
import time

def worker(name, delay):
    print(f"{name} start on {threading.current_thread().name}")
    time.sleep(delay)            # blocking I/O, releases the GIL
    print(f"{name} end")

# 只是建立一個 Python 物件，記下「要跑什麼、用什麼參數」
# 此時 worker 完全沒有被呼叫，OS 也還沒有新 thread
t1 = threading.Thread(target=worker, args=("A", 1))
t2 = threading.Thread(target=worker, args=("B", 1), name="my-worker")

# 這一行才向 OS 要一條新 thread，並在上面執行 worker("A", 1)
# 建立到 “呼叫這行程式碼” 的那個 process 裡
t1.start()
t2.start()
print("main continues")          # does not wait for t1/t2

t1.join()                        # block main thread until t1 finishes
t2.join()
```

```
A start on Thread-1 (worker)
B start on my-worker
main continues
A end
B end
```

總耗時約 **1 秒**，而不是 2 秒：兩個 `sleep` 的等待時間重疊。

---

## 2. 生命週期

```mermaid
stateDiagram-v2
    [*] --> New: Thread(...)
    New --> Running: start()
    Running --> Waiting: blocking I/O / sleep / lock
    Waiting --> Running: 資料就緒 / 取得 lock
    Running --> Finished: target return 或 raise
    Finished --> [*]
    note right of Finished
        join() 在這裡才返回
        is_alive() 變成 False
    end note
```

- Thread 會在 Running 和 Waiting 之間來回，等 I/O、sleep、lock 都算 Waiting。
- Finished 之後不能重來，要再跑就得建立新的 `Thread`。

| 方法 / 屬性 | 說明 |
|---|---|
| `start()` | 開始執行；一個 `Thread` 物件只能 `start()` 一次 |
| `join(timeout=None)` | 等待 thread 結束；有 `timeout` 時要再檢查 `is_alive()` |
| `is_alive()` | thread 是否仍在執行 |
| `name` | thread 名稱，方便 debug 與 logging |
| `daemon` | 是否為 daemon thread，必須在 `start()` 前設定 |
| `threading.current_thread()` | 取得目前所在的 thread |
| `threading.main_thread()` | 取得 main thread |

> [!warning] `start()` vs `run()`
> 直接呼叫 `t.run()` 會在**目前的 thread** 執行 `target`，不會開新 thread。一定要用 `start()`。

---

## 3. 取不到回傳值、接不到 exception

```python
def compute():
    return 42

t = threading.Thread(target=compute)
t.start()
t.join()
# There is no t.result — the return value is discarded.

def boom():
    raise ValueError("x")

t = threading.Thread(target=boom)
t.start()
t.join()
print("main still alive")
# The traceback is printed to stderr by threading.excepthook,
# but the exception is NOT re-raised in the main thread.
```

| 需求 | 原始 `Thread` 的做法 | 更好的做法 |
|---|---|---|
| 取回傳值 | 寫進共享的 list / dict / `queue.Queue` | `ThreadPoolExecutor.submit(...).result()` |
| 接 exception | 在 `target` 內 try/except 並自行傳遞 | `future.result()` 會重新拋出 |

---
## 4. main thread
- main thread 就是`執行你 script 的那條 thread`，它從第一行開始跑，跑到沒東西可跑就結束。這和「function return」是同一個概念，只是層級在整個程式。

#### **結束後發生什麼**

順序很重要，`heartbeat` 能活到第 3 秒就是因為這個順序：

1. main thread 執行完最後一行。
2. Python 等待所有**非 daemon** thread 結束（此時程式還沒退出）。
3. 執行 interpreter shutdown：中止 daemon thread、清理資源。
4. process 真正退出。

所以 main thread 結束 ≠ process 立刻消失。如果有非 daemon thread 還在跑，程式會停在第 2 步繼續等。

**觸發「結束」的幾種情況**

| 情況 | 說明 |
|---|---|
| 跑完最後一行 | 最常見 |
| `sys.exit()` | 拋出 `SystemExit`，效果相同 |
| 未捕捉的 exception | main thread 因錯誤終止，但仍會等非 daemon thread |
| `os._exit()` | **例外**：立刻結束 process，不等任何 thread、不做清理 |

---
## 5. daemon thread


```python
def heartbeat():
    while True:
        print("alive")
        time.sleep(1)

t = threading.Thread(target=heartbeat, daemon=True)
t.start()
time.sleep(3)
# main thread ends here -> daemon thread is killed abruptly
```

| | non-daemon（預設） | daemon |
|---|---|---|
| main thread 結束時 | interpreter **等它跑完**才退出 | **直接被砍掉** |
| `finally`、`with` 的清理 | 會執行 | **可能不會執行** |
| 適用 | 必須完成的工作（寫檔、送出結果） | 背景監控、heartbeat |

> [!warning] daemon thread 不適合寫檔、寫 DB、送 request 這類需要完整結束的工作，可能留下寫到一半的資料。

---

## 6. thread 之間怎麼傳資料

thread 共享 memory，可以直接讀寫同一個物件。但只要**有 thread 在寫**，就要處理同步問題：

| 方式 | 說明 |
|---|---|
| `queue.Queue` | thread-safe 的 FIFO，最推薦的溝通方式（producer-consumer） |
| `threading.Lock` | 保護共享狀態，見 [[Race Condition and Lock]] |
| `threading.Event` | 一條 thread 發信號，其他 thread 等待（例如「停止」旗標） |

```python
import queue

q = queue.Queue()

def producer():
    for i in range(3):
        q.put(i)
    q.put(None)                  # sentinel: tell consumer to stop

def consumer():
    while (item := q.get()) is not None:
        print("got", item)

threading.Thread(target=producer).start()
c = threading.Thread(target=consumer)
c.start()
c.join()
```

---

## 7. 何時直接用 `threading.Thread`

| 情境 | 建議 |
|---|---|
| 一批 blocking 任務，需要結果 | [[ThreadPoolExecutor]] |
| 在 asyncio 程式裡跑 blocking code | [[asyncio.to_thread]] |
| 長時間存在的背景 thread（監控、consumer loop） | `threading.Thread` |

日常開發中，直接操作 `Thread` 的機會不多；理解它是為了看懂 executor 和 `to_thread` 背後在做什麼。

---

## Self-Test
1. `t.run()` 和 `t.start()` 差在哪？
2. 兩條 thread 各 `sleep(1)`，先後 `start()` 再 `join()`，總耗時約多少？
3. thread 內拋出的 exception 會讓 main thread 崩潰嗎？
4. daemon thread 在 main thread 結束時會發生什麼事？適合拿來寫檔嗎？
5. thread 之間傳遞資料，最推薦用什麼？

<details>
<summary>答案</summary>

1. `run()` 在目前 thread 同步執行 `target`；`start()` 才會開新 thread 執行。
2. 約 1 秒；`sleep` 會釋放 GIL，等待時間重疊。
3. 不會；traceback 會印到 stderr，但 exception 不會傳回 main thread。
4. 被直接終止，`finally` 可能不會執行；不適合寫檔。
5. `queue.Queue`（thread-safe）。

</details>
