---
title: Async Engine and Pool
aliases: [AsyncEngine, AsyncSession, create_async_engine, async_sessionmaker, AsyncAdaptedQueuePool, asyncio.gather session]
tags: [database, postgresql, sqlalchemy, asyncio, connection-pool, fastapi, langgraph]
created: 2026-11-06
related: ["[[Connection Pooling]]", "[[SQLAlchemy Session]]", "[[Request Lifecycle]]", "[[asyncpg vs psycopg]]", "[[Stale Singleton Connection]]"]
---

# Async Engine and Pool

> 查證日期：2026-11-06 ｜ 本篇**沒有連線到 PostgreSQL 實測**。實測的部分有：
> - <u>Section 5</u> 的 `asyncio.gather` 行為：用 SQLite（aiosqlite 0.22.1）測，因為這個錯誤發生在 SQLAlchemy 的 session 層，和是哪種 DB 無關
> - <u>Section 1.3</u> 的 thread 記憶體：在 WSL2（Linux 6.18）上量測
> - <u>Section 4</u> 的 pool 類別與 `greenlet` 錯誤：離線檢查
>
> 版本：Python 3.14.4、SQLAlchemy 2.1.8、asyncpg 0.32.0。其餘標「未實測」或「推論」。

---

## TL;DR

- **sync**：等 DB 回應時，整條 thread 卡住。能同時處理幾個 request，取決於有幾條 thread。
- **async**：`await session.execute(...)` 時，event loop 先去處理別的 task。一條 thread 可以同時推進很多個在等 I/O 的 request。
- ⚠️ async **不會增加 DB 端能同時跑的 query 數**。上限仍然是 pool 的大小（SQLAlchemy 預設 5 + 10 = 15 條）。
- ⚠️ **一個 `AsyncSession` 不能被 `asyncio.gather()` 同時使用**。實測得到 `InvalidRequestError: This session is provisioning a new connection; concurrent operations are not permitted`。要並行，就讓每個 task 開自己的 session。
- SQLAlchemy 2.1 要裝 `sqlalchemy[asyncio]`（或 `sqlalchemy[postgresql-asyncpg]`），否則實測 `ImportError`：缺 `greenlet`。
- 「每條 thread 佔 8MB」指的是**虛擬記憶體**。實測 100 條閒置 thread：VmSize +7203 MB，但實際佔用的 VmRSS 只 +2.7 MB。

---

## 1. Sync 的問題：thread 在等 DB

### 1.1 本篇的例子

一個 LangGraph 的 RAG request，在呼叫 LLM 之前要先查兩樣東西：
- `User` 表：`uid = 42` 的權限
- `KnowledgeBase` 表：`kbid = 7` 的設定

假設每個 query 從送出到拿到結果要 50 ms（示意，未實測），其中 DB 真正在算的時間很短，大部分是網路往返。

---

### 1.2 圖解：20 條 worker thread

```mermaid
flowchart LR
    R1["Request 1"] --> T1["Thread 1：等 DB 50 ms（卡住）"]
    R2["Request 2"] --> T2["Thread 2：等 DB 50 ms（卡住）"]
    RN["Request 20"] --> TN["Thread 20：等 DB 50 ms（卡住）"]
    R21["Request 21"] -->|"⚠️ 沒有空的 thread"| Q["排隊，latency 上升"]
```

- 20 條 thread 全部在「等」，CPU 其實是閒的，但第 21 個 request 只能排隊。
- 想撐更多 request，sync 架構只能開更多 thread 或更多 worker process。

---

### 1.3 thread 真的那麼貴嗎

原筆記說「每條 OS thread 可能佔到 8MB」。

<br/>

> **8MB 指的是什麼**：Linux 預設的 thread stack 上限是 `ulimit -s` = 8192 KB（實測）。但這只是**保留的虛擬空間**，實際用到多少才佔多少實體記憶體。
>
> 實測：開 100 條只在等待的 Python thread：
>
> ```
> 100 idle threads: VmSize +7203 MB, VmRSS +2.7 MB
> ```
>
> - VmSize（虛擬）增加約 72 MB/條。除了 8 MB stack，還包含 glibc 為每條 thread 預留的 malloc arena（推論）。
> - VmRSS（實際佔用）只增加約 27 KB/條。
>
> 所以 thread 的成本主要不在記憶體，而在 OS 排程的 context switch，以及每個 worker 各自需要的 DB connection（推論）。

---

## 2. Async 怎麼解

### 2.1 圖解：一條 thread、兩個 request

