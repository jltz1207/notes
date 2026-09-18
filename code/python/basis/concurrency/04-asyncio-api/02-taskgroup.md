---
title: TaskGroup
aliases: [asyncio.TaskGroup, structured concurrency, ExceptionGroup, except*]
tags: [python, concurrency, asyncio]
created: 2026-09-18
related: ["[[asyncio.gather]]", "[[Task and Future]]", "[[Timeout and Cancellation]]"]
---

# asyncio.TaskGroup（Python 3.11+）

## TL;DR
- `async with asyncio.TaskGroup() as tg:`：在區塊內用 `tg.create_task()` 建立 task，**離開區塊時一定會等所有 task 結束**。
- **一個 task 失敗 → 其他 task 自動被 cancel**。這是和 `gather` 預設行為最大的差別。
- 錯誤一律包成 **`ExceptionGroup`**，用 **`except*`** 捕捉。
- 核心概念是 **structured concurrency**：task 的生命週期被限制在一個區塊內，不會有「孤兒 task」。

---

## 1. 基本用法

```python
import asyncio

async def work(name, delay, fail=False):
    await asyncio.sleep(delay)
    if fail:
        raise ValueError(f"{name} failed")
    return name

async def main():
    async with asyncio.TaskGroup() as tg:
        ta = tg.create_task(work("A", 0.1))
        tb = tg.create_task(work("B", 0.2))
    # Leaving the block = all tasks are done
    print(ta.result(), tb.result())   # A B

asyncio.run(main())
```

- 不需要自己 `await` 每個 task：`async with` 的結尾會等全部完成。
- 結果從各個 task 的 `.result()` 取。

---

## 2. 失敗時的行為

```python
async def main():
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(work("A", 0.1))
            tg.create_task(work("B", 0.2, fail=True))
            tg.create_task(work("C", 0.5))          # cancelled
            tg.create_task(work("D", 0.3, fail=True))  # cancelled before it fails
    except* ValueError as eg:
        print([str(e) for e in eg.exceptions])     # ['B failed']
```

```mermaid
sequenceDiagram
    participant G as TaskGroup
    participant A as A (0.1s)
    participant B as B (0.2s, fail)
    participant C as C (0.5s)
    participant D as D (0.3s)
    A-->>G: 0.1s 完成 ✅
    B-->>G: 0.2s raise ValueError ❌
    G->>C: cancel()
    G->>D: cancel()
    C-->>G: CancelledError
    D-->>G: CancelledError
    Note over G: 全部結束後，拋出 ExceptionGroup([ValueError('B failed')])
```

1. B 失敗 → TaskGroup 立刻 cancel 其他還在跑的 task（C、D）。
2. 等所有 task 真正結束（包括被 cancel 的）。
3. 把**所有非 cancel 的 exception** 收集成一個 `ExceptionGroup` 拋出。

如果多個 task 在 cancel 生效前都失敗了，`eg.exceptions` 裡就會有多個 exception。

---

## 3. `ExceptionGroup` 與 `except*`

```python
try:
    async with asyncio.TaskGroup() as tg:
        ...
except* ValueError as eg:
    for e in eg.exceptions:
        print("value error:", e)
except* TimeoutError as eg:
    print("timeouts:", len(eg.exceptions))
```

| | `except` | `except*` |
|---|---|---|
| 捕捉對象 | 單一 exception | `ExceptionGroup` 內**符合類型的那部分** |
| 多個類型 | 只會進第一個符合的 | 每個符合的 `except*` 都會執行 |
| 沒被處理的部分 | — | 繼續往外拋 |

> [!warning] 用一般 `except ValueError` 接不到
> TaskGroup 拋出的是 `ExceptionGroup`，不是 `ValueError`。必須用 `except*`，或是 `except ExceptionGroup`。

---

## 4. `gather` vs `TaskGroup`

| | `gather`（預設） | `gather(return_exceptions=True)` | `TaskGroup` |
|---|---|---|---|
| 一個失敗時 | 拋出第一個 exception，**其他 task 繼續跑**（孤兒） | 不拋錯，exception 當成結果回傳 | **cancel 其他 task** |
| 成功的結果 | 丟失 | 保留 | 失敗時整組視為失敗 |
| 錯誤型態 | 單一 exception | 在結果 list 裡 | `ExceptionGroup` |
| 動態新增 task | ❌ 參數一次給定 | ❌ | ✅ 區塊內隨時 `tg.create_task()` |
| Python 版本 | 3.4+ | 3.4+ | 3.11+ |

| 需求 | 選擇 |
|---|---|
| 缺一不可，一失敗就停止其他（省 LLM 成本） | `TaskGroup` |
| 部分成功也有價值（map-reduce、批次查詢） | `gather(return_exceptions=True)` |
| 需要在執行中動態加入 task | `TaskGroup` |

---

## 5. structured concurrency

```mermaid
flowchart TB
    subgraph Unstructured["create_task 散落各處"]
        U1["handler()"] -.->|create_task| UT1["task 1"]
        U1 -.->|create_task| UT2["task 2"]
        U1 --> UR["return（task 1、2 還在跑，沒人管）"]
    end
    subgraph Structured["TaskGroup"]
        S1["async with TaskGroup"] --> ST1["task 1"]
        S1 --> ST2["task 2"]
        ST1 & ST2 --> SE["區塊結束：保證全部完成或取消"]
    end
```

好處：
- **不會漏掉 task**：離開區塊時，所有 task 必定已結束。
- **錯誤不會被吞掉**：失敗一定會往外拋。
- **取消會傳遞**：外層被 cancel 時，group 內的 task 也會一起被 cancel。

---

## 6. 搭配 Semaphore 限流

TaskGroup 本身不限制並發數量，要控制同時數量時搭配 `Semaphore`，見 [[gather 併發限流（Semaphore）]]。

```python
sem = asyncio.Semaphore(5)

async def limited(item):
    async with sem:
        return await call_llm(item)

async with asyncio.TaskGroup() as tg:
    tasks = [tg.create_task(limited(i)) for i in items]
results = [t.result() for t in tasks]
```

---

## Self-Test
1. 離開 `async with TaskGroup()` 區塊時，保證了什麼？
2. 一個 task 失敗時，TaskGroup 和預設的 `gather` 各會怎麼處理其他 task？
3. 為什麼 `except ValueError` 接不到 TaskGroup 內 task 拋出的 `ValueError`？
4. 什麼情況下應該用 `gather(return_exceptions=True)` 而不是 TaskGroup？
5. 什麼是 structured concurrency？

<details>
<summary>答案</summary>

1. 區塊內建立的所有 task 都已結束（完成、失敗或被取消）。
2. TaskGroup：cancel 其他 task。`gather`：拋出第一個錯誤，其他 task 繼續在背景跑。
3. TaskGroup 把錯誤包成 `ExceptionGroup`，需要用 `except*`。
4. 部分成功的結果仍然有用，而且不希望一個失敗就停掉其他 task 時。
5. task 的生命週期被綁在一個程式區塊內；離開區塊時保證所有 task 已結束，錯誤和取消都會沿著結構傳遞。

</details>
