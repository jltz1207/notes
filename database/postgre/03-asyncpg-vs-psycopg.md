---
title: asyncpg vs psycopg
aliases: [asyncpg, psycopg, psycopg3, psycopg2, PostgreSQL driver, libpq]
tags: [database, postgresql, driver, asyncpg, psycopg, sqlalchemy, benchmark]
created: 2026-11-06
related: ["[[PostgreSQL Connection URL]]", "[[Stale Singleton Connection]]", "[[Async Engine and Pool]]"]
---

# asyncpg vs psycopg

> 查證日期：2026-11-06 ｜ 本篇**沒有連線到 PostgreSQL 實測**，benchmark 只有程式碼、沒有結果。標「實測（離線）」的部分只檢查了套件本身：Python 3.14.4、psycopg 3.3.8（`psycopg[binary]`，內附 libpq 18.6）、psycopg2-binary 2.9.13（內附 libpq 17.11）、asyncpg 0.32.0、SQLAlchemy 2.1.8、greenlet 3.5.6、langgraph-checkpoint-postgres 3.2.0。

---

## TL;DR

- 兩個都是 Python 連 PostgreSQL 的 **driver**。SQLAlchemy 在它們上面，用 `+psycopg` / `+asyncpg` 選擇要用哪一個。
- **psycopg（3）**：sync 和 async 都支援，遵守 DB-API（PEP 249），底層用 PostgreSQL 官方的 C client library **libpq**。
- **asyncpg**：只支援 async，不遵守 DB-API，不用 libpq，自己用 Cython 實作 PostgreSQL 的網路協定。
- 寫法不同：psycopg 的參數是 `%s`，asyncpg 是 `$1`。
- **LangGraph 的 Postgres checkpointer 只能用 psycopg**。實測套件的依賴只有 `psycopg>=3.2.0`、`psycopg-pool>=3.2.0`。
- 「asyncpg 快 2–3 倍」是原筆記的說法，**未實測**。<u>Section 5</u> 附 benchmark 程式，可以自己跑。

---

## 0. Driver 是什麼，在整條流程裡做什麼

### 0.1 Python 程式怎麼把 SQL 交給 PostgreSQL？

- PostgreSQL server 不認得 Python 的 `str`、`int`、`dict`。
    - 它只聽得懂 **wire protocol**：在 TCP（或 Unix socket）上傳的固定格式 bytes。

**driver** 就是中間負責翻譯的 library：

- 往 SQL server：`把 Python 呼叫和參數，包成 wire protocol 訊息`（psycopg 的話，包訊息的是它底下的 libpq，見 <u>Section 0.2</u>）。
- 往 Python：`把 SQL server 回的 bytes，轉回 Python 物件`；把 server 的錯誤碼，轉成 Python exception。

> 沒有 driver，SQLAlchemy 也連不上 DB：SQLAlchemy 只產生 SQL、管理 pool，真正收發 bytes 的是 driver（[01-connection-url.md](01-connection-url.md) <u>Section 3.2</u>）。

<br/>

> **wire protocol 長什麼樣**：client 和 server 約定好的 bytes 格式，「wire」指的是實際在線上傳的東西。
>
> 除了連線開頭的 StartupMessage，每則訊息都是這個結構（引自 PostgreSQL protocol 文件）：
>
> ```text
> ┌──────────┬────────────────────┬──────────┐
> │ 1 byte   │ 4 bytes            │ 其餘     │
> │ 訊息類型  │ 長度（含自己這 4）  │ 內容     │
> └──────────┴────────────────────┴──────────┘
> ```
>
> 用最簡單的 Query 訊息送 `SELECT 1`。這是用 Python 依文件格式組出來的 bytes，沒有抓過真實封包：
>
> ```python
> sql = b"SELECT 1\x00"                               # SQL 字串，結尾補一個 \x00
> msg = b"Q" + struct.pack("!i", 4 + len(sql)) + sql  # 長度 = 4 + 9 = 13
> # b'Q\x00\x00\x00\rSELECT 1\x00'（\r 就是 0x0d，也就是 13）
> ```
>

<br/>


---

### 0.2 圖解：連線階段（每條連線只做一次）

例子沿用整篇：`postgresql+psycopg://app:x@localhost:5432/loginapi_db`。

