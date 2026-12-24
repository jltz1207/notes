---
title: GIL
aliases: [Global Interpreter Lock, free-threading, PEP 703]
tags: [python, concurrency, foundations, threading]
created: 2026-09-18
related: ["[[IO-bound vs CPU-bound]]", "[[Process vs Thread vs Coroutine]]", "[[asyncio.to_thread]]", "[[Process Pool and Workers]]"]
---

# GIL（Global Interpreter Lock）

## TL;DR
- GIL 是 CPython 的一把全域 lock：**同一時間只有一條 thread 能執行 Python bytecode**。
- **blocking I/O 會釋放 GIL** → 多 thread 對 I/O-bound 工作**有效**。
- **純 Python 計算不會主動釋放 GIL** → 多 thread 對 CPU-bound 工作**無效**，要用 multiprocessing。
- GIL **不等於 thread-safe**：`x += 1` 這種複合操作仍可能被打斷。
- Python 3.13 起有實驗性的 **free-threaded build**（無 GIL，PEP 703），3.14 轉為正式支援，但仍**不是預設**。

---

## 1. 為什麼有 GIL

CPython 用 **reference counting** 管理 memory：每個物件都有一個計數器，歸零就釋放。

- 如果多條 thread 同時修改計數器而沒有保護 → 計數錯誤 → memory leak 或 use-after-free。
- 為每個物件加 lock 成本太高，所以 CPython 選擇**一把大 lock 保護整個 interpreter**。
- 好處：單 thread 程式快、C extension 容易寫。代價：thread 無法平行執行 Python code。

---

## 2. GIL 何時被釋放

```mermaid
sequenceDiagram
    participant T1 as Thread 1
    participant G as GIL
    participant T2 as Thread 2
    T1->>G: acquire
    Note over T1: 執行 Python bytecode
    T1->>G: release（呼叫 socket.recv，進入 blocking I/O）
    T2->>G: acquire
    Note over T2: 執行 Python bytecode
    Note over T1: 在 OS 層等網路（不需要 GIL）
    T2->>G: release（switch interval 到，且 T1 在等）
    T1->>G: acquire（資料回來了）
```

- 同一時間只有一條 thread 拿著 GIL 執行 bytecode。
- T1 等網路時會先放掉 GIL，所以 T2 可以在這段時間執行。

| 情況 | 釋放 GIL？ |
|---|---|
| blocking I/O：`socket`、檔案讀寫、`time.sleep` | ✅ |
| 部分 C extension 的重計算：NumPy、`hashlib`（大資料）、`zlib` | ✅（由 extension 自行釋放） |
| 其他 thread 在等，而目前 thread 已跑超過 **switch interval** | ✅（被要求交出） |
| 純 Python 迴圈、運算 | ❌（只在 switch interval 時被迫交出） |

```python
import sys
print(sys.getswitchinterval())   # 0.005 -> 5ms by default
```

---

## 3. 實際影響

```python
import time
from concurrent.futures import ThreadPoolExecutor

def io_task(_):
    time.sleep(1)                 # releases the GIL

def cpu_task(_):
    return sum(i * i for i in range(10_000_000))  # holds the GIL

for fn in (io_task, cpu_task):
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fn, range(4)))
    print(fn.__name__, round(time.perf_counter() - start, 2))

# io_task  ~1.0   <- 4 waits overlap
# cpu_task ~4x one task  <- no speedup, runs one at a time
```

| 工作類型 | 4 條 thread 的效果 |
|---|---|
| I/O-bound | 約 4 倍快（等待重疊） |
| CPU-bound（純 Python） | 沒有加速，甚至因切換變慢 |
| CPU-bound（NumPy 等會釋放 GIL 的 C 程式碼） | 可能加速 |

---

## 4. GIL ≠ thread-safe

GIL 保證的是「一次只有一條 thread 執行 bytecode」，**不保證一段 Python code 不被打斷**。

```python
counter += 1
# roughly compiles to:
#   LOAD  counter
#   ADD   1
#   STORE counter
# A thread switch can happen between LOAD and STORE.
```

所以共享可變資料仍需要 `threading.Lock`，見 [[Race Condition and Lock]]。

---

## 5. 繞過 GIL 的方法

| 方法 | 說明 |
|---|---|
| `multiprocessing` / `ProcessPoolExecutor` | 每個 process 有自己的 interpreter 和 GIL；最常用。見 [[Process Pool and Workers]] |
| 使用會釋放 GIL 的 C extension | NumPy、pandas 的部分操作、Cython 的 `nogil` |
| free-threaded CPython（`python3.13t` 等） | 編譯時移除 GIL；3.13 為實驗性，3.14 正式支援但非預設，部分 C extension 尚未相容 |
| subinterpreters | 每個 subinterpreter 有自己的 GIL；3.14 起有 `concurrent.interpreters` module 與 `InterpreterPoolExecutor` |

```python
import sys
# Python 3.13+: check whether the GIL is active at runtime
print(sys._is_gil_enabled())
```

> [!note] 對日常 Web / LLM 開發的意義
> FastAPI、LLM API 呼叫幾乎都是 I/O-bound，GIL 通常**不是瓶頸**。
> 真正需要擔心 GIL 的，是在 request 中做大量純 Python 計算的情況。

---

## Self-Test
1. 為什麼 CPython 需要 GIL？
2. 4 條 thread 同時 `requests.get()`，會因為 GIL 而變成一個接一個嗎？
3. 有 GIL 的情況下，兩條 thread 同時 `counter += 1` 為什麼仍可能出錯？
4. CPU-bound 的純 Python 計算要用滿 4 核心，該用什麼？
5. `sys.getswitchinterval()` 的作用是什麼？

<details>
<summary>答案</summary>

1. 保護 reference counting 等 interpreter 內部狀態，避免多 thread 同時修改造成 memory 錯誤。
2. 不會；blocking I/O 等待時會釋放 GIL，四個等待可以重疊。
3. `+=` 由多個 bytecode 組成，thread 可能在讀取後、寫回前被切走，導致更新遺失。
4. `multiprocessing` 或 `ProcessPoolExecutor`（或 free-threaded build，但需確認 library 相容性）。
5. 設定持有 GIL 的 thread 在有其他 thread 等待時，最多能跑多久就要被要求交出 GIL（預設 5ms）。

</details>