```mermaid
sequenceDiagram
    participant L as Event loop（1 條 thread）
    participant DB as PostgreSQL
    L->>DB: 0 ms：Request A 送出 SELECT User 42
    Note over L: await：A 暫停，loop 去處理別的 task
    L->>DB: 1 ms：Request B 送出 SELECT KnowledgeBase 7
    DB-->>L: 50 ms：A 的結果回來，A 繼續往下跑
    DB-->>L: 51 ms：B 的結果回來，B 繼續往下跑
```

- 時間是示意。重點在 0–50 ms 之間：thread 沒有卡在 A 上，而是去送 B 的 query。
- 每個 request 是一個 Python task，成本遠低於一條 OS thread（引自 asyncio 的一般說法，未實測）。

---

### 2.2 ⚠️ 前提：整條路徑都要是 async

在 `async def` 裡呼叫 sync 的 I/O，會**卡住整個 event loop**，所有 request 都會停下來。常見的例子：
- `time.sleep()`
- `requests.get()`
- sync 的 DB driver

所以 async engine 一定要搭配 async driver：`postgresql+asyncpg://`，或搭配 `create_async_engine` 的 `postgresql+psycopg://`。driver 怎麼選見 [../../postgre/03-asyncpg-vs-psycopg.md](../../postgre/03-asyncpg-vs-psycopg.md)。

---

## 3. ⚠️ Async 沒有改變的事：pool 的上限

### 3.1 為什麼要注意

async 讓一條 thread 能「等」很多個 query，但每個 query 仍然需要一條 connection。connection 從 pool 借，pool 有上限。

---

### 3.2 圖解：1,000 個 request 同時進來

```mermaid
flowchart LR
    REQ["1,000 個 /chat request（示意）"] --> LOOP["Event loop：1,000 個 task 都在跑"]
    LOOP --> POOL["AsyncAdaptedQueuePool：pool_size=5 + max_overflow=10"]
    POOL -->|"15 個 task 借到"| DB["PostgreSQL：最多 15 條 connection 在跑 query"]
    POOL -.->|"985 個 task 在等"| WAIT["等別人歸還，超過 pool_timeout=30 秒就 TimeoutError"]
```

- 5 + 10 和 30 秒是 SQLAlchemy 的預設值，在 [03-connection-pooling.md](03-connection-pooling.md) <u>Section 5.1</u> 實測過（sync 版）。async engine 用的 `AsyncAdaptedQueuePool` 是否也是同樣的預設值，本篇未實測。
- async 讓排隊發生在 **pool 前面**（task 在等 connection），而不是 thread 前面。DB 能同時處理的量沒有改變。
- pool 開多大要考慮 DB 的 `max_connections`，見 [03-connection-pooling.md](03-connection-pooling.md) <u>Section 6</u>。

---

## 4. 怎麼設定

### 4.1 安裝

```bash
pip install "sqlalchemy[postgresql-asyncpg]"   # asyncpg + greenlet
# 或
pip install "sqlalchemy[asyncio]" "psycopg[binary]"
```

實測：SQLAlchemy 2.1.8 只裝 `sqlalchemy` 本體就 `import sqlalchemy.ext.asyncio`，會得到：

```
ImportError: The SQLAlchemy asyncio module requires that the Python 'greenlet' library is installed.
In order to ensure this dependency is available, use the 'sqlalchemy[asyncio]' install target:
'pip install sqlalchemy[asyncio]'
```

---

### 4.2 Engine、session factory、FastAPI dependency

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

engine = create_async_engine(
    "postgresql+asyncpg://app:S3cr%40t%239@localhost:5432/loginapi_db",
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,   # 借出前檢查，見 03-connection-pooling.md Section 5.3
)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db():
    async with SessionLocal() as session:   # 離開時 close()，connection 歸還 pool
        yield session
```

- 實測（離線）：`create_async_engine("postgresql+asyncpg://...")` 的 pool 類別是 `AsyncAdaptedQueuePool`。
- `expire_on_commit=False`：sync 的 `Session` 在 commit 後讀取屬性時，會自動再查一次 DB。async 裡不能有這種「沒有 `await` 的 I/O」，會報 `MissingGreenlet`。關掉 expire 可以避免 commit 後讀屬性時出錯（引自 SQLAlchemy 文件，未實測）。
- 和 sync 版 `get_db()` 的對照見 [04-sqlalchemy-session.md](04-sqlalchemy-session.md) <u>Section 4</u>。和 sync 版一樣，離開 `async with` **不會 commit**。
- 關閉 app 時要 `await engine.dispose()`，原因見 [03-connection-pooling.md](03-connection-pooling.md) <u>Section 7</u>。

---

## 5. 一個 request 裡並行多個 query

### 5.1 原筆記的寫法：會失敗

原筆記想用 `asyncio.gather()`，在同一個 session 上同時查 `User` 和 `KnowledgeBase`：

```python
user_task = session.execute(select(User).where(User.id == uid))
kb_task = session.execute(select(KnowledgeBase).where(KnowledgeBase.id == kbid))
user_res, kb_res = await asyncio.gather(user_task, kb_task)   # ❌
```

實測（SQLite + aiosqlite，SQL 改成 `SELECT 'user 42'`、`SELECT 'kb 7'`）：

```
same session  -> InvalidRequestError - This session is provisioning a new connection;
                 concurrent operations are not permitted
