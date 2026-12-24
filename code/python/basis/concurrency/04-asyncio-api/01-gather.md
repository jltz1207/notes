---
title: asyncio.gather
aliases: [gather, return_exceptions]
tags: [python, concurrency, asyncio]
created: 2026-09-17
related: ["[[Python asyncio]]", "[[Event Loop vs asyncio]]"]
---

# asyncio.gather

## TL;DR
- `gather` 讓多個 coroutine / Task **concurrently** 執行，並依**傳入順序**回傳結果。
- concurrently ≠ in parallel：event loop 一次只跑一個 coroutine，重疊的是**等待 I/O 的時間**。
- 傳進去的是 coroutine 本身，**不要先 `await`**。
- 預設 `return_exceptions=False`：一個失敗就往外拋錯，**成功結果全丟**，其他 task **不會被 cancel**。

---

## 1. 基本用法

```python
results = await asyncio.gather(*aws, return_exceptions=False)
```

```mermaid
flowchart LR
    G["gather(T1, T2, T3)"] --> T1["Task1<br/>DB 讀取"]
    G --> T2["Task2<br/>DB 讀取"]
    G --> T3["Task3<br/>DB 讀取"]
    T1 --> R["[Res1, Res2, Res3]"]
    T2 --> R
    T3 --> R
```

- 三個 task **同時被排程**，一起等待 I/O。
- 回傳 list 的順序 = **傳入順序**，與完成先後無關。
- 所有 task 都成功時，`gather` 會等到全部結束才回傳。
- 這裡的「同時」是 **concurrently**，詳見下一節。

---

## 2. concurrently，不是 in parallel

> [!question] event loop 同一時間不是只能跑一個 function 嗎？
> 對。event loop **同一時間只執行一個 coroutine 的程式碼**。
> `gather` 不是讓它們同時「執行」，而是讓它們同時「**等待**」。

---
### 2.1 關鍵：等待 I/O 不需要 CPU

DB 查詢或 LLM call 的真正工作在**遠端 server** 完成，程式只是在等回應。

```mermaid
sequenceDiagram
    participant L as Event Loop
    participant A as Task A
    participant B as Task B
    participant OS as OS（epoll / kqueue / IOCP）
    L->>A: 執行
    A-->>L: 送出 request 後 await（讓出控制權）
    L->>B: 執行
    B-->>L: 送出 request 後 await（讓出控制權）
    L->>OS: 所有 task 都在等，監聽 socket
    OS-->>L: A 的 socket 有資料
    L->>A: resume，處理回應
    OS-->>L: B 的 socket 有資料
    L->>B: resume，處理回應
```

1. coroutine 執行到 `await` → 暫停，控制權交回 event loop。
2. event loop 立刻執行下一個 coroutine。
3. 全部都在等待時 → 透過 OS 監聽哪個 socket 有資料。
4. 哪個有回應 → resume 哪個 coroutine。

---
### 2.2 時間軸

```
Time →        0ms                 100ms      200ms          500ms
Event loop   |A1|B1|C1|---idle----|A2|-------|B2|-----------|C2|
              ↑ runs only one at a time; each piece takes only microseconds

A waits I/O      |=====100ms=====|
B waits I/O         |==========200ms==========|
C waits I/O            |=====================500ms=====================|
```

- `A1`：A 送出 request 後 `await`
- `A2`：A 收到回應後的處理
- CPU 上**永遠一個接一個**（A1 → B1 → C1），但**等待時間互相重疊**。
- 總耗時 ≈ **500ms**（最長的那個），而不是 100 + 200 + 500 = 800ms。

---
### 2.3 `gather` 實際做了什麼

- 內部把每個 coroutine 包成 Task（`ensure_future`），交給 event loop 排程，再等全部完成。
- `gather` **本身沒有平行執行能力**，只是讓多個 task 一起排隊、輪流推進。

---
### 2.4 驗證：印出執行順序

```python
import asyncio

async def work(name, delay):
    print(f"{name} start")
    await asyncio.sleep(delay)   # yields control here
    print(f"{name} end")

async def main():
    await asyncio.gather(work("A", 0.1), work("B", 0.2), work("C", 0.5))

asyncio.run(main())
```

輸出：

```
A start
B start
C start
A end
B end
C end
```

三個 `start` 先依序印出：每個 coroutine 一碰到 `await` 就讓出控制權。

---
### 2.5 concurrency vs parallelism

> 完整說明見 [01-concurrency-vs-parallelism.md](../01-foundations/01-concurrency-vs-parallelism.md)。

| | concurrency（asyncio） | parallelism（multiprocessing） |
|---|---|---|
| 意思 | 多個任務在同一段時間內**交錯推進** | 多個任務在同一瞬間**真的一起執行** |
| CPU 核心 | 1 個 thread 輪流跑 | 多核心同時跑 |
| 有效的工作 | I/O-bound（等待佔多數） | CPU-bound（計算佔多數） |

> [!tip] 推論
> - **CPU-bound 工作用 `gather` 沒有加速**：沒有等待可以重疊，只能一個算完再算下一個。
> - **coroutine 裡的 blocking code 會拖累全部**：它不讓出控制權，其他 task 只能乾等。

---

## 3. 常見 Bug：丟進 `gather` 前先 `await`

```python
# BUG: each call is awaited one by one (sequential), and gather
# then receives plain results instead of awaitables -> TypeError
results = await asyncio.gather(
    await search("Q1"),  # waits here first...
    await search("Q2"),  # ...then waits here
)

# FIX: pass the coroutine objects directly, without await
results = await asyncio.gather(
    search("Q1"),
    search("Q2"),
)
```