```mermaid
sequenceDiagram
    participant SA as SQLAlchemy
    participant DRV as psycopg
    participant LIB as libpq
    participant PG as PostgreSQL
    SA->>SA: ① 解析 URL，拆成 host=localhost, dbname=loginapi_db, user=app（實測）
    SA->>DRV: ② psycopg.connect(host=..., dbname=..., user=..., password=...)
    DRV->>LIB: ③ 組成 'host=localhost dbname=loginapi_db user=app password=x port=5432'（實測）
    LIB->>PG: ④ 開 TCP localhost:5432，送 StartupMessage（user=app, database=loginapi_db）
    PG-->>LIB: ⑤ 要求認證
    LIB->>PG: ⑥ 送密碼
    PG-->>LIB: ⑦ AuthenticationOk、ReadyForQuery
    LIB-->>SA: ⑧ 連線建好，放進 pool 重複使用
```

- ①③ 是實測（離線），見 [01-connection-url.md](01-connection-url.md) <u>Section 3.2</u>；④–⑦ 的訊息名稱引自 PostgreSQL protocol 文件，未實測。
- 這一段很貴（TCP + 認證），所以 SQLAlchemy 用 pool 把連線留著；之後的 query 直接跳到 <u>Section 0.3</u>。

<br/>

> **libpq 是什麼**：PostgreSQL 官方的 C client library，負責解析連線字串、建立連線、收發 wire protocol 訊息（引自官方文件，未實測）。
>
> - 上圖 ④–⑦ 跟PostgreSQL 對話的，都是 libpq。
> - 你不會直接呼叫它，是 psycopg 在底下呼叫。`psycopg[binary]` 內附 libpq 18.6（實測）。
> - psycopg、psycopg2、`psql` 都用 libpq，asyncpg 不用。完整說明見 [01-connection-url.md](01-connection-url.md) <u>Section 0</u>。

<br/>

> **libpq 屬於 client 端**：跑在你的 Python process 裡。
>
> ```mermaid
> flowchart TB
>     subgraph C["client：你的 Python process"]
>         APP["你的程式"] -->|"函式呼叫"| SA["SQLAlchemy"]
>         SA -->|"函式呼叫"| DRV["psycopg"]
>         DRV -->|"C 函式呼叫"| LIB["libpq"]
>     end
>     subgraph S["server：PostgreSQL process"]
>         PG["PostgreSQL"]
>     end
>     LIB ==>|"TCP + wire protocol<br>只有這一段過網路"| PG
> ```
>
> - 前三個箭頭都是同一個 process 裡的函式呼叫，只有 libpq 到 server 這一段過網路。
>

<br/>

> **psycopg 和 libpq 怎麼分工**：
> - psycopg 只轉換「值」，組 wire protocol 訊息和傳送都是 libpq 做的。
>
> | | 做什麼 | 依據 |
> |---|---|---|
> | **psycopg** | Python 值和 PostgreSQL 值格式互轉，例如 `42` → `b'42'`、`b'alice@example.com'` → `str` | 實測，<u>Section 0.3</u> |
> | **psycopg → libpq** | 把 SQL、參數 bytes、型別 oid 當函式參數交給 libpq | 讀 source（psycopg 3.3.8）：`_cursor_base.py:449` 呼叫 `send_query_params`，`pq/pq_ctypes.py:336` 呼叫 `PQsendQueryParams` |
> | **libpq** | 加上類型 byte 和長度，組成訊息，再送出去 | 引自 libpq / protocol 文件，未實測 |
>
> - 收資料時順序相反：libpq 收訊息、拆開，psycopg 再把 bytes 轉成 Python 物件。
>
> asyncpg 沒有 libpq，所以轉換值、組訊息、傳送三件事都由它自己做。

---

### 0.3 圖解：query 階段（每個 query 都做）

