---
title: Race Condition and Lock
aliases: [race condition, threading.Lock, RLock, thread-safe, asyncio.Lock]
tags: [python, concurrency, threading]
created: 2026-09-18
related: ["[[Thread Basics]]", "[[GIL]]", "[[Process vs Thread vs Coroutine]]"]
---

# Race Condition and Lock

## TL;DR
- **race condition**：結果取決於多條 thread 的**執行先後**，而這個順序無法預測。
- 典型模式：**讀取 → (被切走) → 寫回**（read-modify-write），導致更新遺失。
- 解法優先順序：**不共享狀態（stateless）** > **thread-safe 結構（`queue.Queue`）** > **`threading.Lock`**。
- `with lock:` 包住的區塊稱為 **critical section**，同一時間只有一條 thread 能進入。
- asyncio 也有 race condition：只要「讀取 → **`await`** → 寫回」跨過 `await`，就需要 `asyncio.Lock`。

---

## 1. 問題重現

```python
import threading
import time

balance = 0

def deposit():
    global balance
    current = balance          # 1. read
    time.sleep(0.001)          # 2. thread switch happens here
    balance = current + 1      # 3. write back a stale value

threads = [threading.Thread(target=deposit) for _ in range(100)]
for t in threads:
    t.start()
for t in threads:
    t.join()

print(balance)   # expected 100, got something like 15
```

```mermaid
sequenceDiagram
    participant T1 as Thread 1
    participant V as balance
    participant T2 as Thread 2
    T1->>V: read → 0
    Note over T1: 被切走
    T2->>V: read → 0
    T2->>V: write 1
    T1->>V: write 1（覆蓋 T2 的結果）
    Note over V: 兩次存款，結果只 +1
```

- 問題出在 T1 讀完、還沒寫回時被切走，T2 讀到的也是 0。
- 兩邊都寫 1，後寫的蓋掉先寫的，少算了一次存款。

> [!note] 為什麼 demo 要加 `sleep`？
> 在較新的 CPython（3.10+）上，tight loop 裡的 `counter += 1` 很少出錯：實測 4 條 thread 各加 100 萬次，結果仍是 4,000,000。
> 這**不代表它是 thread-safe**。thread 切換點是 interpreter 的實作細節，版本、負載或 free-threaded build 都可能改變它。
> `sleep` 只是讓切換必然發生在「讀」和「寫」之間，好把問題重現出來。

`oop-fundamentals/decorators.md` 裡的 `@lru_cache` + 共享變數 demo，也是同一個 read-modify-write 模式。

---

## 2. 解法：`threading.Lock`

- 當鎖被佔用時，`with self._lock` 這行不會失敗也不會跳過，而是**讓這條 thread 停在原地等**，直到前一個持有者釋放。

![Thread B 執行 with self._lock 的流程：acquire() 檢查鎖是否空閒；空閒就直接進入，約數微秒；被佔用就由 OS 掛起（不吃 CPU、放開 GIL），等 A 釋放後喚醒、取得鎖再繼續](images/lock-acquire-flow.png)

`acquire()` 不是 busy loop。OS 會把這條 thread 移出可執行佇列，直到被喚醒為止。所以等待中的 thread：

#### 等待期間發生什麼
- 不消耗 CPU
- **不持有 GIL**，其他 thread 可以正常執行
- 醒來的順序不保證公平，不是先到先得

---

```python
lock = threading.Lock()

def deposit_safe():
    global balance
    with lock:                  # acquire; released automatically on exit
        current = balance
        time.sleep(0.001)
        balance = current + 1

# ... run 100 threads -> balance == 100
```

```mermaid
sequenceDiagram
    participant T1 as Thread 1
    participant L as Lock
    participant T2 as Thread 2
    T1->>L: acquire ✅
    T2->>L: acquire ⏳（等待）
    Note over T1: read → 0, write 1
    T1->>L: release
    L-->>T2: acquire ✅
    Note over T2: read → 1, write 2
    T2->>L: release
```

- T2 要等 T1 `release` 之後才能讀，所以讀到的是 1，不是 0。
- Lock 保護的是「讀 + 寫」整段，不是只有寫。

| 寫法 | 說明 |
|---|---|
| `with lock:` | 推薦；即使 exception 也會 release |
| `lock.acquire()` / `lock.release()` | 手動，忘記 release（或中途 raise）會造成 deadlock |
| `lock.acquire(timeout=1)` | 回傳 `False` 表示逾時沒拿到 |

