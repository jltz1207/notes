---
title: Sharing a Database with LangGraph
aliases: [shared database, PostgresSaver pool, LangGraph checkpointer SQLAlchemy, raw_connection]
tags: [database, postgresql, connection-pool, sqlalchemy, psycopg, langgraph]
created: 2026-11-06
related: ["[[Connection Pooling]]", "[[Transactions and Autocommit]]", "[[SQLAlchemy Session]]"]
---

# SQLAlchemy 與 LangGraph 共用同一個 Database

> [!summary] TL;DR
> - 同一個 PostgreSQL database 可以同時放兩種 table：
>     - SQLAlchemy ORM 的 `users` / `orders` 等業務 table。
>     - LangGraph `PostgresSaver` 的 `checkpoints`、`checkpoint_blobs`、`checkpoint_writes`、`checkpoint_migrations`。
> - **做法 A（推薦）：共用 database、各自一個 pool**。SQLAlchemy 用自己的 `QueuePool`，LangGraph 用 psycopg_pool 的 `ConnectionPool`。
>     - ⚠️ 要算總數：`worker 數 × (SQLAlchemy 15 + LangGraph max_size)` 要小於 `max_connections`（實測預設 100），還要扣掉保留給 superuser 的 3 條。
> - **做法 B：共用 SQLAlchemy 的 pool**。原筆記的寫法 `PostgresSaver(engine.raw_connection())` **跑不起來**（引自原始碼，未實測）：
>     - `PostgresSaver` 只接受 psycopg 的 `Connection` 或 `ConnectionPool`，SQLAlchemy 給的是 proxy 物件，第一次用就 `TypeError`。
>     - `postgresql://` 在 SQLAlchemy 預設是 **psycopg2** driver，不是 LangGraph 需要的 psycopg 3。
>     - SQLAlchemy 借出的 connection 是 `autocommit=False`：`setup()` 會失敗（[02-transactions-and-autocommit.md](02-transactions-and-autocommit.md) <u>Section 5.3</u>），checkpoint 寫入也可能在歸還時被 rollback（推論）。
> - 推論：sync 的 `PostgresSaver` 用一把 `threading.Lock` 包住每次 DB 操作，**一個 saver 同一時間最多只用 1 條 connection**。pool 的 `max_size` 不必開大。

> [!info] 查證
> - 查證日期：2026-11-06。
> - **本篇沒有實測**：所有結論來自閱讀原始碼與官方文件，標「引自原始碼」或「推論」。
> - 原始碼版本（`pip download` 到 scratchpad 後閱讀，沒有安裝執行）：langgraph-checkpoint-postgres 3.2.0、SQLAlchemy 2.0.57、psycopg 3.3.8、psycopg-pool 3.3.3。
>     - 系列其他篇的實測版本是 SQLAlchemy 2.0.54、psycopg 3.3.5、psycopg-pool 3.3.1、langgraph-checkpoint-postgres 3.1.2。
> - `superuser_reserved_connections` 預設值引自 PostgreSQL 16 官方文件 *20.3 Connections and Authentication*，未實測。
> - 讀過的檔案：
>     - `langgraph/checkpoint/postgres/__init__.py`（`PostgresSaver.__init__`、`from_conn_string`、`setup`、`_cursor`）
>     - `langgraph/checkpoint/postgres/_internal.py`（`get_connection`）
>     - `sqlalchemy/engine/base.py`（`Engine.raw_connection`）、`sqlalchemy/pool/base.py`（`PoolProxiedConnection`、`reset_on_return`）
>     - `sqlalchemy/dialects/postgresql/__init__.py`（預設 driver）

---
## 1. 為什麼要共用？共用會出什麼問題？

### 1.1 這個設定在決定什麼

一個 FastAPI + LangGraph 的 app，通常同時需要：

