---
title: gather 併發限流（Semaphore）
aliases: [asyncio.Semaphore, concurrency limit, 併發上限]
tags: [python, concurrency, asyncio, llm]
created: 2026-09-17
related: ["[[asyncio.gather]]", "[[asyncio.to_thread]]", "[[Python asyncio]]"]
---

# gather 併發限流（Semaphore）

## TL;DR
- `gather` **沒有併發上限**：傳入幾個 coroutine，就同時跑幾個。
- 批次呼叫 LLM / 外部 API 時，容易撞上 rate limit（429）。
- 用 `asyncio.Semaphore(N)` 包住 request，限制**同時最多 N 個**。
- Semaphore 限制的是**同時進行的數量**，不是**每分鐘的請求數**（RPM）。

---

## 1. 問題：`gather` 一次全開

```python
await asyncio.gather(*(self._llm.complete(...) for batch in batches))
```

---
### 1.1 發生了什麼

1. `*` unpacking 會**一次把 generator 取完**，產生所有 coroutine object。
2. `gather` 把每個 coroutine 包成 Task，**全部同時交給 event loop**。
3. 沒有任何節流：500 個 batch = **同時 500 個 LLM request**。

```mermaid
flowchart LR
    B["500 個 batch"] --> G["gather(*...)"]
    G -->|"同時 500 個 request"| API["LLM API"]
    API -->|"大量 429"| X["一批 request 失敗"]
```

- `gather` 沒有節流：500 個 batch 就是同時 500 個 request，直接撞上 rate limit。

---
### 1.2 後果

| 問題 | 說明 |
|---|---|
| 撞 rate limit | 大量 request 同時回傳 429 |
| 資源吃緊 | 短時間內開大量連線，記憶體與 socket 暴增 |
| 反而更慢 | 被限流後要等待、retry、backoff，總耗時比穩定送出更長 |
| 連帶失敗 | 預設 `return_exceptions=False`，一個 429 就讓整個 `gather` 拋錯（見 [[asyncio.gather]]） |

---

## 2. 解法：`asyncio.Semaphore`

### 2.1 概念

Semaphore 像一個**有 N 個位子的入口**：

- 進去時佔一個位子（`acquire`），出來時歸還（`release`）。
- 位子滿了，後來的 coroutine 在 `async with sem` 處**排隊等待**（不會卡住 event loop）。

```mermaid
flowchart LR
    Q["500 個 coroutine"] --> S{"Semaphore(10)<br/>剩餘位子？"}
    S -->|"有位子"| R["執行 LLM request<br/>（同時最多 10 個）"]
    S -->|"滿了"| W["在 async with sem 排隊"]
    R -->|"完成，歸還位子"| S
    W -.->|"有人釋放"| S
    R --> API["LLM API"]
```

- 進入的條件是有沒有空位：最多 10 個在執行，其他的排隊。
- 每完成一個就空出一個位子，所以同時的 request 數始終不超過 10。

---
### 2.2 實作

```python
import asyncio

class Summarizer:
    def __init__(self, llm, max_concurrency: int = 10):
        self._llm = llm
        self._sem = asyncio.Semaphore(max_concurrency)  # at most N in flight

    async def _guarded(self, prompt: str) -> str:
        async with self._sem:          # wait here if all slots are taken
            return await self._llm.complete(prompt)

    async def _map(self, query: str, batches: list) -> list[str]:
        return await asyncio.gather(
            *(self._guarded(_build_map_prompt(query, batch)) for batch in batches)
        )
```

> [!note] 改動重點
> - Semaphore 放在 `self._sem`，和使用它的 method 放在一起，避免 module-level 全域變數。
> - `gather` 本身就回傳 `list`，不需要再包 `list()`。
> - `async with` 只包住 **request 本身**；建立 prompt 等不需要限流的工作放在外面。

> [!warning] Python 版本
> 3.10 起 `Semaphore` 在第一次使用時才綁定 event loop，可以在 `__init__` 建立。
> 3.9 以前若在 loop 外建立，可能因綁到不同 loop 而出錯，應在 async 函式內建立。

---
### 2.3 Demo：驗證同時數量

