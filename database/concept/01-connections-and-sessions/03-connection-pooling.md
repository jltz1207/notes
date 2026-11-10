---
title: Connection Pooling
aliases: [connection pool, psycopg_pool, QueuePool, pool_size, max_overflow, pool_pre_ping]
tags: [database, postgresql, connection-pool, psycopg, sqlalchemy]
created: 2026-09-18
related: ["[[Connection and Session]]", "[[Transactions and Autocommit]]", "[[SQLAlchemy Session]]", "[[Request Lifecycle]]"]
---

# Connection Pooling

> [!summary] TL;DR
> - **connection pool** 預先開好一批 connection，借出、歸還、重用，省掉每次建立 connection 的成本。本機實測：新建約 **3.6 ms**，從 pool 借約 **0.008 ms**。
> - 為什麼不共用一條 connection：同一條 connection 上的 query 會**排隊**，而且**transaction 是共用的**（B 的 rollback 會吃掉 A 的寫入）。
> - pool 借出的是**同一個 backend、同一個 session**，不會產生新的 PID。所以 `SET` 過的 session state 會**殘留給下一個借用者**。
> - pool 滿了會**等待**，超過 `timeout` 才報錯。connection 可能已經失效，用 `pool_pre_ping` / `check=` 在借出前檢查。
> - 每個 process 一個 pool，在 app 啟動時建立、關閉時 `close()` / `dispose()`。

> [!info] 查證
> - 查證日期：2026-09-18 ｜ PostgreSQL 16.2、Python 3.14.4、psycopg 3.3.5、psycopg-pool 3.3.1、SQLAlchemy 2.0.54（本機 `127.0.0.1`，trust auth，無 SSL）
> - <u>Section 3</u> 圖中的 commit / rollback：2026-11-10 查 psycopg-pool 3.3.1 原始碼

---
## 1. 沒有 pool：每次都要重建 connection

```mermaid
sequenceDiagram
    participant App
    participant DB as PostgreSQL
    loop 每個 request
        App->>DB: TCP connect + fork backend + 認證
        App->>DB: query
        App->>DB: close（backend process 結束）
    end
```

每次都要走一遍 [01](01-connection-and-session.md) <u>Section 3</u> 的建立流程。實測 50 次取平均：

| 方式 | 平均耗時 |
|---|---|
| `psycopg.connect()` + `close()` | 3.63 ms |
| `pool.connection()` 借出再歸還 | 0.008 ms |

這是本機、無 SSL、trust auth 的最好情況。跨網路再加上 TLS 與 SCRAM，差距只會更大（推論，未實測）。

---
## 2. 為什麼不共用一條 connection？

### 2.1 同一條 connection 一次只能跑一個 query

```python
conn = psycopg.connect(DSN, autocommit=True)
# 2 條 thread 同時在同一條 connection 上跑 SELECT pg_sleep(1)
# -> 2.01s（排隊）

# 換成 min_size=2 的 pool，每條 thread 各借一條
# -> 1.01s（並行）
```

psycopg 3 在同一條 connection 上會把並行的 query 序列化，所以沒有報錯，只是變慢。原筆記說「會 throw connection in use」，這個說法在 psycopg 3 上不成立。其他 driver（例如 asyncpg）的行為本篇沒有實測。

---
### 2.2 transaction 是共用的

transaction 狀態屬於 connection（見 [01](01-connection-and-session.md) <u>Section 4</u>），所以兩個 request 共用一條 connection 時會互相干擾：

```python
shared = psycopg.connect(DSN)                              # autocommit=False
shared.execute("INSERT INTO orders VALUES ('user A')")    # request A 寫入，還沒 commit
shared.rollback()                                          # request B 失敗並 rollback
shared.commit()                                            # request A commit
# SELECT count(*) FROM orders -> 0：A 的訂單不見了
```

這比「變慢」嚴重得多：資料會**靜默地遺失**。