- **業務資料**：使用者、訂單，用 SQLAlchemy ORM 讀寫（[04-sqlalchemy-session.md](04-sqlalchemy-session.md)）。
- **agent 狀態**：LangGraph 每一步的 checkpoint，用 `PostgresSaver` 存（[../../../ai/agent/04-persistence/01-checkpointer-and-thread-id.md](../../../ai/agent/04-persistence/01-checkpointer-and-thread-id.md)）。

兩者放在同一個 PostgreSQL database，可以少維護一台 server。要決定的是：**connection 要不要共用同一個 pool？**

- 兩個 library 各自需要不同的 connection 設定：
    - LangGraph 要 psycopg 3、`autocommit=True`。
    - SQLAlchemy ORM 預設是 `autocommit=False`。
- 每多一個 pool，就多佔一批 `max_connections` 的名額（[03-connection-pooling.md](03-connection-pooling.md) <u>Section 6</u>）。

---
### 1.2 圖解：做法 A 和做法 B

```mermaid
graph LR
    subgraph App["一個 uvicorn worker process"]
        ORM["SQLAlchemy Session<br/>users / orders"]
        LG["PostgresSaver<br/>checkpoints"]
        subgraph A["做法 A：兩個 pool"]
            QP["QueuePool<br/>5 + 10 條<br/>autocommit=False"]
            CP["psycopg_pool ConnectionPool<br/>max_size=10<br/>autocommit=True"]
        end
    end
    DB[("PostgreSQL dbname<br/>max_connections=100")]
    ORM --> QP
    LG --> CP
    QP --> DB
    CP --> DB
```

- 兩個 pool 的 `autocommit` 設定不同，所以可以各自滿足 ORM 和 `PostgresSaver`。
- 代價是 connection 相加：一個 worker 最多佔 15 + 10 = 25 條。

```mermaid
graph LR
    subgraph App["一個 uvicorn worker process"]
        ORM["SQLAlchemy Session"]
        LG["PostgresSaver"]
        QP["QueuePool（共用）<br/>autocommit=False"]
    end
    DB[("PostgreSQL dbname")]
    ORM --> QP
    LG -->|"engine.raw_connection()<br/>⚠️ TypeError、autocommit 不對"| QP
    QP --> DB
```

- 做法 A：兩條路互不干擾，各自的 connection 設定不同也沒關係。代價是 connection 總數變多。
- 做法 B：省 connection，但 LangGraph 拿到的 connection 型別和設定都不符合它的要求（<u>Section 3</u>）。

---
## 2. 做法 A：共用 database、各自一個 pool（推薦）

### 2.1 怎麼設定

原筆記的 code 方向正確，但少了兩個設定。修正版（未實測）：

```python
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from sqlalchemy import create_engine
from langgraph.checkpoint.postgres import PostgresSaver

# psycopg 的 conninfo 不認得 "+psycopg"，所以兩個 URL 要分開寫
PG_URL = "postgresql://user:pass@localhost:5432/dbname"
SA_URL = "postgresql+psycopg://user:pass@localhost:5432/dbname"

# 1. SQLAlchemy engine（ORM 用）：明確指定 psycopg 3
engine = create_engine(SA_URL)

# 2. psycopg pool（LangGraph 用）：autocommit 與 dict_row
pool = ConnectionPool(
    conninfo=PG_URL,
    max_size=10,
    kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    open=True,
)

# 3. checkpointer
checkpointer = PostgresSaver(pool)
checkpointer.setup()   # 第一次部署時執行一次
```

和原筆記的差異：

- **`kwargs={"autocommit": True, ...}`**：沒有它，`setup()` 會因為 `CREATE INDEX CONCURRENTLY` 失敗。這在 [02-transactions-and-autocommit.md](02-transactions-and-autocommit.md) <u>Section 5.3</u> **實測過**。
- **`prepare_threshold=0`、`row_factory=dict_row`**：照抄 `PostgresSaver.from_conn_string()` 自己開 connection 時用的參數（引自原始碼 3.2.0）。
    - 3.2.0 的 `_cursor()` 每次都用 `conn.cursor(binary=True, row_factory=dict_row)`，自己指定了 `dict_row`。推論：connection 層沒設 `dict_row` 也不影響 `PostgresSaver`。仍照官方寫法設定，未實測。
