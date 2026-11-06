---
title: asyncpg vs psycopg
aliases: [asyncpg, psycopg, psycopg3, psycopg2, PostgreSQL driver, libpq]
tags: [database, postgresql, driver, asyncpg, psycopg, sqlalchemy, benchmark]
created: 2026-11-06
related: ["[[PostgreSQL Connection URL]]", "[[Stale Singleton Connection]]", "[[Async Engine and Pool]]"]
---

# asyncpg vs psycopg

> 查證日期：2026-11-06 ｜ 本篇**沒有連線到 PostgreSQL 實測**，benchmark 只有程式碼、沒有結果。標「實測（離線）」的部分只檢查了套件本身：Python 3.14.4、psycopg 3.3.8（`psycopg[binary]`，內附 libpq 18.6）、asyncpg 0.32.0、SQLAlchemy 2.1.8、langgraph-checkpoint-postgres 3.2.0。

---

## TL;DR

- 兩個都是 Python 連 PostgreSQL 的 **driver**。SQLAlchemy 在它們上面，用 `+psycopg` / `+asyncpg` 選擇要用哪一個。
- **psycopg（3）**：sync 和 async 都支援，遵守 DB-API（PEP 249），底層用 PostgreSQL 官方的 C client library **libpq**。
- **asyncpg**：只支援 async，不遵守 DB-API，不用 libpq，自己用 Cython 實作 PostgreSQL 的網路協定。
- 寫法不同：psycopg 的參數是 `%s`，asyncpg 是 `$1`。
- **LangGraph 的 Postgres checkpointer 只能用 psycopg**。實測套件的依賴只有 `psycopg>=3.2.0`、`psycopg-pool>=3.2.0`。
- 「asyncpg 快 2–3 倍」是原筆記的說法，**未實測**。<u>Section 5</u> 附 benchmark 程式，可以自己跑。

---

## 1. Driver 在哪一層

### 1.1 圖解

用同一個 query 舉例：查 `users` 表裡 `id = 42` 的 email。

```mermaid
flowchart TB
    APP["app：SELECT email FROM users WHERE id = 42"] --> SA["SQLAlchemy engine"]
    SA -->|"postgresql+psycopg://"| PG3["psycopg 3"]
    SA -->|"postgresql+asyncpg://"| APG["asyncpg"]
    PG3 --> LIBPQ["libpq 18.6（C library）"]
    APG --> CY["asyncpg 自己的 protocol 實作（Cython）"]
    LIBPQ -->|"PostgreSQL wire protocol"| DB["PostgreSQL：loginapi_db"]
    CY -->|"PostgreSQL wire protocol"| DB
```

- 兩條路最後送出的都是同一種 wire protocol。差別在 client 端由誰組封包、由誰解析結果。
- libpq 18.6 是實測 `psycopg.pq.version()` 得到的 `180006`，它是 `psycopg[binary]` 內附的版本，和 server 的版本無關。

---

## 2. psycopg（3）

### 2.1 特性

- **sync + async**：`psycopg.connect()` 是 sync 版，`psycopg.AsyncConnection.connect()` 是 async 版，兩者 API 對稱。
- **DB-API 2.0**：實測 `psycopg.apilevel == "2.0"`、`psycopg.paramstyle == "pyformat"`，所以參數寫成 `%s` 或 `%(name)s`。
- **底層用 libpq**：connection URL 的解析、SSL、`sslmode`、keepalive 等參數都交給 libpq 處理，所以 libpq 的 URL 規則全都適用，見 [01-connection-url.md](01-connection-url.md)。
- **前身是 psycopg2**：psycopg2 只有 sync 版。兩者是不同的套件，import 名稱也不同（`psycopg2` vs `psycopg`）。
- **pool 是另一個套件**：`psycopg-pool`，提供 `ConnectionPool` / `AsyncConnectionPool`。

---

### 2.2 三種安裝方式

| 安裝方式 | 實作 | libpq 從哪來 |
|---|---|---|
| `pip install psycopg` | pure Python（透過 ctypes 呼叫 libpq） | 系統要自己裝（例如 `apt install libpq5`） |
| `pip install "psycopg[c]"` | C extension | 安裝時要編譯，需要 libpq 的 header |
| `pip install "psycopg[binary]"` | 預先編譯好的 C extension | wheel 內附 |

- 實測（離線）：`psycopg[binary]` 安裝後，`psycopg.pq.__impl__ == "binary"`。
- 實作方式與 libpq 來源引自 psycopg 官方文件；另外兩種安裝方式未實測。

> **Docker image 怎麼選**：用 `python:3.x-slim` 這類精簡 image 時，`pip install psycopg` 會因為找不到 libpq 而在 import 時失敗。最省事的是 `psycopg[binary]`；想用系統 libpq 的話，在 Dockerfile 裡先 `apt-get install libpq5`（推論，未實測）。

---

## 3. asyncpg

### 3.1 特性