---
### 2.3 一條 connection 斷了，全部 request 一起失敗

共用的那條 connection 一斷，所有 request 都會失敗。pool 則可以丟掉壞的 connection，另外建一條新的（見 <u>Section 5.3</u>）。

---
### 2.4 async 程式更需要 pool

LangGraph 或 FastAPI 的 async 程式裡，一個 event loop 會同時推進很多個 task。如果共用一條 connection，所有 `await` DB 的 task 都會卡在同一條 connection 前排隊。async pool 的用法見 [database/postgre/async/async-connection-pools.md](../../postgre/async/async-connection-pools.md)。

---
## 3. Pool 怎麼運作

```mermaid
sequenceDiagram
    participant U1 as Request 1
    participant U2 as Request 2
    participant P as Pool（min_size=2）
    participant DB as PostgreSQL
    Note over P,DB: 啟動時開好 2 條 connection（PID 43359、43360）
    U1->>P: pool.connection()
    P-->>U1: 借出 #43359
    U2->>P: pool.connection()（同時）
    P-->>U2: 借出 #43360
    U1->>DB: query
    U2->>DB: query
    U1->>P: 正常離開 with：COMMIT，然後歸還
    U2->>P: 有 exception 離開 with：ROLLBACK，然後歸還
    Note over P: connection 不關閉，留給下一個 request
```

- 看最後兩個箭頭：`pool.connection()` 離開 `with` 時，正常就 commit，有 exception 就 rollback。
    - 依據是 psycopg-pool 3.3.1 原始碼，`connection()` 用 `with conn:` 包住 `yield`。exception 這條路徑本篇沒有實測。
- SQLAlchemy 的 pool 不同，歸還時預設 `ROLLBACK`，見 <u>Section 4</u>。

實測：

```python
from psycopg_pool import ConnectionPool

with ConnectionPool(DSN, min_size=2, max_size=2) as pool:
    pool.wait()                         # 等 min_size 條 connection 都開好
    # pg_stat_activity：client backend 共 3 條（pool 2 條 + 查詢用的 1 條）
    pids = []
    for _ in range(4):
        with pool.connection() as c:
            pids.append(c.execute("SELECT pg_backend_pid()").fetchone()[0])
    print(pids)                         # [43359, 43360, 43359, 43360]
```

4 次借用只出現 2 個 PID。**從 pool 借 connection 不會產生新的 backend，也不會產生新的 database session**。

> **pool 是 singleton 嗎？**
>
> 原筆記寫「Singleton object」。比較精確的說法是：**每個 process 共用一個 pool**，在啟動時建立（例如 FastAPI 的 lifespan）。多個 uvicorn / gunicorn worker 是多個 process，每個 process 各有自己的 pool。

---
## 4. 陷阱：session state 會殘留給下一個借用者

因為借到的是同一個 session，上一個借用者的 `SET` 會留下來：

```python
with ConnectionPool(DSN, min_size=1, max_size=1) as pool:
    # default     : pid 43454 tz Asia/Hong_Kong
    with pool.connection() as c:
        c.execute("SET timezone = 'America/New_York'")   # 正常離開 -> commit
    # next borrow : pid 43454 tz America/New_York   ← 殘留
```

三種解法，實測都有效：

```python
# 1. SET LOCAL：只在目前 transaction 內有效
with pool.connection() as c:
    c.execute("SET LOCAL timezone = 'America/New_York'")
    # inside tx : tz America/New_York
# 下一個借用者 : tz Asia/Hong_Kong

# 2. reset callback：歸還時清掉 session state
def reset(conn):
    with conn.transaction():      # reset 結束時 connection 必須是 IDLE
        conn.execute("RESET ALL")

pool = ConnectionPool(DSN, reset=reset)
# 下一個借用者 : 同一個 pid，tz Asia/Hong_Kong

# 3. 不在 runtime SET，改在建立 connection 時用 options 固定
pool = ConnectionPool(DSN, kwargs={"options": "-c timezone=UTC"})
# 每次借用 : tz UTC
```