- **`create_engine(SA_URL)` 用 `postgresql+psycopg://`**：只寫 `postgresql://` 時，SQLAlchemy 預設用 psycopg2（`sqlalchemy/dialects/postgresql/__init__.py`：`base.dialect = dialect = psycopg2.dialect`，引自原始碼）。這樣一個 app 就要裝兩種 driver。
- **`PG_URL` 不能加 `+psycopg`**：psycopg 把 URL 直接交給 libpq，而 libpq 的 URI 只接受 `postgresql://` 或 `postgres://`（引自 PostgreSQL 官方文件 *34.1.1 Connection Strings*，未實測）。
- **`open=True`**：沒有明確 `close()` 會在程式結束時出錯，見 [03-connection-pooling.md](03-connection-pooling.md) <u>Section 7</u>。實務上綁在 FastAPI 的 lifespan。

---
### 2.2 connection 總數怎麼算

原筆記的 comment：「Make sure the sum of max_size for both pools doesn't exceed Postgres limits!」。具體算法：

- 每個 worker process 各有一份 engine 和 pool（[03-connection-pooling.md](03-connection-pooling.md) <u>Section 3</u>）。
- 每個 worker 最多：SQLAlchemy `pool_size + max_overflow` = 5 + 10 = 15，加上 LangGraph `max_size` = 10，共 **25** 條。

逐一代入 worker 數：

- 3 個 worker：3 × 25 = **75** 條 → 小於 97，可以。
- 4 個 worker：4 × 25 = **100** 條 → 大於 97，**尖峰時會被拒絕**。

<br/>

> **為什麼上限是 97，不是 100**：
>
> `max_connections` 實測預設 `100`（[01-connection-and-session.md](01-connection-and-session.md) <u>Section 2</u>）。但 `superuser_reserved_connections` 預設 `3`，這 3 條只留給 superuser（引自 PostgreSQL 16 官方文件，未實測）。
> - 一般使用者最多 100 − 3 = **97** 條。
> - 超過時，新的 connection 會被 server 拒絕（錯誤訊息未實測）。

<br/>

> **LangGraph 的 pool 其實用不到 10 條**（推論，引自原始碼 3.2.0）：
>
> `PostgresSaver._cursor()` 的第一行是 `with self.lock, _internal.get_connection(self.conn) as conn:`，`self.lock` 是 `__init__` 建立的 `threading.Lock()`。
> - 同一個 `PostgresSaver` 物件，任何時間只有一個 thread 能拿到 connection。
> - 所以一個 saver 同一時間最多從 pool 借 **1** 條。
> - async 版 `AsyncPostgresSaver` 也一樣，用的是 `asyncio.Lock()`（`aio.py`）。
>
> 推論：每個 worker 只有一個 saver 的話，`max_size=2` 就夠，4 個 worker 變成 4 × (15 + 2) = 68 條。未實測吞吐量差異。

---
## 3. 做法 B：共用 SQLAlchemy 的 pool

### 3.1 原筆記的寫法

```python
from sqlalchemy import create_engine
from langgraph.checkpoint.postgres import PostgresSaver

engine = create_engine("postgresql://user:pass@localhost:5432/dbname")

with engine.raw_connection() as raw_conn:
    checkpointer = PostgresSaver(raw_conn)
    # checkpointer.setup()
    app = workflow.compile(checkpointer=checkpointer)
    app.invoke({"messages": [...]}, config={"configurable": {"thread_id": "1"}})
```

