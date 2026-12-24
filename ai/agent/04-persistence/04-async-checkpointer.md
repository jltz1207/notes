---
title: Async Checkpointer 的優勢
aliases: [AsyncPostgresSaver, AsyncSqliteSaver, async checkpointer]
tags: [langgraph, agent, python, checkpointer, async, postgres]
created: 2026-08-17
related: ["[[01-checkpointer-and-thread-id]]", "[[03-time-travel]]"]
updated: 2026-10-28
---
# Async Checkpointer 的優勢

## 1. 消除 event loop 瓶頸（non-blocking I/O）

FastAPI 和 LangGraph 都在單一的執行 loop（Python Event Loop）上處理 async 操作。

- **Sync saver**：每個 node 執行完，整個 event loop thread 都被迫凍結，等資料 payload 經過網路送到 PostgreSQL server、寫進硬碟、確認 transaction。
  - Client A 的 graph 正在寫中間 checkpoint 時，Client B 進來的 chat request 被擋住無法處理。
  - 高負載時會造成大範圍的 latency spike。
- **Async saver**：application 在更新 database 時用 `await`。
  - event loop 暫停這個 request 的 coroutine，立刻轉去處理其他 client 的流量。

> 系統保持高度回應。

---
## 2. 高並發下的大幅 throughput 提升

| 指標 | Sync checkpointing（`PostgresSaver`） | Async checkpointing（`AsyncPostgresSaver`） |
| :---- | :---- | :---- |
| **I/O 策略** | 擋住 thread，直到寫入硬碟完成 | 網路等待期間釋放 event loop thread |
| **並發上限** | 被 database thread pool 上限卡死 | 單一 container 可擴展到上千個並發 request |
| **資源成本** | 記憶體 overhead 高（要開很多 OS thread） | 極低（輕量的 async task） |

---
## 3. 更安全、更有效率的 async connection pooling

如 `persistence/client.py` 的設定，async checkpointer 很自然地搭配現代 async database driver 的 connection pool，例如 `psycopg_pool.AsyncConnectionPool` 或 `SQLAlchemy.ext.asyncio`。

- 不必一直開關昂貴的 TCP handshake。
- async saver 從 pool 借一條開著的連線，花不到一毫秒 commit state，然後立刻歸還，不會擋住底層的 socket。

- sync 版的 connection pool 說明見 [01-checkpointer-and-thread-id.md](01-checkpointer-and-thread-id.md) <u>Section 6.3</u>。