> [!warning] reset 函式寫錯會讓 pool 丟掉 connection
> 如果 reset 寫成單純的 `conn.execute("RESET ALL")`，在 `autocommit=False` 下會留下未結束的 transaction。實測 psycopg_pool 會記錄 `connection left in status INTRANS by reset function ... discarded`，丟掉這條 connection 再重建，reset 等於白做。

SQLAlchemy 的 pool 歸還時預設會 `ROLLBACK`。實測：**沒 commit** 的 `SET` 會被 rollback 掉，**commit 過** 的 `SET` 一樣會殘留（同一個 PID `43472` 連續兩次借用都是 `America/New_York`）。commit 過的 temp table 也一樣：下一個 `Session` 借到同一個 PID 時，`to_regclass('pg_temp.leftover')` 仍然存在。

---
## 5. Pool 參數與失敗情境

### 5.1 參數對照

| 用途 | SQLAlchemy `create_engine()`（預設） | psycopg_pool `ConnectionPool`（預設） |
|---|---|---|
| 常駐 connection 數 | `pool_size`（5） | `min_size`（4） |
| 尖峰時最多幾條 | `pool_size + max_overflow`（5 + 10） | `max_size`（= `min_size`） |
| 借不到時等多久 | `pool_timeout`（30 s） | `timeout`（30 s） |
| 定期汰換舊 connection | `pool_recycle`（-1，不汰換） | `max_lifetime`（3600 s） |
| 閒置多久關掉 | — | `max_idle`（600 s） |
| 借出前檢查是否還活著 | `pool_pre_ping`（False） | `check`（None） |

括號內的預設值由實測讀取 pool 物件的屬性得到。SQLAlchemy 對 PostgreSQL 預設使用 `QueuePool`。

```python
engine = create_engine(
    "postgresql+psycopg://user:pass@localhost/dbname",
    pool_size=5,         # 常駐 5 條（lazy：第一次用到才建立）
    max_overflow=10,     # 尖峰時可再多 10 條，用完歸還後關閉
    pool_timeout=30,     # 15 條都借出時，最多等 30 秒
    pool_recycle=3600,   # 超過 1 小時的 connection 在借出時重建
    pool_pre_ping=True,  # 借出前先 ping，死掉的就換新的
)
```

`pool_recycle` 與 overflow connection「歸還後關閉」的行為依 SQLAlchemy 文件，本篇沒有實測。

---
### 5.2 pool 滿了：等待，然後 timeout

```python
# SQLAlchemy：pool_size=2, max_overflow=0, pool_timeout=1，先借走 2 條
engine.connect()
# 1.00s 後 -> TimeoutError - QueuePool limit of size 2 overflow 0 reached,
#             connection timed out, timeout 1.00

# psycopg_pool：max_size=2, timeout=1，先 getconn() 2 次
pool.getconn()
# 1.00s 後 -> PoolTimeout - couldn't get a connection after 1.00 sec
```

pool 滿了不會立刻報錯，而是排隊等別人歸還，超過 timeout 才失敗。

---
### 5.3 connection 已經死了

用 `pg_terminate_backend()` 模擬 DB 重啟或被防火牆斷線：

| 設定 | 第一次借用 | 說明 |
|---|---|---|
| SQLAlchemy `pool_pre_ping=False` | `OperationalError (AdminShutdown) terminating connection due to administrator command` | 失敗後 pool 把這條丟掉，重試就成功 |
| SQLAlchemy `pool_pre_ping=True` | ✅ 成功（PID 43488 → 43490） | 借出前 ping 失敗，自動換新 |
| psycopg_pool `check=None` | `AdminShutdown - terminating connection ...` | 同上，第一個 request 會失敗 |
| psycopg_pool `check=ConnectionPool.check_connection` | ✅ 成功 | 借出前檢查 |

