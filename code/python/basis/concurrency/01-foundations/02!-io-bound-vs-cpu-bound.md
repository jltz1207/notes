---
title: IO-bound vs CPU-bound
aliases: [I/O-bound, CPU-bound, blocking]
tags: [python, concurrency, foundations]
created: 2026-09-18
related: ["[[Concurrency vs Parallelism]]", "[[GIL]]", "[[asyncio.to_thread]]"]
---

# I/O-bound vs CPU-bound

## TL;DR
- **I/O-bound**：大部分時間在**等**（網路、DB、檔案、LLM API）→ 用 concurrency（asyncio / threading）。
- **CPU-bound**：大部分時間在**算**（壓縮、影像處理、大量迴圈、數值計算）→ 用 parallelism（multiprocessing）。
- **blocking**：一個呼叫在完成前不交出控制權。它跟 I/O-bound 或 CPU-bound 無關，兩種都可能是 blocking。
- 選錯工具的後果：CPU-bound 丟給 asyncio，會**卡住整個 event loop**；`I/O-bound 用 multiprocessing，則是**浪費資源**`。

---

## 1. 怎麼判斷

問一句：**「這段時間 CPU 在忙嗎？」**

| | I/O-bound | CPU-bound |
|---|---|---|
| CPU 使用率 | 低（大部分時間閒置） | 接近 100%（單核心） |
| 瓶頸 | 外部系統的回應速度 | CPU 運算速度 |
| 典型例子 | HTTP request、DB query、讀檔、`time.sleep` | JSON 解析大檔、hash、圖片縮放、tokenize 大量文本 |
| 加更快的 CPU | 幾乎沒幫助 | 有幫助 |

```python
import time

# I/O-bound: CPU idles while waiting for the network
def io_task():
    time.sleep(1)          # stands in for requests.get(...)

# CPU-bound: CPU is busy the whole time
def cpu_task():
    total = 0
    for i in range(20_000_000):
        total += i * i
    return total
```

> [!tip] 實測
> 用 `time.perf_counter()` 量「wall time」，再用 `time.process_time()` 量「CPU time」。
> - CPU time ≪ wall time → I/O-bound
> - CPU time ≈ wall time → CPU-bound

---

## 2. 對應工具

```mermaid
flowchart TD
    Q{"工作大部分時間在？"}
    Q -->|"等 I/O"| IO{"有 async library 嗎？<br/>（httpx、asyncpg…）"}
    Q -->|"算"| CPU["multiprocessing /<br/>ProcessPoolExecutor"]
    IO -->|"有"| A["asyncio<br/>await client.get(...)"]
    IO -->|"沒有，只有 sync library"| T["threading /<br/>asyncio.to_thread"]
```

- 先分「等」還是「算」：算的工作要用 process，因為 thread 受 GIL 限制。
- 等 I/O 時再看有沒有 async library：有就用 `asyncio`，沒有才用 thread。

| 情境 | 工具 | 原因 |
|---|---|---|
| 大量 I/O，有 async library | `asyncio` | 最省資源，一條 thread 顧上千個連線 |
| I/O，但 library 只有 sync 版（`requests`、`boto3`） | `threading` / `to_thread` | blocking I/O 會釋放 GIL，thread 可重疊等待 |
| CPU-bound | `multiprocessing` / `ProcessPoolExecutor` | 繞過 GIL，真正用到多核心 |

---

## 3. blocking ≠ I/O-bound

「blocking」描述的是**呼叫方式**：呼叫方在結果回來之前不能做別的事。

| | blocking | non-blocking |
|---|---|---|
| I/O | `requests.get()`、`time.sleep()` | `await httpx.AsyncClient().get()`、`await asyncio.sleep()` |
| CPU | 任何純 Python 計算 | 不存在：計算本身必須佔用 CPU |

> [!warning] 對 event loop 來說，兩種 blocking 同樣致命
> 在 `async def` 內呼叫 `time.sleep(1)`（blocking I/O）或跑一個 1 秒的迴圈（CPU），event loop 都會卡住 1 秒，所有其他請求都在等。
> - blocking I/O → `asyncio.to_thread`
> - CPU → `ProcessPoolExecutor`，見 [[Process Pool and Workers]]

---

## 4. 混合型工作

真實的工作通常兩者都有，例如 RAG pipeline：

| 步驟 | 類型 |
|---|---|
| 呼叫 embedding API | I/O-bound |
| 查 vector DB | I/O-bound |
| 對 100 份文件做 chunking、tokenize | CPU-bound（量大時） |
| 呼叫 LLM | I/O-bound |

做法：I/O 的部分用 asyncio，CPU 的部分量小就忽略，量大就丟給 process pool。

---

## Self-Test
1. 一個 function 跑 2 秒，`process_time()` 只有 0.01 秒，它是哪一類？
2. 在 `async def` endpoint 內用 `requests.get()` 有什麼問題？它是 I/O-bound 還是 CPU-bound？
3. 為什麼 CPU-bound 工作用 threading 在 CPython 上通常不會變快？
4. 「non-blocking 的 CPU-bound 呼叫」存在嗎？

<details>
<summary>答案</summary>

1. I/O-bound：CPU 幾乎沒在工作，時間都花在等待。
2. 它是 I/O-bound，但呼叫方式是 blocking，會卡住 event loop；改用 `httpx.AsyncClient` 或 `asyncio.to_thread`。
3. GIL 限制同一時間只有一條 thread 執行 Python bytecode，計算無法重疊。
4. 不存在於同一條 thread 上：計算必須佔用 CPU。只能把它移到別的 thread 或 process，讓「呼叫方」不被卡住。

</details>
