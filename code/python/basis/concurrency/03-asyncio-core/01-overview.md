# Python asyncio

## TL;DR
- `asyncio` = Python 標準庫的 **concurrent（並發）** 框架，以 **single thread + event loop** 處理大量 I/O-bound 任務。
- `asyncio.to_thread()` = 把 **blocking 的 sync function** 丟到 worker thread 執行，讓 event loop 不被卡住。

---

## 1. 核心概念

| 概念 | 說明 |
|---|---|
| **coroutine** | `async def` 定義的 function；呼叫後只回傳 coroutine object，不會立即執行 |
| **`await`** | 暫停目前 coroutine、交回控制權給 event loop，結果就緒後從原處繼續 |
| **event loop** | 排程中心：決定下一個執行的 coroutine，並監聽 I/O 是否就緒 |
| **Task** | `asyncio.create_task()` 包裝的 coroutine，交給 event loop 在背景排程 |

---
### 運作原理
- **cooperative multitasking（協作式多工）**：coroutine 必須在 `await` 時主動讓出控制權。
- 等待 I/O 時不佔 CPU → 單一 thread 可處理成千上萬個連線。

```mermaid
sequenceDiagram
    participant L as Event Loop
    participant A as Coroutine A
    participant B as Coroutine B
    L->>A: run
    A-->>L: await sleep(2)（讓出控制權）
    L->>B: run
    B-->>L: await sleep(1)（讓出控制權）
    Note over L: 監聽 I/O / timer
    L->>B: 1s 後 resume
    B-->>L: return "B"
    L->>A: 2s 後 resume
    A-->>L: return "A"
```

- A 先開始，但 B 先完成：完成順序看等待時間，不看啟動順序。
- 兩個 sleep 重疊，所以總時間約 2 秒，不是 3 秒。

---
### 範例
```python
import asyncio

async def fetch(name, delay):
    print(f"start {name}")
    await asyncio.sleep(delay)   # non-blocking wait
    print(f"end {name}")
    return name

async def main():
    results = await asyncio.gather(
        fetch("A", 2),
        fetch("B", 1),
    )
    print(results)  # total ~2s, not 3s

asyncio.run(main())
```

---

## 2. asyncio vs threading vs multiprocessing

> 三者的底層差異（preemptive vs cooperative、memory 模型）見 [03!-process-thread-coroutine.md](../01-foundations/03!-process-thread-coroutine.md)。

| | asyncio | threading | multiprocessing |
|---|---|---|---|
| 適合 | 大量 I/O-bound | 少量 I/O-bound、blocking library | CPU-bound |
| 切換方式 | `await` 時主動切換 | OS 搶佔式切換 | 獨立 process |
| 資源消耗 | 最低 | 中 | 高 |
| 受 GIL 影響 | 不適用（單 thread） | 是 | 否 |

---
## 3. 常見陷阱

1. **在 coroutine 內呼叫 blocking function**（`time.sleep`、`requests.get`）→ 卡住整個 event loop。
   - 解法：改用 async library（`httpx`、`aiohttp`），或用 `asyncio.to_thread`。
2. **忘記 `await`** → coroutine 不會執行，出現 `RuntimeWarning: coroutine was never awaited`。
3. **async 會傳染** → 呼叫鏈中一層是 async，往上的呼叫者通常也要 async。

---

## 4. 生態系
建立在 asyncio 之上：[[FastAPI]]、[[LangChain]] async API、[[SQLAlchemy async]]、`httpx`、`aiohttp`。

---

## Self-Test
1. 呼叫 `async def` function 但沒有 `await`，會發生什麼事？
2. 為什麼 asyncio 用單一 thread 也能同時處理大量連線？
3. 在 FastAPI 的 `async def` endpoint 內呼叫 `requests.get()` 有什麼問題？如何修正？
4. `asyncio.to_thread` 能加速 CPU-bound 運算嗎？為什麼？
5. 對 `to_thread` 產生的 task 呼叫 `cancel()`，thread 內的 function 會停止嗎？
6. `asyncio.gather(fetch("A", 2), fetch("B", 1))` 總耗時約多少？為什麼？

<details>
<summary>答案</summary>

1. 只會建立 coroutine object，不會執行；Python 發出 `RuntimeWarning`。
2. 採 cooperative multitasking，任務等待 I/O 時讓出控制權，不佔 CPU。
3. `requests` 是 blocking，會卡住 event loop；改用 `httpx.AsyncClient` 或 `asyncio.to_thread`。
4. 不能；thread 受 GIL 限制，應改用 `ProcessPoolExecutor`。
5. 不會；只是 `await` 端被取消，thread 仍會跑完。
6. 約 2 秒；兩個任務並發執行，總耗時取決於最長的那個。

</details>