- `engine.raw_connection()` 從 SQLAlchemy 的 pool 借一條 DBAPI connection（引自原始碼：`return self.pool.connect()`）。
- `with` 可以用：`PoolProxiedConnection.__exit__` 會呼叫 `close()`，把 connection 歸還 pool（引自原始碼）。
- 問題在 `PostgresSaver(raw_conn)` 這一行，見 <u>Section 3.2</u>。

---
### 3.2 為什麼跑不起來

以下三個問題都來自閱讀原始碼，**未實測**。

```mermaid
flowchart TD
    S["PostgresSaver(raw_conn)"] --> Q1{"① driver 是 psycopg 3 嗎？"}
    Q1 -->|"否：postgresql:// 預設 psycopg2"| F1["raw_conn 底下是 psycopg2 connection<br/>LangGraph 用不了"]
    Q1 -->|"是：改成 postgresql+psycopg://"| Q2{"② 型別是 psycopg.Connection 嗎？"}
    Q2 -->|"否：是 SQLAlchemy 的 _ConnectionFairy"| F2["setup() / invoke() 時<br/>TypeError: Invalid connection type"]
    Q2 -->|"是：改傳 raw_conn.driver_connection"| Q3{"③ autocommit=True 嗎？"}
    Q3 -->|"否：SQLAlchemy 借出的預設"| F3["setup() 失敗：CONCURRENTLY<br/>寫入未 commit，歸還時被 rollback"]
    Q3 -->|"是：手動設定"| W["可以跑，但要記得改回來<br/>見 Section 3.3"]
```

- **① driver**：`postgresql://` 在 SQLAlchemy 預設是 psycopg2（<u>Section 2.1</u>）。
- **② 型別**：`_internal.get_connection()` 只認兩種型別，其他一律報錯（引自原始碼 3.2.0）：
    ```python
    if isinstance(conn, Connection):        # psycopg.Connection
        yield conn
    elif isinstance(conn, ConnectionPool):  # psycopg_pool.ConnectionPool
        with conn.connection() as conn:
            yield conn
    else:
        raise TypeError(f"Invalid connection type: {type(conn)}")
    ```
    - `raw_connection()` 回傳的是 SQLAlchemy 的 `PoolProxiedConnection`（實際類別 `_ConnectionFairy`），不是 `psycopg.Connection`。
    - `PostgresSaver.__init__` 不檢查型別，所以建構時不會報錯。要到第一次 `setup()` 或 `invoke()` 呼叫 `_cursor()` 時才 `TypeError`。
    - 真正的 psycopg connection 在 `raw_conn.driver_connection`。
- **③ autocommit**：SQLAlchemy 借出的 connection 是 `autocommit=False`。
    - `setup()` 會撞上 `CREATE INDEX CONCURRENTLY`（[02-transactions-and-autocommit.md](02-transactions-and-autocommit.md) <u>Section 5.3</u> 實測的錯誤）。
    - 推論：`put()` 等寫入用的是 `conn.pipeline()`。pipeline 結束時只 sync、不 commit（引自 psycopg 3.3.8 `_pipeline.py`）。所以寫入會留在 driver 自動開的 transaction 裡。
    - 推論：connection 歸還時，SQLAlchemy pool 預設 `reset_on_return="rollback"`（引自原始碼 `pool/base.py`），這些 checkpoint 就被 rollback 掉了。

---
### 3.3 硬要共用的話（未實測）

```python
engine = create_engine("postgresql+psycopg://user:pass@localhost:5432/dbname")

raw = engine.raw_connection()
pg = raw.driver_connection          # 真正的 psycopg.Connection
try:
    pg.autocommit = True            # 剛借出、IDLE 狀態才能改
    checkpointer = PostgresSaver(pg)
    app = workflow.compile(checkpointer=checkpointer)
    app.invoke({"messages": [...]}, config={"configurable": {"thread_id": "1"}})
finally:
    pg.autocommit = False           # ⚠️ 改回來再歸還
    raw.close()                     # 歸還 SQLAlchemy pool
```