- **只支援 async**：沒有 sync API，只能在 `async def` 裡用 `await`。
- **不遵守 DB-API**：實測 `asyncpg` 模組沒有 `paramstyle` 屬性。參數寫成 PostgreSQL 原生的 `$1`、`$2`。
- **不用 libpq**：自己用 Cython 實作 wire protocol。好處是安裝不需要系統 library；代價是 libpq 的參數不一定通用，例如經過 SQLAlchemy 時不認得 `sslmode`，見 [01-connection-url.md](01-connection-url.md) <u>Section 4.2</u>。
- **內建 pool**：`asyncpg.create_pool()`。實測 signature 的預設值是 `min_size=10`、`max_size=10`、`max_inactive_connection_lifetime=300.0`。
- **預設開啟 prepared statement cache**：實測 `asyncpg.connect()` 預設 `statement_cache_size=100`。

> **prepared statement cache 和 PgBouncer**：PgBouncer 用 transaction pooling mode 時，同一個 client 的下一個 transaction 可能被分到另一條 server connection。上一條 connection 上 prepare 過的 statement 在新的那條上不存在，所以會報錯。常見的解法是設 `statement_cache_size=0`（SQLAlchemy 是 `prepared_statement_cache_size=0`）。以上引自 asyncpg 與 SQLAlchemy 文件，未實測。

---

### 3.2 同一個 query，兩種寫法

```python
# psycopg（async）
async with await psycopg.AsyncConnection.connect(DSN) as conn:
    cur = await conn.execute("SELECT email FROM users WHERE id = %s", (42,))
    row = await cur.fetchone()          # tuple：('a@example.com',)

# asyncpg
conn = await asyncpg.connect(DSN)
row = await conn.fetchrow("SELECT email FROM users WHERE id = $1", 42)
# asyncpg.Record：可以用 row["email"] 或 row[0] 取值
await conn.close()
```

- 差別在三個地方：參數符號（`%s` vs `$1`）、參數怎麼傳（tuple vs 位置參數）、回傳的型別（tuple vs `Record`）。
- 透過 SQLAlchemy 時不用管這些。SQLAlchemy 會把 `:id` 這種 bind parameter 轉成各 driver 要的格式（引自 SQLAlchemy 文件）。

---

## 4. 透過 SQLAlchemy 使用

| driver | URL | 需要的套件（SQLAlchemy 2.1.8 的 extra） |
|---|---|---|
| psycopg（sync） | `postgresql+psycopg://` | `sqlalchemy[postgresql-psycopg]` 或 `sqlalchemy[postgresql-psycopgbinary]` |
| psycopg（async） | `postgresql+psycopg://`，搭配 `create_async_engine` | 同上，再加 `greenlet` |
| asyncpg | `postgresql+asyncpg://` | `sqlalchemy[postgresql-asyncpg]`（會一起裝 `greenlet`） |

- 實測（離線）：上表的 extra 名稱讀自 SQLAlchemy 2.1.8 的套件 metadata。
- ⚠️ SQLAlchemy 2.1 的 asyncio 擴充**不再預設安裝 `greenlet`**。只裝 `sqlalchemy` 就 `import sqlalchemy.ext.asyncio`，實測會得到：

  ```
  ImportError: The SQLAlchemy asyncio module requires that the Python 'greenlet' library is installed.
  In order to ensure this dependency is available, use the 'sqlalchemy[asyncio]' install target:
  'pip install sqlalchemy[asyncio]'
  ```

---

## 5. 效能

### 5.1 原筆記的說法

原筆記寫「asyncpg 通常比其他 driver 快 2–3 倍」。這個數字沒有來源，本篇**未實測**。

以下是推論，沒有實際跑過：
- 差距主要出現在 driver 自己的工作上，也就是組封包、把結果轉成 Python 物件。結果的列數越多，差距越明顯。
- 一般的 web request 裡，時間大多花在網路往返和 query 本身。這部分換 driver 不會變快，所以實際 API latency 的差距通常比 benchmark 小。

---

### 5.2 Benchmark 程式（未實測）

測兩種情境：
- 2,000 次小 query：比的是每次往返的開銷
- 一次撈 100,000 列：比的是解析結果的速度

```python
# bench_drivers.py
import asyncio
import statistics
import time

import asyncpg
import psycopg

DSN = "postgresql://postgres:postgres@localhost:5432/postgres"
N_SMALL = 2_000
BIG_SQL = "SELECT g AS id, md5(g::text) AS email FROM generate_series(1, 100000) g"
ROUNDS = 5


async def asyncpg_run() -> tuple[float, float]:
    conn = await asyncpg.connect(DSN)
    t0 = time.perf_counter()
    for i in range(N_SMALL):
        await conn.fetchval("SELECT $1::int + 1", i)
    small = time.perf_counter() - t0

    t0 = time.perf_counter()
    rows = await conn.fetch(BIG_SQL)
    big = time.perf_counter() - t0
    assert len(rows) == 100_000
    await conn.close()
    return small, big


async def psycopg_run() -> tuple[float, float]:
    async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as conn:
        t0 = time.perf_counter()
        for i in range(N_SMALL):
            cur = await conn.execute("SELECT %s::int + 1", (i,))
            await cur.fetchone()
        small = time.perf_counter() - t0

        t0 = time.perf_counter()
        cur = await conn.execute(BIG_SQL)
        rows = await cur.fetchall()
        big = time.perf_counter() - t0
        assert len(rows) == 100_000
    return small, big


async def main() -> None:
    for name, fn in [("asyncpg", asyncpg_run), ("psycopg", psycopg_run)]:
        results = [await fn() for _ in range(ROUNDS)]
        small = statistics.median(r[0] for r in results)
        big = statistics.median(r[1] for r in results)
        print(f"{name:8} {N_SMALL} small queries: {small * 1000:8.1f} ms | "
              f"100k rows: {big * 1000:8.1f} ms")


asyncio.run(main())
```

