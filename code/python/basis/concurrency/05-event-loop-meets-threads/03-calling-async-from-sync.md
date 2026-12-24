---
title: Calling Async from Sync
aliases: [asyncio.run, run_coroutine_threadsafe, call_soon_threadsafe, asyncio.Runner, event loop is already running]
tags: [python, concurrency, asyncio, threading]
created: 2026-09-18
related: ["[[asyncio.to_thread]]", "[[Event Loop 架構（Async + Sync）]]", "[[Task and Future]]", "[[ThreadPoolExecutor]]"]
---

# Calling Async from Sync

## TL;DR
- `to_thread` 解決的是 **async → sync**（在 event loop 裡呼叫 blocking code）。本篇處理反方向：**sync → async**。
- **沒有 event loop 在跑**（script、CLI）→ `asyncio.run(coro())`。
- **在別的 thread，而 event loop 正在另一條 thread 跑** → `asyncio.run_coroutine_threadsafe(coro, loop)`。
- **在 event loop thread 上的 sync function 裡**（例如 `async def` 呼叫到的 sync helper）→ **無法同步等待結果**，只能 `create_task` 排程，或把該 function 改成 async。
- 所有跨 thread 操作 event loop 的動作，都必須透過 `*_threadsafe` 系列 API。

---

## 1. 決策樹

```mermaid
flowchart TD
    Q{"目前這條 thread<br/>有 event loop 在跑嗎？"}
    Q -->|"沒有"| Q2{"只跑一次，還是多次？"}
    Q2 -->|"一次"| R1["asyncio.run(coro())"]
    Q2 -->|"多次，共用同一個 loop"| R2["with asyncio.Runner() as r:<br/>r.run(coro1()); r.run(coro2())"]
    Q -->|"有，而且我就在 loop thread 上"| R3["不能阻塞等待<br/>→ 改成 async def 往上傳<br/>→ 或 create_task（不等結果）"]
    Q -->|"有，但我在別的 thread"| R4["asyncio.run_coroutine_threadsafe(coro, loop)<br/>.result(timeout=...)"]
```

- 第一個問題是「這條 thread 有沒有 loop 在跑」，沒有就用 `asyncio.run`。
- 只有「就在 loop thread 上」這種情況無法同步等結果，因為一等就會卡住 loop 自己。

---

## 2. 沒有 loop：`asyncio.run`

```python
import asyncio

async def fetch(x):
    await asyncio.sleep(0.1)
    return x * 2

def main():                         # plain sync entry point
    print(asyncio.run(fetch(21)))   # 42

main()
```

`asyncio.run()` 做的事：
1. 建立新的 event loop。
2. 跑完 coroutine。
3. 取消剩下的 task、關閉 default executor 與 async generators。
4. 關閉 loop。

每次呼叫都會**建立並銷毀一個 loop**，所以不適合反覆呼叫，也不能跨呼叫共用連線物件（例如 `httpx.AsyncClient` 綁定在建立它的 loop 上）。需要多次呼叫時，用 `asyncio.Runner`（3.11+）：

```python
with asyncio.Runner() as runner:
    a = runner.run(fetch(1))
    b = runner.run(fetch(2))        # same loop reused
```

---

## 3. 最常見的錯誤：loop 已經在跑

```python
async def handler():
    result = sync_helper()

def sync_helper():
    return asyncio.run(fetch(1))
# RuntimeError: asyncio.run() cannot be called from a running event loop
```

原因：`sync_helper` 在 event loop thread 上執行。`asyncio.run` 想開第二個 loop 並**阻塞等它跑完**，但目前的 loop 被卡住，就無法繼續推進任何東西。

| 情境 | 解法 |
|---|---|
| 自己的程式碼 | 把 `sync_helper` 改成 `async def`，一路 `await` 上去（async 會「傳染」） |
| 不需要結果，只是觸發 | `asyncio.get_running_loop().create_task(fetch(1))`（並保留 reference） |
| Jupyter notebook（本身就有 loop 在跑） | 直接在 cell 裡 `await fetch(1)`（top-level await） |
| 第三方 sync callback 一定要拿到結果 | 把 sync 的部分用 `to_thread` 丟到 worker thread，在那邊用 `run_coroutine_threadsafe` 呼叫回來（見下節） |

> [!warning] `nest_asyncio` 是 workaround，不是解法
> 它用 monkey-patch 讓 loop 可以重入，常見於舊的 notebook 教學。它會破壞 asyncio 的假設，正式程式碼中應避免使用。

---

## 4. 從別的 thread 呼叫：`run_coroutine_threadsafe`