```mermaid
sequenceDiagram
    participant APP as 你的程式
    participant SA as SQLAlchemy
    participant DRV as psycopg
    participant LIB as libpq
    participant PG as PostgreSQL
    APP->>SA: conn.execute(text("... WHERE id = :id"), {"id": 42})
    SA->>SA: ① 編譯成 SELECT email FROM users WHERE id = %(id)s（實測）
    SA->>DRV: ② cursor.execute(sql, {"id": 42})
    DRV->>DRV: ③ 參數 42 轉成 bytes b'42'，型別 int2（實測）
    DRV->>LIB: ④ SQL 字串 + 參數 bytes
    LIB->>PG: ⑤ Parse、Bind、Execute 訊息（未實測）
    PG-->>LIB: ⑥ RowDescription（email 是 text）、DataRow b'alice@example.com'
    LIB-->>DRV: ⑦ 原始 bytes
    DRV->>DRV: ⑧ text bytes 轉成 Python str 'alice@example.com'（實測）
    DRV-->>SA: ⑨ ('alice@example.com',)
    SA-->>APP: ⑩ scalar_one() 回傳 'alice@example.com'
```

- 粗分工：①⑩ 是 SQLAlchemy；③⑧ 是 driver 的型別轉換；⑤⑥ 才是網路上真的傳的東西。
- `alice@example.com` 是示意的值；③⑧ 的轉換用這個值實測過（下面的輸出）。

實測（離線，psycopg 3.3.8 的 `Transformer`、`errors.lookup()`，不需要連線）：

```text
dump 42      : Int2Dumper oid 21 -> bytearray(b'42')
load oid 25  : TextLoader b'alice@example.com' -> 'alice@example.com' str
load oid 23  : IntLoader b'42' -> 42 int
SQLSTATE 42P01: psycopg.errors.UndefinedTable | base: ProgrammingError
SQLSTATE 23505: psycopg.errors.UniqueViolation | base: IntegrityError
SQLSTATE 42601: psycopg.errors.SyntaxError | base: ProgrammingError
```

- **參數**：`42` 被轉成 `b'42'`，型別標成 `int2`（oid 21）：psycopg 選了裝得下的最小整數型別。
- **結果**：server 回的是 bytes 加上型別 oid（25 = `text`、23 = `int4`），driver 依 oid 選 loader 轉成 `str` / `int`。
- **錯誤**：server 回的是 SQLSTATE 錯誤碼；driver 把它對應成 exception class。例如查不存在的 table 得到 `42P01`，在 Python 裡就是 `psycopg.errors.UndefinedTable`。

---

### 0.4 換 driver 改變了什麼

| 步驟 | psycopg | asyncpg |
|---|---|---|
| ① SQL 編譯 | `%(id)s` | `$1`（<u>Section 4</u> 實測） |
| ③⑧ 型別轉換 | psycopg 的 dumper / loader | asyncpg 自己的 codec |
| ④⑤ 送訊息 | 交給 libpq | asyncpg 自己組 wire protocol 訊息 |
| ⑥ server 看到的 | 同一種 wire protocol | 同一種 wire protocol |

- asyncpg 那一欄的 ③④⑤ 引自 asyncpg 官方文件，未實測。

> 換 driver 換掉的是 client 端的翻譯方式；server 端收到的東西一樣。兩者在架構上的位置見 <u>Section 1.1</u>。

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

- psycopg（3）指的是 psycopg 第 3 代。
    - 它是 Python 連 PostgreSQL 最常用的 driver，也是 psycopg2 的下一代。括號裡的 3 是用來區分它和 psycopg2 的。

---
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

### 2.3 三代 psycopg 對比

| | psycopg 1 | psycopg2 | psycopg 3 |
|---|---|---|---|
| 年代 | 1.0 在 2001 年 | 2000 年代中期（未查證確切年份） | 3.0 在 2021-10-13 發布 |
| 狀態 | 已停止維護 | 仍可使用，舊專案最常見 | 目前主力，新專案用這個 |
| Python | Python 2 | Python 2 → 3（新版只支援 3） | 只支援 Python 3 |
| pip 套件 | 沒有現代 PyPI 版本 | `psycopg2` / `psycopg2-binary` | `psycopg` / `psycopg[binary]` |
| import | `import psycopg`（未查證） | `import psycopg2` | `import psycopg` |
| SQLAlchemy URL | 不支援 | `postgresql+psycopg2://` | `postgresql+psycopg://` |
| 底層 | libpq | libpq | libpq |
| async | 沒有 | 沒有原生 async | `AsyncConnection` |
| 實測版本 | — | 2.9.13（自帶 libpq 17.11） | 3.3.8（自帶 libpq 18.6） |