- 每種情境跑 5 輪，取中位數，避免第一輪的 cache 暖身影響結果。
- psycopg 用 `autocommit=True`，避免 2,000 次 query 全部包在同一個 transaction 裡，讓兩邊的條件相同（asyncpg 預設就是 autocommit）。
- 跑出結果後，把數字填進下表，並把本篇的「未實測」改成實測：

| driver | 2,000 次小 query | 100,000 列 |
|---|---|---|
| asyncpg | 未實測 | 未實測 |
| psycopg | 未實測 | 未實測 |

---

## 6. 該選哪一個

### 6.1 判斷流程

```mermaid
flowchart TD
    Q1["有沒有 sync 的程式要連這個 DB？例如 Alembic、腳本、sync 的 FastAPI route"] -->|"有"| P["psycopg"]
    Q1 -->|"沒有，全部都是 async"| Q2["要用 LangGraph 的 AsyncPostgresSaver 嗎？"]
    Q2 -->|"要"| P2["psycopg（checkpointer 只依賴 psycopg）"]
    Q2 -->|"不用"| Q3["前面有 PgBouncer transaction mode 嗎？"]
    Q3 -->|"有"| W["兩者都可以；asyncpg 要關掉 statement cache"]
    Q3 -->|"沒有"| Q4["實測過 driver 是瓶頸嗎？"]
    Q4 -->|"是：例如一次撈 10 萬列"| A["asyncpg"]
    Q4 -->|"不是，或還沒測"| P3["psycopg：一個 driver 同時涵蓋 sync 和 async"]
```

- 同一個專案裡同時用兩個 driver 也可以：例如 SQLAlchemy 用 asyncpg、LangGraph checkpointer 用 psycopg。代價是要維護兩種 URL 寫法和兩個 pool（推論）。
- 只裝一個 psycopg 就能涵蓋 Alembic、腳本、app 和 checkpointer，維護成本最低。

---

### 6.2 對照表

| 面向 | psycopg 3 | asyncpg |
|---|---|---|
| sync / async | 兩者都支援 | 只有 async |
| DB-API（PEP 249） | ✅ `apilevel = "2.0"` | ❌ |
| 參數符號 | `%s`、`%(name)s` | `$1`、`$2` |
| 底層 | libpq | 自己實作 protocol（Cython） |
| pool | 另一個套件 `psycopg-pool` | 內建 `create_pool()` |
| SQLAlchemy URL | `postgresql+psycopg://` | `postgresql+asyncpg://` |
| `sslmode` 經過 SQLAlchemy | ✅ 交給 libpq | ❌ `TypeError`，要改用 `ssl=` |
| LangGraph checkpointer | ✅ | ❌ |
| 效能 | 未實測 | 未實測（原筆記說快 2–3 倍） |
| 安裝 | `psycopg[binary]` 內附 libpq | wheel 不需要系統 library |

---

## Self-Test

1. psycopg 和 asyncpg 都送出同一種 wire protocol，差別在哪一層？
2. 同一句「查 id = 42 的 email」，兩個 driver 的參數各怎麼寫？
3. 為什麼 LangGraph 的 `AsyncPostgresSaver` 不能用 asyncpg？
4. 前面有 PgBouncer transaction mode 時，asyncpg 要注意什麼？
5. 為什麼 driver benchmark 上的差距，不一定反映在 API latency 上？

<details>
<summary>答案</summary>

1. 差在 client 端由誰組封包、解析結果：psycopg 交給 libpq（C library），asyncpg 用自己以 Cython 寫的 protocol 實作。
2. psycopg：`"... WHERE id = %s", (42,)`；asyncpg：`"... WHERE id = $1", 42`。
3. langgraph-checkpoint-postgres 3.2.0 的依賴只有 `psycopg` 和 `psycopg-pool`，`from_conn_string()` 的原始碼直接呼叫 `psycopg.AsyncConnection.connect()`。
4. asyncpg 預設會快取 prepared statement（`statement_cache_size=100`）。transaction mode 下，下一個 transaction 可能換到另一條 server connection，上面沒有那個 prepared statement，所以要設 `statement_cache_size=0`（SQLAlchemy 是 `prepared_statement_cache_size=0`）。
5. benchmark 比的是 driver 組封包和解析結果的開銷；一般 request 的時間大多花在網路往返和 query 本身，換 driver 不會讓這部分變快（推論，未實測）。

</details>