原筆記說「沒有 pool 時一條 connection 死掉，整個 app 就 crash」。實際上是**用到那條 connection 的 request 會失敗**。pool 的價值在於死掉的 connection 會被換掉；搭配 pre-ping / check，連第一個 request 都不會失敗。

---
## 6. Pool 要開多大？

以下是推論，未實測。

- 需要的 connection 數 ≈ **同一時間正在用 DB 的 request 數**，而不是線上使用者數。
- 估算方式（Little's law）：`每秒 request 數 × 每個 request 佔用 connection 的秒數`。例如 500 req/s × 0.02 s ≈ 10 條。
- 原筆記的例子是 10,000 名線上使用者，同一瞬間只有約 50 人在寫入，所以 60 條就夠。pool 滿時多出來的 request 會排隊（<u>Section 5.2</u>），而不是直接失敗。
- 上限檢查：`worker process 數 × 每個 pool 的最大 connection 數` 要小於 server 的 `max_connections`（實測預設 100，見 [01](01-connection-and-session.md) <u>Section 2</u>）。例如 4 個 worker × SQLAlchemy 預設 15 = 60。
- 同一個 process 裡有兩個 pool（例如 SQLAlchemy + LangGraph）時要加總，見 [06-sharing-db-with-langgraph.md](06-sharing-db-with-langgraph.md) <u>Section 2.2</u>。

---
## 7. ⚠️ 用完要關 pool

```python
pool = ConnectionPool(DSN, min_size=2, open=True)
pool.wait()
# 程式結束，沒有 pool.close()
```

實測（Python 3.14.4）程式結束時出現：

```
Exception ignored while calling deallocator <function ConnectionPool.__del__ ...>:
  ...
PythonFinalizationError: cannot join thread at interpreter shutdown
```

psycopg_pool 的 sync pool 用背景 thread 維護 connection。沒有 `close()` 的話，interpreter 關閉時會來不及收掉這些 thread，connection 也不會正常關閉。

推薦寫法：

```python
# psycopg_pool：用 context manager
with ConnectionPool(DSN, min_size=2) as pool:
    ...

# SQLAlchemy：關閉時 dispose
engine.dispose()

# FastAPI：綁在 lifespan 上
@asynccontextmanager
async def lifespan(app):
    pool.open()
    yield
    pool.close()
```

FastAPI 的 lifespan 寫法沒有在本篇實測。

---
## Self-Test

1. 從 pool 借同一條 connection 兩次，`pg_backend_pid()` 會一樣嗎？代表什麼？
2. 除了「會變慢」，兩個 request 共用一條 connection 最危險的後果是什麼？
3. 上一個借用者 `SET timezone` 並 commit，下一個借用者會看到什麼？列出兩種解法。
4. SQLAlchemy 的 pool 滿了之後，第 N+1 個 `engine.connect()` 會發生什麼？
5. 4 個 gunicorn worker，每個都用 SQLAlchemy 預設參數，最多會開多少條 connection？

<details>
<summary>答案</summary>

1. 會一樣（實測 `[43359, 43360, 43359, 43360]`）。借出的是同一個 backend、同一個 database session，不是新建的。
2. transaction 共用：B 的 `rollback()` 會連 A 還沒 commit 的寫入一起撤銷，資料靜默遺失。
3. 會看到 `America/New_York`（殘留）。解法：`SET LOCAL`；在 pool 設 `reset` callback 執行 `RESET ALL`（記得讓 connection 回到 `IDLE`）；或用 `options="-c timezone=UTC"` 在建立 connection 時就固定下來。
4. 等待最多 `pool_timeout` 秒，仍借不到就拋出 `TimeoutError: QueuePool limit of size ... reached`。
5. 每個 worker 是獨立 process、各自一個 pool：4 × (5 + 10) = 60 條。

</details>