```python
import asyncio
import time

running = 0
peak = 0

async def fake_llm(i):
    global running, peak
    running += 1
    peak = max(peak, running)
    await asyncio.sleep(0.5)          # simulate LLM latency
    running -= 1
    return f"r{i}"

async def no_limit(n):
    return await asyncio.gather(*(fake_llm(i) for i in range(n)))

async def with_limit(n, limit):
    sem = asyncio.Semaphore(limit)

    async def guarded(i):
        async with sem:
            return await fake_llm(i)

    return await asyncio.gather(*(guarded(i) for i in range(n)))

async def main():
    global peak
    for label, coro in [
        ("no limit", no_limit(50)),
        ("Semaphore(10)", with_limit(50, 10)),
    ]:
        peak = 0
        t = time.perf_counter()
        results = await coro
        print(f"{label:14} peak={peak:>2}  time={time.perf_counter() - t:.1f}s  "
              f"results[:3]={results[:3]}")

asyncio.run(main())
```

輸出：

```
no limit       peak=50  time=0.5s  results[:3]=['r0', 'r1', 'r2']
Semaphore(10)  peak=10  time=2.5s  results[:3]=['r0', 'r1', 'r2']
```

- **peak**：同時進行的最大數量，從 50 降到 10。
- **time**：50 ÷ 10 × 0.5s ≈ 2.5s。單看耗時較長，但實際上不會撞到 429，整體通常更穩定、更快。
- **結果順序**：仍依傳入順序回傳，Semaphore 不影響 `gather` 的順序保證。

---

## 3. 延伸注意事項

### 3.1 Semaphore ≠ RPM 限制

| 限制類型 | 意思 | 工具 |
|---|---|---|
| 併發數（concurrency） | 同時進行中的 request 數量 | `asyncio.Semaphore` |
| 速率（RPM / TPM） | 每分鐘的 request 數或 token 數 | token bucket，例如 `aiolimiter` |

若每個 request 很快完成，`Semaphore(10)` 一分鐘內仍可能送出數百個 request，照樣超過 RPM。
LLM API 通常**兩種限制都有**，必要時兩者並用：

```python
from aiolimiter import AsyncLimiter

rate = AsyncLimiter(max_rate=60, time_period=60)   # 60 requests per minute
sem = asyncio.Semaphore(10)

async def guarded(prompt):
    async with sem, rate:
        return await llm.complete(prompt)
```

---
### 3.2 仍然需要 retry

限流只能**降低** 429 的機率，不能保證不發生。建議：

- 對 429 / timeout 做 **exponential backoff retry**（例如 `tenacity`，或 LLM SDK 內建的 `max_retries`）。
- 搭配 `return_exceptions=True`，避免單一失敗丟掉全部結果（見 [[asyncio.gather]]）。

---
### 3.3 Task 仍然是一次全部建立

Semaphore 只限制「同時執行 request」的數量，`gather` 仍會**一次建立全部 Task**。

- 數百到數千個：通常沒問題。
- 數十萬個：記憶體負擔明顯，改用 `asyncio.Queue` + 固定數量 worker，或把資料分段處理。

---
### 3.4 選多大的 N？

- 參考 API provider 的 rate limit 文件，從保守的值開始（例如 5–10）。
- 觀察 429 比例與總耗時再調整。
- 建議做成**可設定的參數**（例如 `max_concurrency`），不要寫死。

---

## Self-Test
1. `gather(*(f(x) for x in items))` 會同時執行多少個 `f`？
2. `*` unpacking 對 generator 做了什麼？
3. `Semaphore(10)` 的第 11 個 coroutine 會發生什麼事？會卡住 event loop 嗎？
4. 加了 Semaphore 後，`gather` 回傳的順序會改變嗎？
5. 用了 `Semaphore(10)`，為什麼仍可能超過 API 的 RPM 限制？
6. 為什麼 `async with sem` 只應該包住 request 本身？
7. 有 Semaphore 之後，還需要 retry 嗎？

<details>
<summary>答案</summary>

1. `items` 有幾個就同時執行幾個，沒有上限。
2. 一次把 generator 取完，產生所有 coroutine object。
3. 在 `async with sem` 處等待，直到有位子釋放；等待是 non-blocking，event loop 會繼續跑其他 task。
4. 不會，仍依傳入順序回傳。
5. Semaphore 只限制同時進行的數量；若 request 很快完成，單位時間內的總請求數仍可能很高。需要搭配 RPM 限制（如 `aiolimiter`）。
6. 限流的目的是保護下游 API；把不需要限流的工作包進去，只會白白佔用位子、拖慢整體速度。
7. 需要。限流只能降低 429 機率，仍應搭配 backoff retry 與 `return_exceptions=True`。

</details>