- 年代來源：psycopg 1.0 的年份引自作者 Federico Di Gregorio 在 psycopg mailing list 的發言；3.0 的日期引自 psycopg.org 的發布文章。其餘欄位引自各自的官方文件，未實測，「實測版本」那一列除外。
- 實測版本來自 [01-connection-url.md](01-connection-url.md) <u>Section 0</u>：`psycopg2.extensions.libpq_version()` 是 `170011`，`psycopg.pq.version()` 是 `180006`。

名字為什麼這麼亂（推論，未查證官方命名說明）：

```text
psycopg 1：import psycopg    ← 原本的名字
psycopg2 ：import psycopg2   ← 大改寫成第 2 代，名字加上 2
psycopg 3：import psycopg    ← 第 1 代早已沒人用，第 3 代把原本的名字拿回來
```

> 現在看到 `import psycopg`，幾乎一定是第 3 代，可以用 `psycopg.__version__` 確認。升級舊專案到 SQLAlchemy 2.1 時，`postgresql://` 的預設 driver 已從 psycopg2 改成 psycopg 3，見 [01-connection-url.md](01-connection-url.md) <u>Section 3.3</u>。

---

### 2.4 誰能 sync、誰能 async

三代 psycopg 裡，`只有 psycopg 3 同時有 sync 和 asyncio 兩套 API`，而且寫法對稱：

```python
# sync
with psycopg.connect(url) as conn:
    conn.execute("SELECT 1")

# async：同一套 API，多了 await
async with await psycopg.AsyncConnection.connect(url) as conn:
    await conn.execute("SELECT 1")
```

| driver | sync | async |
|---|---|---|
| psycopg 3 | ✅ | ✅ 原生 `AsyncConnection` |
| psycopg2 | ✅ | ⚠️ 只有低階 async mode（`async_=True`），要 `await` 得另外裝 aiopg |
| asyncpg | ❌ | ✅ 只有 async |

- 以上引自 psycopg、psycopg2、aiopg 官方文件，未實測（沒有 PostgreSQL 可以連）。

> 同一個專案 sync 和 async 都要用時（例如 FastAPI 的 async endpoint + sync 的 Alembic migration），只裝 psycopg 3 就夠；用 asyncpg 的話，sync 那邊還要另一個 driver。

---

## 3. asyncpg

**asyncpg 和 psycopg 有關係嗎**：
- 沒有。兩個是獨立的專案，沒有共用程式碼，只是做同一件事：Python 連 PostgreSQL 的 driver。

| | psycopg | asyncpg |
|---|---|---|
| 開發者（未查證） | Federico Di Gregorio 起頭；psycopg 3 主要由 Daniele Varrazzo 開發 | MagicStack 團隊（也做了 uvloop） |
| 起點 | 2001 年的 psycopg 1（<u>Section 2.3</u>） | 2016 年左右，為 asyncio 設計（未查證） |
| 和 server 溝通 | 透過 libpq | 自己用 Cython 實作 wire protocol |

- 共通點只有兩個：名字裡的 `pg` 都代表 PostgreSQL；連的是同一個 server、同一種 wire protocol（<u>Section 1.1</u>）。
- 在 SQLAlchemy 裡 `+psycopg` 和 `+asyncpg` 二選一，但換 driver 不只改 URL：參數寫法、`sslmode`、LangGraph 支援都不同，見 <u>Section 6.2</u>。

---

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

**同一個查詢，三種寫法**：查 `users` 表 `id = 42` 的 email（<u>Section 1.1</u> 的例子）。執行結果未實測（沒有 PostgreSQL）。

**psycopg，sync：**

```python
from sqlalchemy import create_engine, text

engine = create_engine("postgresql+psycopg://app:x@localhost:5432/loginapi_db")

with engine.connect() as conn:
    email = conn.execute(
        text("SELECT email FROM users WHERE id = :id"), {"id": 42}
    ).scalar_one()
```

**psycopg，async：** 只換成 `create_async_engine`，URL 不變。

```python
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine("postgresql+psycopg://app:x@localhost:5432/loginapi_db")

async def get_email() -> str:
    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT email FROM users WHERE id = :id"), {"id": 42}
        )
        return result.scalar_one()
```

**asyncpg：** 程式和上一段一樣，只有 URL 改成 `+asyncpg`。

```python
engine = create_async_engine("postgresql+asyncpg://app:x@localhost:5432/loginapi_db")
```

