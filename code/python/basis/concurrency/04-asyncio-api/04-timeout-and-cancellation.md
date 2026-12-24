---
title: Timeout and Cancellation
aliases: [asyncio.timeout, wait_for, CancelledError, task.cancel, shield]
tags: [python, concurrency, asyncio]
created: 2026-09-18
related: ["[[Task and Future]]", "[[TaskGroup]]", "[[asyncio.to_thread]]"]
---

# Timeout and Cancellation

## TL;DR
- `task.cancel()` **不會立刻停止** task。它是在 task 下一次 `await` 的位置**拋出 `CancelledError`**。
- `CancelledError` 繼承自 **`BaseException`**（3.8+），所以 `except Exception` 接不到它。這是刻意的設計。
- **可以捕捉 `CancelledError` 來做清理，但做完一定要 `raise`**，否則取消會被吞掉。
- timeout 是建立在 cancellation 之上：`async with asyncio.timeout(5):`（3.11+）時間到 → cancel 內部工作 → 拋出 `TimeoutError`。
- `asyncio.shield()` 可以保護內部工作不被外層的取消影響。

---

## 1. cancel 的運作方式

```python
import asyncio

async def work(name, delay):
    try:
        await asyncio.sleep(delay)
        return name
    except asyncio.CancelledError:
        print(f"{name} cancelled")
        raise                          # always re-raise

async def main():
    t = asyncio.create_task(work("X", 1))
    await asyncio.sleep(0.1)
    t.cancel()                         # request cancellation
    try:
        await t
    except asyncio.CancelledError:
        print("cancelled:", t.cancelled())   # True
```

```mermaid
sequenceDiagram
    participant M as main()
    participant L as Event loop
    participant T as Task X
    T-->>L: await sleep(1)（暫停中）
    M->>T: t.cancel()（只是標記）
    L->>T: resume，在 await 處拋出 CancelledError
    Note over T: except → 清理 → raise
    T-->>L: 以 cancelled 狀態結束
    L->>M: await t 拋出 CancelledError
```

- `cancel()` 只是做標記，真正的 `CancelledError` 要等 loop resume task 時才拋出。
- Task 清理完要再 `raise`，最後才會是 cancelled 狀態。

> [!important] 只能在 `await` 處被取消
> 如果 task 正在跑一段沒有 `await` 的 CPU 迴圈，`cancel()` 要等它碰到下一個 `await` 才會生效。
> `to_thread` 的 worker thread 更是**完全不會被中斷**，見 [[asyncio.to_thread]] <u>Section 4.2</u>。

---

## 2. 正確處理 `CancelledError`

| 寫法 | 結果 |
|---|---|
| `except Exception:` | 接不到 `CancelledError`（它是 `BaseException`）✅ 正確，取消照常傳遞 |
| `try/finally` 做清理 | ✅ 最推薦；清理一定會執行，取消照常傳遞 |
| `except CancelledError:` 清理後 `raise` | ✅ 可以 |
| `except CancelledError:` 之後 `return` / `pass` | ❌ **吞掉取消**，task 看起來像是正常完成 |
| `except BaseException:` 不 re-raise | ❌ 同上 |

```python
# BAD: swallows cancellation
async def bad():
    try:
        await asyncio.sleep(1)
    except asyncio.CancelledError:
        return "oops"          # task.cancelled() will be False!

# GOOD: cleanup via finally, cancellation propagates
async def good():
    conn = await open_connection()
    try:
        await conn.query(...)
    finally:
        await conn.close()
```

> [!warning] 吞掉取消會讓上層機制失效
> `asyncio.timeout`、`TaskGroup`、uvicorn 關機流程都依賴 `CancelledError` 往外傳。吞掉它，timeout 可能不會生效，TaskGroup 也可能卡住。

---

## 3. timeout

### 3.1 `asyncio.timeout()`（3.11+，推薦）

```python
async def main():
    try:
        async with asyncio.timeout(5):
            await call_llm()
            await save_result()      # the deadline covers the whole block
    except TimeoutError:
        print("took longer than 5s")
```

