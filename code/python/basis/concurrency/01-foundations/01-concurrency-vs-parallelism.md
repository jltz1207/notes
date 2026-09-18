---
title: Concurrency vs Parallelism
aliases: [concurrency, parallelism, 並發, 平行]
tags: [python, concurrency, foundations]
created: 2026-09-18
related: ["[[IO-bound vs CPU-bound]]", "[[Process vs Thread vs Coroutine]]", "[[asyncio.gather]]"]
---

# Concurrency vs Parallelism

## TL;DR
- **concurrency（並發）**：多個任務在**同一段時間**內交錯推進，任一瞬間可能只有一個在跑。
- **parallelism（平行）**：多個任務在**同一瞬間**真的一起執行，需要多個 CPU 核心。
- concurrency 處理的是「**很多事要管**」，parallelism 處理的是「**很多事要做**」。
- Python 中：asyncio、threading → concurrency；multiprocessing → parallelism。

---

## 1. 定義

> Concurrency is about *dealing with* lots of things at once.
> Parallelism is about *doing* lots of things at once. — Rob Pike

| | concurrency | parallelism |
|---|---|---|
| 核心問題 | 如何**組織**多個任務，讓等待時間不浪費 | 如何**同時執行**多個任務，縮短計算時間 |
| 需要多核心？ | 不需要，單核心也能做 | 需要 |
| 關鍵資源 | 等待時間（I/O） | CPU 時間 |
| Python 工具 | `asyncio`、`threading` | `multiprocessing`、`ProcessPoolExecutor` |

---

## 2. 時間軸比較

三個任務 A、B、C，各自「計算 → 等 I/O → 計算」：

```mermaid
gantt
    title Sequential / Concurrent / Parallel
    dateFormat X
    axisFormat %s

    section Sequential
    A :a1, 0, 3
    B :b1, 3, 6
    C :c1, 6, 9

    section Concurrent（1 core）
    A 計算 :0, 1
    B 計算 :1, 2
    C 計算 :2, 3
    A/B/C 等 I/O（重疊） :3, 5
    A/B/C 收尾 :5, 6

    section Parallel（3 cores）
    A on core 1 :0, 3
    B on core 2 :0, 3
    C on core 3 :0, 3
```

- **Sequential**：一個做完才開始下一個，總時間 = 加總。
- **Concurrent**：CPU 上仍是一個接一個，但**等待時間互相重疊**。
- **Parallel**：三個核心同時跑，連計算時間都重疊。

---

## 3. 比喻：廚房

| 情境 | 對應 |
|---|---|
| 一位廚師，同時顧三個鍋：下麵後趁等水滾切菜 | concurrency（單 thread、event loop） |
| 三位廚師，各自顧一個鍋 | parallelism（多 process） |
| 一位廚師、一個鍋，全程盯著等水滾 | sequential + blocking |

重點：一位廚師能顧三個鍋，是因為**大部分時間在等**。如果三道菜都要一直切（CPU-bound），一位廚師再怎麼切換也不會變快。

---

## 4. 兩者可以疊加

```mermaid
flowchart TB
    subgraph P1["Process 1（core 1）"]
        L1["Event loop<br/>管 1000 個連線"]
    end
    subgraph P2["Process 2（core 2）"]
        L2["Event loop<br/>管 1000 個連線"]
    end
    subgraph P3["Process 3（core 3）"]
        L3["Event loop<br/>管 1000 個連線"]
    end
```

- 每個 process 內用 asyncio 做 **concurrency**。
- process 之間在不同核心上 **parallel**。
- 這就是 `uvicorn --workers 3` 的模型，見 [[Process Pool and Workers]]。

---

## 5. 常見誤解

| 誤解 | 事實 |
|---|---|
| 「`asyncio.gather` 讓任務平行執行」 | 是 concurrent：event loop 一次只跑一個 coroutine，重疊的是等待 |
| 「開多條 thread 就能用滿多核心」 | CPython 有 GIL，同一時間只有一條 thread 執行 bytecode，見 [[GIL]] |
| 「concurrency 一定比 sequential 快」 | 只有在有等待可以重疊時才會快；純計算反而多了切換成本 |

---

## Self-Test
1. 單核心的機器上能做到 concurrency 嗎？parallelism 呢？
2. 為什麼 asyncio 屬於 concurrency 而不是 parallelism？
3. 三個各需 1 秒純計算的任務，用 `asyncio.gather` 跑總共要多久？
4. `uvicorn --workers 4` 同時用到了 concurrency 和 parallelism，各自在哪一層？

<details>
<summary>答案</summary>

1. concurrency 可以（靠切換）；parallelism 不行（需要多核心）。
2. event loop 在單一 thread 上輪流執行 coroutine，任一瞬間只有一個在跑，只是等待時間重疊。
3. 約 3 秒；沒有等待可以重疊，只能一個接一個算。
4. process 之間是 parallelism（分散到不同核心）；每個 process 內的 event loop 是 concurrency。

</details>
