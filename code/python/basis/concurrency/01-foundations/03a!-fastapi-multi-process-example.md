---
title: FastAPI process 模型與 request 分流
aliases: [uvicorn workers, SO_REUSEPORT, FastAPI 幾個 process]
tags: [python, fastapi, uvicorn, deployment, concurrency]
created: 2026-09-17
related: ["[[FastAPI 中的 thread 與 race condition]]", "[[asyncio.to_thread]]", "[[Event Loop vs asyncio]]"]
---

# FastAPI process 模型與 request 分流

## TL;DR
- 預設只有 **1 個 process**；多 process 要用 `--workers` 明確指定。
- `--workers 4` 實際會有 **5 個 process**：1 個父 process（只負責管理）+ 4 個 worker。
- 分流**不是由父 process 做的**，而是 **OS kernel** 在 accept 連線時挑一個 worker。
- 分流單位是 **TCP connection**，不是 request → keep-alive 會讓同一 client 一直落在同一個 worker。
- 每個 process 各有自己的 thread pool、DB 連線池、記憶體狀態，**設定值都要乘上 worker 數**。

---

## 1. 有幾個 process？

| 啟動方式 | process 數量 |
|---|---|
| `uvicorn app:app` | 1 |
| `uvicorn app:app --reload` | 2（1 reloader + 1 app） |
| `uvicorn app:app --workers 4` | 5（1 父 + 4 worker） |
| `gunicorn -k uvicorn.workers.UvicornWorker -w 4` | 5（1 master + 4 worker） |

> [!note]
> `--workers 4` 指的是「4 個**處理 request** 的 process」。
> 父 process 只負責 spawn 與監控子 process，**不處理 request**。

---
### 1.1 怎麼確認

```bash
ps -ef | grep uvicorn
pstree -p <parent_pid>
```

```python
import os

@app.get("/whoami")
async def whoami():
    return {"pid": os.getpid(), "ppid": os.getppid()}
```

多打幾次會看到 `pid` 在幾個值之間輪替、`ppid` 相同。
這也是驗證「in-memory 狀態不共享」最直接的方法（見 [[FastAPI 中的 thread 與 race condition]]）。

---

## 2. 分流機制：共用 listening socket

```mermaid
flowchart TB
    P["父 process<br/>bind :8000 → listen"]
    P -->|fork| W1["Worker 1<br/>accept()"]
    P -->|fork| W2["Worker 2<br/>accept()"]
    P -->|fork| W3["Worker 3<br/>accept()"]
    P -->|fork| W4["Worker 4<br/>accept()"]
    C["新連線"] --> K{"OS kernel<br/>挑一個 worker"}
    K --> W1
    K --> W2
    K --> W3
    K --> W4
```

1. 父 process 建立 socket、bind、listen。
2. fork 出 worker，每個 worker **繼承同一個 socket**，同時在 `accept()`。
3. 新連線進來時，**kernel** 決定交給哪個 worker。
4. 父 process 只監控 worker 是否存活，掛掉就重開。

> [!warning] 父 process 不是 load balancer
> request 完全不經過它，它沒有分流邏輯，也看不到流量。

---
### 2.1 與真正的 load balancer 比較

| | Nginx / ALB | uvicorn `--workers` |
|---|---|---|
| 分流者 | 獨立的程式 | OS kernel |
| 分流依據 | round-robin、least-conn，可設定 | kernel 內部排程，**無法控制** |
| 分流單位 | request（HTTP 層） | **connection**（TCP 層） |
| 可觀測性 | log、metrics、健康檢查 | 幾乎沒有 |

---
### 2.2 分流單位是 connection，不是 request

HTTP/1.1 預設 **keep-alive**，一條 TCP 連線會被重複使用。

- 同一 client 走同一條連線的多個 request → **一直落在同一個 worker**。
- 平均的是「連線數」，不是「request 數」。
- 少量 client 打大量 request 時，可能 4 個 worker 只有 1 個在忙。

> [!tip] 壓測時的常見誤判
> 看到 worker 負載嚴重不均，通常是 keep-alive 造成的，不是程式有問題。
> 想測出分散效果，壓測工具要開足夠多的連線。