> [!tip] critical section 越小越好
> lock 範圍內的程式碼會被**序列化**（一次一條 thread）。不要把 I/O 或耗時工作包進去，只包住「讀取 → 修改 → 寫回」這一段。

---

## 3. `Lock` vs `RLock`

```python
lock = threading.Lock()

def outer():
    with lock:
        inner()        # deadlock: the same thread tries to acquire again

def inner():
    with lock:
        ...
```

| | `Lock` | `RLock`（reentrant lock） |
|---|---|---|
| 同一條 thread 重複 acquire | **deadlock** | 可以，內部計數 |
| release 次數 | 1 次 | 與 acquire 次數相同 |
| 效能 | 較快 | 稍慢 |
| 適用 | 一般情況 | 會遞迴呼叫、或 method 之間互相呼叫且都要 lock |

---

## 4. deadlock

兩條 thread 各持有一把 lock，又都在等對方的 lock：

```mermaid
flowchart LR
    T1["Thread 1<br/>持有 Lock A"] -->|"等待"| B["Lock B"]
    T2["Thread 2<br/>持有 Lock B"] -->|"等待"| A["Lock A"]
    A -.-> T1
    B -.-> T2
```

避免方式：
- **固定取得順序**：所有 thread 都先拿 A 再拿 B。
- 盡量只用**一把** lock。
- 用 `acquire(timeout=...)` 偵測，而不是永遠等待。

---

## 5. 避免 race condition 的策略

| 策略 | 做法 | 範例 |
|---|---|---|
| 1. stateless（最佳） | 不共享可變狀態，每個 request 用自己的資料 | FastAPI 的 dependency 每次回傳新物件 |
| 2. thread-safe 結構 | 用本身就安全的結構溝通 | `queue.Queue` |
| 3. lock | 保護必須共享的狀態 | cache、counter、connection 管理 |
| 4. 不可變資料 | 只讀的設定物件 | `frozen=True` 的 dataclass、Pydantic model |

這也是 FastAPI singleton 的核心問題：singleton 被所有 request 的 thread 共用，只要它有可變狀態就要處理 race condition，見 `code/python/fastapi/patterns/singleton-race-conditions.md`。

---

## 6. asyncio 裡的 race condition

coroutine 只在 `await` 切換，所以**沒有 `await` 的區塊不會被打斷**：

```python
# Safe in asyncio: no await between read and write
async def deposit():
    global balance
    balance += 1
```

但只要中間有 `await`，其他 coroutine 就可能插進來：

```python
lock = asyncio.Lock()

async def deposit_with_io():
    global balance
    async with lock:                 # needed because of the await below
        current = balance
        await asyncio.sleep(0.001)   # other coroutines run here
        balance = current + 1
```

| | `threading.Lock` | `asyncio.Lock` |
|---|---|---|
| 用在哪 | 多 thread | 同一個 event loop 內的多個 coroutine |
| 等待時 | 阻塞 thread | `await`，讓出控制權給其他 coroutine |
| 可以混用嗎 | 在 coroutine 內用 `threading.Lock` 等待會**卡住 event loop** | 不能跨 thread 使用 |

---

## Self-Test
1. 什麼是 read-modify-write？為什麼它容易出現 race condition？
2. 在 CPython 3.12 上跑 `counter += 1` 沒出錯，代表它是 thread-safe 嗎？
3. 為什麼 critical section 要盡量小？
4. 同一條 thread 對 `Lock` 連續 `acquire()` 兩次會怎樣？`RLock` 呢？
5. 下面的 coroutine 需要 lock 嗎？`async def f(): global n; x = n; await g(); n = x + 1`
6. 避免 race condition 的最佳策略是什麼？

<details>
<summary>答案</summary>

1. 讀取值 → 計算 → 寫回。若在讀取與寫回之間被切走，其他 thread 的更新會被舊值覆蓋。
2. 不代表；只是切換點剛好沒落在中間。它仍不是原子操作，行為可能隨版本或負載改變。
3. lock 內的程式碼一次只能有一條 thread 執行，範圍越大，並發性越差。
4. `Lock`：deadlock（自己等自己）。`RLock`：可以，但需 release 相同次數。
5. 需要；讀取和寫回之間有 `await`，其他 coroutine 可能在中間修改 `n`，應使用 `asyncio.Lock`。
6. 不共享可變狀態（stateless）。

</details>
