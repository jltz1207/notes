---
title: Process vs Thread vs Coroutine
aliases: [process, thread, coroutine, preemptive, cooperative]
tags: [python, concurrency, foundations, threading, asyncio]
created: 2026-09-18
related: ["[[Concurrency vs Parallelism]]", "[[GIL]]", "[[Python asyncio]]", "[[Thread Basics]]"]
---

# Process vs Thread vs Coroutine

## TL;DR
- **process**：OS 分配的獨立執行單位，擁有**自己的 memory 空間**；彼此隔離，溝通要靠 IPC。
- **thread**：process 內的執行單位，**共享 process 的 memory**；由 OS **搶佔式**（preemptive）排程。
- **coroutine**：一條 thread 內、由 event loop 管理的可暫停函式；只在 `await` 時**主動讓出（cooperative）**。
- 由重到輕：process ⊃ thread ⊃ coroutine。

---

## 1. 結構關係
```
Process A                          Process B
├── main thread                    ├── main thread
├── worker thread A-1              ├── worker thread B-1
└── worker thread A-2              └── worker thread B-2
    ↑                                  ↑
  共用 A 的記憶體                    共用 B 的記憶體
                  ✕ 兩邊互不相通
```
- thread 屬於它所在的 process，不會跨 process 存在或共用
- 每一個process 也有自己的 thread pool (當中有thread workers)
- thread 內部的執行是 sync 的：由上往下一行一行跑，碰到 blocking call 就停在那裡等，等完才執行下一行
- 但多條 thread 之間是 async（非同步）的：它們各自獨立推進，誰先誰後由 OS 決定，彼此沒有先後保證

```mermaid
flowchart TB
    subgraph OS["Operating System"]
        subgraph P1["Process A（獨立 memory）"]
            direction TB
            subgraph T1["Main thread"]
                EL["Event loop"]
                C1["coroutine 1"]
                C2["coroutine 2"]
                C3["coroutine 3"]
                EL --- C1 & C2 & C3
            end
            T2["Worker thread 1"]
            T3["Worker thread 2"]
            HEAP[("Shared heap<br/>全 process 共用")]
            T1 & T2 & T3 -.-> HEAP
        end
        subgraph P2["Process B（獨立 memory）"]
            T4["Main thread"]
        end
    end
    P1 <-->|"IPC（pipe、queue、socket）"| P2
```
- event loop 只用一條 thread 做排程和執行 coroutine；blocking 的工作交給旁邊的 worker thread

---

## 2. 比較

| | process | thread | coroutine |
|---|---|---|---|
| 誰來排程 | OS | OS | event loop（使用者空間） |
| 切換方式 | preemptive | preemptive | cooperative（`await`） |
| memory | 各自獨立 | 共享同一 process | 共享同一 thread |
| 建立成本 | 高（~ms，需複製或重新載入 interpreter） | 中（每條 thread 有自己的 stack，常見預設 ~8MB 虛擬空間） | 極低（~KB 的 Python 物件） |
| 可同時存在的數量 | 數十 | 數百～數千 | 數十萬 |
| 資料共享 | 需 IPC，資料要 pickle | 直接共享，需要 lock | 直接共享，`await` 之間不會被打斷 |
| 受 GIL 限制 | 否（各自有 GIL） | 是 | 不適用（本來就單 thread） |
| Python 工具 | `multiprocessing` | `threading` | `asyncio` |

---

## 3. preemptive vs cooperative

這是 thread 和 coroutine 最本質的差異。

```mermaid
sequenceDiagram
    participant OS as OS scheduler
    participant T1 as Thread 1
    participant T2 as Thread 2
    Note over OS,T2: Preemptive：OS 隨時可以打斷
    OS->>T1: run
    OS-->>T1: 時間到，強制暫停（可能在任何一行）
    OS->>T2: run
    OS-->>T2: 強制暫停
    OS->>T1: resume
```

- T1、T2 沒有主動讓出，是 OS 在任意一行把它們停下來。
- 所以共用的資料可能改到一半就被切走，需要 lock。

```mermaid
sequenceDiagram
    participant L as Event loop
    participant A as Coroutine A
    participant B as Coroutine B
    Note over L,B: Cooperative：只有在 await 時才交出控制權
    L->>A: run
    A-->>L: await（自願讓出）
    L->>B: run
    B-->>L: await（自願讓出）
    L->>A: resume
```

- 每次切換都是 coroutine 自己 `await` 之後才發生。
- 反過來說，不 `await` 就不會讓出，會卡住整個 event loop。

| | preemptive（thread） | cooperative（coroutine） |
|---|---|---|
| 切換點 | 任何地方，無法預測 | 只在 `await` |
| race condition | 容易發生，共享資料需要 lock | `await` 之間的程式碼是原子的，較少需要 lock |
| 一個任務不讓出會怎樣 | OS 仍會切走，其他 thread 照跑 | **整個 event loop 卡死** |

> [!tip] 各有代價
> - thread：不用改寫程式碼，但要小心 race condition。見 [[Race Condition and Lock]]。
> - coroutine：切換可預測、成本低，但**每個人都要守規矩**，任何 blocking 呼叫都會拖垮全部。

---

## 4. 在 Python 中怎麼看到它們

```python
import asyncio, os, threading

async def show():
    print("pid:", os.getpid())                       # process
    print("thread:", threading.current_thread().name) # thread
    print("task:", asyncio.current_task().get_name()) # coroutine wrapped in a Task

asyncio.run(show())
# pid: 12345
# thread: MainThread
# task: Task-1
```

---

## 5. 選擇指南

| 需求 | 選擇 |
|---|---|
| 上千個並發的網路連線 | coroutine（asyncio） |
| 呼叫只有 sync 版本的 blocking library | thread（`to_thread`、`ThreadPoolExecutor`） |
| CPU 密集計算要用滿多核心 | process（`ProcessPoolExecutor`） |
| 需要隔離（一個 crash 不影響其他） | process |

---

## Self-Test
1. 兩條 thread 可以直接讀寫同一個 Python list 嗎？兩個 process 呢？
2. 為什麼 coroutine 較少需要 lock？什麼情況下還是需要？
3. 一個 coroutine 內有 `while True: pass`，會發生什麼事？換成 thread 呢？
4. 為什麼 asyncio 可以開 10 萬個 coroutine，卻很難開 10 萬條 thread？

<details>
<summary>答案</summary>

1. thread 可以（共享 memory，但要注意 race condition）；process 不行，要透過 IPC 傳送 pickle 後的資料。
2. coroutine 只在 `await` 切換，兩個 `await` 之間的程式碼不會被打斷。但如果「讀取 → `await` → 寫回」跨越了 `await`，其他 coroutine 可能在中間修改資料，此時仍需 `asyncio.Lock`。
3. coroutine：永不讓出，整個 event loop 卡死。thread：OS 仍會切換，其他 thread 可以繼續跑（雖然會搶 GIL）。
4. 每條 thread 有自己的 OS stack 和 kernel 資源；coroutine 只是一個小的 Python 物件。

</details>