> [!warning] 沒改回 `autocommit` 會污染下一個 ORM 借用者
> `autocommit` 是 connection 上的設定，會跟著 connection 回到 pool。[03-connection-pooling.md](03-connection-pooling.md) <u>Section 4</u> 實測過 `SET timezone` 會殘留給下一個借用者。
> 推論：這裡是直接改 driver 物件，SQLAlchemy 不知道 autocommit 被改過，不會自動改回。下一個 ORM `Session` 借到這條 connection 時，`with SessionLocal.begin()` 的 rollback 會失效，每個 statement 各自 commit。

做法 B 的其他代價（推論）：

- 這條 connection 在 `with` / `try` 期間一直被 LangGraph 佔住，ORM 能用的少一條。
- `PostgresSaver` 綁在一條 connection 上，graph 不能活得比這段 code 久。做法 A 的 saver 綁在 pool 上，可以在 app 啟動時建立一次。

---
## 4. 該選哪一個？

```mermaid
flowchart TD
    Q{"workers × (ORM pool + LangGraph pool) 小於 97 嗎？"}
    Q -->|"是：3 workers × 25 = 75"| A["做法 A：各自一個 pool"]
    Q -->|"否：4 workers × 25 = 100"| R{"能把 LangGraph max_size 調小嗎？"}
    R -->|"能：4 × (15 + 2) = 68"| A
    R -->|"還是不夠"| P["加 PgBouncer，或調高 max_connections<br/>（本篇未涵蓋）"]
    Q -.->|"⚠️ 為了省 connection 改用做法 B"| B["型別、autocommit 都要手動處理<br/>漏一步就丟 checkpoint"]
```

- 預設選做法 A。connection 不夠時，先調小 LangGraph 的 `max_size`（<u>Section 2.2</u>），而不是改用做法 B。
- PgBouncer 與調高 `max_connections` 不在本篇範圍。

---
## Self-Test

1. 為什麼做法 A 需要兩個不同的 URL？
2. 4 個 uvicorn worker，每個都有 SQLAlchemy 預設 pool 和 `max_size=10` 的 LangGraph pool，在預設的 PostgreSQL 上會發生什麼？
3. 為什麼一個 sync `PostgresSaver` 同一時間最多只用 1 條 connection？
4. `PostgresSaver(engine.raw_connection())` 建構時會報錯嗎？什麼時候才報錯？
5. 就算改傳 `driver_connection`，為什麼 checkpoint 還是可能沒存進去？
6. 做法 B 用完 connection，為什麼要把 `autocommit` 改回 `False`？

<details>
<summary>答案</summary>

1. SQLAlchemy 需要 `postgresql+psycopg://` 才會用 psycopg 3，預設的 `postgresql://` 是 psycopg2。psycopg 自己的 conninfo 不認得 `+psycopg`，要用 `postgresql://`。
2. 4 × (15 + 10) = 100 條，超過一般使用者可用的 97 條（100 − 3 條 superuser 保留）。尖峰時新的 connection 會被拒絕。
3. `_cursor()` 用 `with self.lock` 包住借 connection 和整段操作，`self.lock` 是 `threading.Lock()`，同一時間只有一個 thread 能進去。
4. 不會。`__init__` 不檢查型別。第一次 `setup()` / `invoke()` 呼叫 `_internal.get_connection()` 時，才因為不是 `psycopg.Connection` 或 `ConnectionPool` 而 `TypeError`。
5. SQLAlchemy 借出的 connection 是 `autocommit=False`。寫入走 pipeline，pipeline 結束不會 commit，transaction 還開著；歸還時 SQLAlchemy pool 預設 rollback，checkpoint 就被撤銷（推論）。
6. `autocommit` 會跟著 connection 回到 pool。SQLAlchemy 不知道它被改過，下一個 ORM 借用者會在 autocommit 下執行，`begin()` 的 rollback 保護失效（推論）。

</details>