```

而且離開 `async with SessionLocal() as session:` 時，`close()` 也會失敗：

```
sqlalchemy.exc.IllegalStateChangeError: Method 'close()' can't be called here;
method '_connection_for_bind()' is already in progress ...
```

> [!note] 和原筆記的差異
> 原筆記說 gather 會「透過 pool 裡不同的 connection 並行執行」。實測不是這樣：一個 `Session` 同一時間只綁一條 connection，而且不能被多個 task 同時使用。這個錯誤由 SQLAlchemy 的 session 層拋出，和 driver、DB 無關，所以換成 PostgreSQL 也會發生（推論）。

---

### 5.2 圖解：同一個 session vs 各自的 session

```mermaid
flowchart TB
    subgraph BAD["❌ 同一個 session"]
        B1["task 1：SELECT User 42"] --> BS["session"]
        B2["task 2：SELECT KnowledgeBase 7"] --> BS
        BS -->|"兩個 task 同時要 connection"| BE["InvalidRequestError：concurrent operations are not permitted"]
    end
    subgraph GOOD["✅ 每個 task 一個 session"]
        G1["task 1：SELECT User 42"] --> GS1["session 1"] --> C1["pool 借出 connection 1"]
        G2["task 2：SELECT KnowledgeBase 7"] --> GS2["session 2"] --> C2["pool 借出 connection 2"]
    end
```

- 並行的單位是 **session**，不是 query。兩個 query 要並行，就要兩個 session、兩條 connection。

---

### 5.3 正確寫法

```python
async def fetch_user(uid: int):
    async with SessionLocal() as session:
        return (await session.execute(select(User).where(User.id == uid))).scalar_one()


async def fetch_kb(kbid: int):
    async with SessionLocal() as session:
        return (await session.execute(select(KnowledgeBase).where(KnowledgeBase.id == kbid))).scalar_one()


user, kb = await asyncio.gather(fetch_user(42), fetch_kb(7))
```

實測（SQLite，結構相同，SQL 換成常數）：

```
separate sessions -> OK ['user 42', 'kb 7']
```

這樣寫的代價（推論，未實測）：
- **一個 request 會用掉兩條 connection**：<u>Section 3.2</u> 的 pool 上限會更快被用完。
- **兩個 query 不在同一個 transaction 裡**：如果兩者之間有資料寫入，兩邊看到的可能是不同時間點的資料。只讀、而且不需要一致的情況才適合這樣做。
- **能省多少時間**：兩個 50 ms 的 query 從 100 ms 變成約 50 ms（示意）。只有在 query 彼此獨立、而且 latency 是瓶頸時才值得。

---

## Self-Test

1. sync 架構下，20 條 worker thread 能同時處理幾個在等 DB 的 request？async 下呢？
2. 改成 async 之後，DB 端同時在跑的 query 數上限是什麼決定的？
3. 在同一個 `AsyncSession` 上 `asyncio.gather()` 兩個 `execute()`，會發生什麼？要怎麼改？
4. 「每條 thread 佔 8MB」這句話哪裡不精確？
5. 為什麼 async 的 session factory 常設 `expire_on_commit=False`？

<details>
<summary>答案</summary>

1. sync：20 個，第 21 個要排隊。async：一條 thread 就能同時推進很多個在等 I/O 的 task，但仍受 pool 大小限制。
2. pool 的大小。SQLAlchemy 預設是 `pool_size + max_overflow` = 5 + 10 = 15 條；其他 task 在 pool 前面排隊，超過 `pool_timeout` 就 `TimeoutError`。
3. 實測拋出 `InvalidRequestError: This session is provisioning a new connection; concurrent operations are not permitted`，連 `close()` 都會失敗。要改成每個 task 開自己的 session。
4. 8MB 是預設 stack 上限（`ulimit -s` = 8192），屬於虛擬記憶體。實測 100 條閒置 thread，VmRSS 只增加 2.7 MB。
5. commit 後物件會 expire，下次讀屬性時會隱式查詢 DB。async 裡不允許沒有 `await` 的 I/O，會報 `MissingGreenlet`。

</details>