```python
import asyncio
import threading

def blocking_callback(loop):
    # Runs in a worker thread; the loop is running in the main thread.
    fut = asyncio.run_coroutine_threadsafe(fetch(21), loop)
    return fut.result(timeout=5)    # blocks THIS worker thread only

async def main():
    loop = asyncio.get_running_loop()
    result = await asyncio.to_thread(blocking_callback, loop)
    print(result)                   # 42

asyncio.run(main())
```

```mermaid
sequenceDiagram
    participant L as Event loop thread
    participant W as Worker thread
    L->>W: to_thread(blocking_callback, loop)
    Note over L: 繼續跑其他 task
    W->>L: run_coroutine_threadsafe(fetch(21), loop)
    Note over W: fut.result() 阻塞 worker thread
    L->>L: 在 loop 上執行 fetch(21)
    L-->>W: 設定 concurrent.futures.Future 結果
    W-->>L: return 42 → to_thread 完成
```

- 回傳的是 **`concurrent.futures.Future`**（thread-safe），用 `.result()` 等待。
- 只能在「不是 loop thread」的地方呼叫 `.result()`，否則就是自己等自己（deadlock）。

---
### 背景 loop thread 模式

sync 應用（例如 Flask、Django sync view、GUI）想共用一個長期存在的 async client 時：

```python
loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()

def sync_api_call(x):
    return asyncio.run_coroutine_threadsafe(fetch(x), loop).result()

print(sync_api_call(5))   # 10

# shutdown
loop.call_soon_threadsafe(loop.stop)
```

---

## 5. 跨 thread 的規則：`*_threadsafe`

event loop 和它的物件（`Future`、`Queue`、`Event`）**都不是 thread-safe**。從其他 thread 操作時：

| 想做的事 | 在 loop thread 上 | 從其他 thread |
|---|---|---|
| 排一個 callback | `loop.call_soon(fn)` | `loop.call_soon_threadsafe(fn)` |
| 跑一個 coroutine | `loop.create_task(coro)` | `asyncio.run_coroutine_threadsafe(coro, loop)` |
| 設定 Future 結果 | `fut.set_result(v)` | `loop.call_soon_threadsafe(fut.set_result, v)` |
| 放入 `asyncio.Queue` | `q.put_nowait(x)` | `loop.call_soon_threadsafe(q.put_nowait, x)` |

`to_thread` 內部就是用 `call_soon_threadsafe`，把 worker thread 的結果送回 event loop thread。見 [[asyncio.to_thread]] <u>Section 3.2</u>。

---

## 6. 取得 loop 的方式

| API | 行為 | 建議 |
|---|---|---|
| `asyncio.get_running_loop()` | 回傳目前 thread 正在跑的 loop；沒有就拋出 `RuntimeError: no running event loop` | ✅ 在 coroutine 或 callback 內使用 |
| `asyncio.get_event_loop()` | 舊 API，沒有 running loop 時的行為隨版本改變（先是 deprecation warning，新版本改為拋錯） | ❌ 新程式碼避免使用 |
| `asyncio.new_event_loop()` | 建立新 loop（不會自動設為目前的 loop） | 背景 loop thread 模式使用 |

---

## Self-Test
1. 在 `async def` endpoint 呼叫的 sync function 裡使用 `asyncio.run()`，會發生什麼事？為什麼？
2. `run_coroutine_threadsafe` 回傳什麼型別的 Future？為什麼不是 `asyncio.Future`？
3. 在 event loop thread 上呼叫 `run_coroutine_threadsafe(...).result()` 會怎樣？
4. 為什麼不能從 worker thread 直接呼叫 `loop.create_task()`？
5. 需要在 CLI 工具裡多次呼叫 async function，並共用同一個 `httpx.AsyncClient`，該用什麼？

<details>
<summary>答案</summary>

1. `RuntimeError: asyncio.run() cannot be called from a running event loop`。目前 thread 已經有 loop 在跑，不能再開一個並阻塞等待。
2. `concurrent.futures.Future`；呼叫方在另一條 thread，需要一個 thread-safe、可以用 `.result()` 阻塞等待的 Future。
3. deadlock：loop thread 被 `.result()` 卡住，就無法執行那個 coroutine（除非設了 timeout，才會逾時失敗）。
4. event loop 不是 thread-safe；要用 `run_coroutine_threadsafe` 或 `call_soon_threadsafe`。
5. `asyncio.Runner`（3.11+），所有呼叫共用同一個 loop；或是把整個 CLI 包在一個 `asyncio.run(main())` 裡。

</details>