ORM 寫法也一樣不用改，例如 `select(User.email).where(User.id == 42)`；`Session` / `AsyncSession` 的用法見 [../concept/01-connections-and-sessions/04-sqlalchemy-session.md](../concept/01-connections-and-sessions/04-sqlalchemy-session.md)。

**SQLAlchemy 幫你換參數符號**：三段程式都寫 `:id`，SQLAlchemy 依 driver 編譯成不同的 SQL。實測（離線，`stmt.compile(dialect=engine.dialect)`）：

```text
[sync  psycopg] paramstyle=pyformat        pool=QueuePool
   text():   SELECT email FROM users WHERE id = %(id)s
   select(): SELECT users.email FROM users WHERE users.id = %(id_1)s::INTEGER
[async psycopg] paramstyle=pyformat        pool=AsyncAdaptedQueuePool
   text():   SELECT email FROM users WHERE id = %(id)s
   select(): SELECT users.email FROM users WHERE users.id = %(id_1)s::INTEGER
[async asyncpg] paramstyle=numeric_dollar  pool=AsyncAdaptedQueuePool
   text():   SELECT email FROM users WHERE id = $1
   select(): SELECT users.email FROM users WHERE users.id = $1::INTEGER
```

- 直接用 driver 時要自己寫 `%s` 或 `$1`（<u>Section 3.2</u>）；經過 SQLAlchemy 只寫 `:id`，換 driver 不用改 SQL。
- ORM 的 `select()` 還會自動加上 `::INTEGER` cast，`text()` 不會。

> 經過 SQLAlchemy 時，換 driver 通常只要改 URL 的 `+driver`；但 `sslmode`（[01-connection-url.md](01-connection-url.md) <u>Section 4</u>）和 LangGraph 這類直接用 driver 的程式不在此列。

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
    Q1["有沒有 sync 的程式要連這個 DB？<br>例如 Alembic、腳本、<br>sync 的 FastAPI route"] -->|"有"| P["psycopg"]
    Q1 -->|"沒有，<br>全部都是 async"| Q2["要用 LangGraph 的<br>AsyncPostgresSaver 嗎？"]
    Q2 -->|"要"| P2["psycopg<br>（checkpointer 只依賴 psycopg）"]
    Q2 -->|"不用"| Q3["前面有 PgBouncer<br>transaction mode 嗎？"]
    Q3 -->|"有"| W["兩者都可以；<br>asyncpg 要關掉 statement cache"]
    Q3 -->|"沒有"| Q4["實測過 driver<br>是瓶頸嗎？"]
    Q4 -->|"是：例如<br>一次撈 10 萬列"| A["asyncpg"]
    Q4 -->|"不是，或還沒測"| P3["psycopg：<br>一個 driver 同時涵蓋<br>sync 和 async"]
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

### 6.3 psycopg 3 能取代 asyncpg 嗎

原則上可以，psycopg 3 也有 async。要改多少，看你怎麼用 asyncpg：

- **透過 SQLAlchemy**：基本上只要把 URL 的 `+asyncpg` 改成 `+psycopg`。
    - `text()`、`select()`、`AsyncSession` 不用改，SQLAlchemy 會依 driver 編譯成 `%(id)s` 或 `$1`（實測，見 <u>Section 4</u>）。
- **直接呼叫 asyncpg**：要改 code。
    - placeholder 從 `$1` 改成 `%s`。
    - `conn.fetch()`、`fetchrow()`、`copy_records_to_table()` 要改成 psycopg 的 cursor、`execute()`、`fetchall()`、`copy()`。

換之前要注意：

- **效能**：「asyncpg 快 2–3 倍」未實測。效能是選 asyncpg 的理由的話，先跑 <u>Section 5.2</u> 的 benchmark。
- **連線參數**：asyncpg 的 `ssl=` 要改回 libpq 的 `sslmode=`，見 [01-connection-url.md](01-connection-url.md) <u>Section 4.2</u>。
- **Windows**：psycopg 的 async 模式不支援預設的 `ProactorEventLoop`，要改用 `SelectorEventLoop`（引自 psycopg 文件，未實測）。

> 新專案直接選 psycopg 3；已經透過 SQLAlchemy 用 asyncpg 的專案，換過去的成本很低。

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