- 時間到 → cancel 區塊內正在 `await` 的工作 → 在 `async with` 結尾把 `CancelledError` **轉換成 `TimeoutError`**。
- 3.11 起 `asyncio.TimeoutError` 就是內建的 `TimeoutError`。
- `asyncio.timeout(None)` 表示不設限；可以用 `cm.reschedule(new_deadline)` 延長。
- `asyncio.timeout_at(when)`：指定絕對時間（`loop.time()` 基準）。

---
### 3.2 `asyncio.wait_for()`

```python
try:
    result = await asyncio.wait_for(call_llm(), timeout=5)
except TimeoutError:
    ...
```

| | `asyncio.timeout()` | `asyncio.wait_for()` |
|---|---|---|
| 形式 | context manager，包住一整段 | function，包一個 awaitable |
| 多個 `await` 共用一個 deadline | ✅ | ❌ 要自己算剩餘時間 |
| 版本 | 3.11+ | 所有版本（3.12 起內部改用 `timeout()` 實作） |

> **等訊號但最多等 N 秒**：`await asyncio.wait_for(ev.wait(), timeout=5)` 的三種結果（逾時 / 被 `set()` 叫醒 / 早已 `set()`），見 [06-event.md](06-event.md) <u>Section 4</u>。

---

## 4. `asyncio.shield()`：保護不被取消

```python
async def main():
    save = asyncio.create_task(save_to_db())   # must finish even on timeout
    try:
        async with asyncio.timeout(0.1):
            await asyncio.shield(save)
    except TimeoutError:
        print("gave up waiting, but save is still running")
    await save                                 # still completes
```

- 外層被 cancel 時，只有「等待」被取消，**被 shield 的 task 繼續跑**。
- 要保留被 shield 的 task 的 reference，否則它可能被 garbage collect（同 [[Task and Future]] <u>Section 4</u>）。
- 適用：寫入 DB、扣款這類「開始了就要做完」的操作。

---

## 5. 取消的傳遞

```mermaid
flowchart TB
    R["uvicorn 收到 client 斷線 / 關機"] -->|cancel| H["endpoint handler task"]
    H -->|"CancelledError 傳到 await 處"| G["async with TaskGroup"]
    G -->|cancel| T1["task 1"]
    G -->|cancel| T2["task 2"]
    T1 & T2 -->|"finally 清理"| C["關閉連線、釋放資源"]
```

取消是**由外往內**傳遞的：外層 task 被 cancel → 它正在 `await` 的東西被 cancel → 一路傳到最內層。每一層用 `finally` 清理自己的資源即可。

---

## Self-Test
1. `task.cancel()` 呼叫後，task 會立刻停止嗎？
2. 為什麼 `except Exception` 接不到 `CancelledError`？這樣設計的好處是什麼？
3. 捕捉 `CancelledError` 後 `return` 會造成什麼問題？
4. `asyncio.timeout()` 和 `wait_for()` 的主要差別？
5. 什麼時候要用 `asyncio.shield()`？
6. `await asyncio.wait_for(asyncio.to_thread(blocking_fn), timeout=1)` 超時後，`blocking_fn` 會停止嗎？

<details>
<summary>答案</summary>

1. 不會；它只是標記，要等 task 下一次 `await` 時才拋出 `CancelledError`。
2. 它繼承自 `BaseException`；這樣一般的錯誤處理不會意外吞掉取消。
3. 取消被吞掉，task 看起來正常完成；timeout、TaskGroup 等依賴取消傳遞的機制會失效。
4. `timeout()` 是 context manager，一個 deadline 包住整段多個 `await`；`wait_for()` 只包一個 awaitable。
5. 當某個操作一旦開始就必須完成（例如寫 DB），即使外層放棄等待也不能被中斷時。
6. 不會；`await` 端拋出 `TimeoutError`，但 worker thread 會繼續跑完。

</details>