---
### 2.3 分配不保證平均

- kernel 挑哪個 worker **沒有平均的承諾**。
- 早期實作有 thundering herd 問題：所有 worker 一起被喚醒，只有一個搶到連線。
- Linux 的 `SO_REUSEPORT` 讓每個 worker 各有自己的 accept queue，由 kernel 做 hash 分配，情況較好。

---

## 3. 每個 process 都有自己的一份

process 之間記憶體隔離，所以下列資源**都是 per-process**：

| 資源 | 每個 process 的設定 | 4 個 worker 的實際總量 |
|---|---|---|
| anyio threadpool（`def` endpoint） | 40 | 160 條 thread |
| asyncio default executor（`to_thread`） | `min(32, cpu_count + 4)` | ×4 |
| DB connection pool | `pool_size=10` | **40 條連線** |
| Redis 連線池 | `max_connections=20` | 80 條 |
| module-level 變數 / cache / `threading.Lock` | 各一份 | **互相看不見** |

> [!warning] 最常出事的是 DB 連線
> 以為只開 10 條，實際上是 40 條，很容易超過 SQL Server / PostgreSQL 的上限。
> 估算方式：**每個 process 的值 × worker 數**。

---

## 4. 部署慣例

### 4.1 容器環境：一個 container 一個 process

```dockerfile
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

在 Docker / Kubernetes / Cloud Run，慣例是靠**增加 container 數量**做 horizontal scaling，而不是在 container 內開多個 worker。

好處：crash 隔離、資源限制清楚、監控單純，分流交給真正的 load balancer。

---
### 4.2 完整架構

```mermaid
flowchart TB
    C["Client"] --> LB["Nginx / ALB / Ingress<br/>真正的 load balancer（跨機器）"]
    LB --> C1["Container 1<br/>uvicorn"]
    LB --> C2["Container 2<br/>uvicorn"]
    C1 --> K["kernel 分配到 worker<br/>（若有開 --workers）"]
    K --> EL["Event loop / threadpool<br/>（process 內部）"]
```

四個層級的分流，各司其職：

| 層級 | 誰負責 | 分的是什麼 |
|---|---|---|
| 跨機器 / 容器 | load balancer | request |
| process | OS kernel | connection |
| coroutine | event loop | `await` 之間的交錯 |
| thread | threadpool | sync 任務 |

---
### 4.3 該開幾個 worker？

- 起點：**CPU 核心數**；CPU-bound 較多時可用 `2 × 核心數 + 1`。
- 純 I/O-bound 且寫成 `async def` 時，單一 process 就能撐相當高的併發。
- **限制通常不是 CPU，而是 DB 連線上限與記憶體**（見 <u>Section 3</u>）。

---

## Self-Test
1. `uvicorn app:app --workers 4` 總共有幾個 process？父 process 負責什麼？
2. request 是由父 process 分流的嗎？實際上由誰決定？
3. uvicorn 的多 worker 分流，單位是 request 還是 connection？會造成什麼現象？
4. 壓測時發現只有一個 worker 在忙，最可能的原因是什麼？
5. `pool_size=10` 搭配 4 個 worker，實際會開幾條 DB 連線？
6. 為什麼容器環境慣例是一個 container 一個 process？
7. `SO_REUSEPORT` 解決了什麼問題？

<details>
<summary>答案</summary>

1. 5 個；父 process 負責建立 socket、fork 與監控 worker，不處理 request。
2. 不是；由 OS kernel 在 accept 連線時決定交給哪個 worker。
3. connection；keep-alive 會讓同一 client 的多個 request 一直落在同一個 worker，造成負載不均。
4. HTTP keep-alive 讓連線被重複使用，壓測工具開的連線數太少。
5. 40 條（10 × 4）。
6. crash 隔離、資源限制清楚、可觀測性好，分流交給真正的 load balancer。
7. 讓每個 worker 各有自己的 accept queue，由 kernel 做 hash 分配，緩解 thundering herd 與分配不均。

</details>