> [!warning] 兩個後果
> 1. 呼叫變成**逐一執行**，完全沒有 concurrency。
> 2. `gather` 收到的是結果而不是 awaitable，會拋出
>    `TypeError: An asyncio.Future, a coroutine or an awaitable is required`。

---

## 4. `return_exceptions`

| | `False`（預設） | `True` |
|---|---|---|
| 遇到 exception | 立刻往外拋 | 當成結果放進 list |
| 其他 task | 繼續在背景跑，**不會被 cancel** | 全部等完 |
| 成功的結果 | 呼叫者拿不到 | 保留 |
| 適用情境 | 缺一不可 | 部分結果仍有價值 |

---
### Demo 共用 helper

```python
import asyncio

async def work(name, delay, fail=False):
    await asyncio.sleep(delay)
    if fail:
        raise ValueError(f"{name} failed")
    print(f"  [{name}] finished after {delay}s")
    return name
```

---

### 4.1 `return_exceptions=False` 的兩個問題

以 map-reduce 場景為例（例如 500 個 batch 各打一次 LLM）：

1. **一顆老鼠屎壞一鍋**
   只要 1 個 call 因暫時性錯誤（timeout、429）失敗，整個流程就中斷，另外 499 個成功結果**全部丟掉**。
2. **孤兒 task 繼續燒錢**
   `gather` 拋錯時**不會 cancel** 其他 coroutine。它們變成沒人 await 的孤兒 task，在背景繼續呼叫 LLM、繼續計費。

```mermaid
sequenceDiagram
    participant M as main
    participant G as gather
    participant C as Task C
    M->>G: await gather(A, B, C)
    Note over G: 0.1s A 完成
    Note over G: 0.2s B 拋 ValueError
    G-->>M: 立刻拋出 ValueError
    Note over M: main 繼續往下走
    Note over C: 仍在背景執行（未被 cancel）
    C->>C: 0.5s 完成，結果沒人收
```

- B 一拋錯，`gather` 馬上結束，main 在 0.2 s 就收到 exception。
- C 沒有被取消，跑到 0.5 s 才完成，結果沒有人收。

#### Demo

```python
async def main():
    try:
        results = await asyncio.gather(
            work("A", 0.1),
            work("B", 0.2, fail=True),   # this one raises
            work("C", 0.5),              # slowest
        )
        print("results:", results)
    except ValueError as e:
        print(f"caught: {e}")

    print("--- main moved on ---")
    await asyncio.sleep(1)               # wait to see what happens to C

asyncio.run(main())
```

輸出：

```
  [A] finished after 0.1s
caught: B failed
--- main moved on ---
  [C] finished after 0.5s
```

> [!note] 重點
> B 失敗後 `gather` 已經拋錯，但 **C 仍然跑完**，而且它的結果沒人拿到。

---

### 4.2 `return_exceptions=True`

exception 會被當成普通結果放進 list，所有 task 都會跑完。

#### Demo

```python
async def main():
    results = await asyncio.gather(
        work("A", 0.1),
        work("B", 0.2, fail=True),
        work("C", 0.5),
        return_exceptions=True,
    )
    print("results:", results)

asyncio.run(main())
```

輸出：

```
  [A] finished after 0.1s
  [C] finished after 0.5s
results: ['A', ValueError('B failed'), 'C']
```

> [!warning] 記得逐一檢查結果
> exception 不會被拋出，必須自己檢查，否則錯誤會被**靜默吞掉**。

```python
for r in results:
    if isinstance(r, Exception):
        print(f"failed: {r!r}")      # log / retry
    else:
        print(f"ok: {r}")
```

---

### 4.3 怎麼選

| 需求 | 做法 |
|---|---|
| 部分結果有價值（如 map-reduce） | `return_exceptions=True` + 逐一檢查 |
| 缺一不可，且一失敗就要**停掉其他 task**（省錢） | `asyncio.TaskGroup`（Python 3.11+） |

```python
# TaskGroup: on first failure, remaining tasks are cancelled
try:
    async with asyncio.TaskGroup() as tg:
        ta = tg.create_task(work("A", 0.1))
        tb = tg.create_task(work("B", 0.2, fail=True))
        tc = tg.create_task(work("C", 0.5))   # cancelled when B fails
except* ValueError as eg:
    print(f"caught: {eg.exceptions}")
```

---

## Self-Test
1. `gather` 回傳 list 的順序由什麼決定？
2. `gather(await f(), await g())` 會發生什麼事？
3. `return_exceptions=False` 時，一個 task 失敗，其他 task 會怎樣？
4. 為什麼在 LLM 批次呼叫中，預設行為可能浪費成本？
5. 使用 `return_exceptions=True` 時，必須額外做什麼？
6. 想要「一失敗就取消其他 task」，應該用什麼？
7. event loop 一次只能跑一個 coroutine，為什麼 `gather` 仍能縮短總耗時？
8. 用 `gather` 同時跑三個 CPU-bound 計算，會變快嗎？

<details>
<summary>答案</summary>

1. 傳入順序，與完成先後無關。
2. `f()`、`g()` 依序執行，失去 concurrency；接著 `gather` 收到非 awaitable，拋出 `TypeError`。
3. 繼續在背景執行，不會被 cancel，結果也沒人接收。
4. 孤兒 task 仍在呼叫 LLM 並計費，而且已成功的結果全部丟失。
5. 逐一用 `isinstance(r, Exception)` 檢查結果，否則錯誤會被靜默吞掉。
6. `asyncio.TaskGroup`（Python 3.11+）。
7. 各 task 在 `await` 時讓出控制權，等待 I/O 的時間互相重疊；總耗時約等於最長的那個。
8. 不會；沒有等待可以重疊，只能逐一計算，應改用 multiprocessing。

</details>