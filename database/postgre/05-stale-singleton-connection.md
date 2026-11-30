---
title: Stale Singleton Connection
aliases: [stale connection, server closed the connection unexpectedly, AsyncPostgresSaver from_conn_string, idle connection killed]
tags: [database, postgresql, troubleshooting, psycopg, psycopg-pool, langgraph, checkpointer]
created: 2026-11-06
related: ["[[Connection Pooling]]", "[[PostgreSQL Connection URL]]", "[[asyncpg vs psycopg]]"]
---

# Stale Singleton Connection

> 查證日期：2026-11-06 ｜ 本篇的錯誤訊息 `consuming input failed: server closed the connection unexpectedly` 來自**原專案實際發生的錯誤**。重現步驟和修法**未實測**：撰寫時沒有可用的 PostgreSQL。標「實測（離線）」的部分只讀了套件原始碼和 signature：Python 3.14.4、langgraph-checkpoint-postgres 3.2.0、psycopg 3.3.8、psycopg-pool 3.3.3。

---

## TL;DR

- `AsyncPostgresSaver.from_conn_string()` 只開**一條** `AsyncConnection`，沒有 pool、不會重連、也不做健康檢查。
- 把它放在 app 的 lifespan 裡、存成 global，等於整個 process 的所有 request 共用這一條 connection。
- 這條 connection 一旦被 server 或中間的 proxy 切斷（閒置太久、DB 重啟、網路中斷），**之後每一個 request 都會失敗**，直到重啟 app。
- 症狀：剛啟動時正常，放一個晚上之後開始出錯：`psycopg.OperationalError: consuming input failed: server closed the connection unexpectedly`。
- 修法：改用 `psycopg_pool.AsyncConnectionPool`，傳給 `AsyncPostgresSaver(pool)`，並設定 `check`、`max_idle`、`max_lifetime`。⚠️ 要自己補上 `from_conn_string()` 原本幫你設的三個 connection 參數。

---

## 1. 症狀

原專案是一個 FastAPI + LangGraph 的 chat API：
- 剛啟動時，`/chat` 正常
- 隔天早上（或 DB 重啟後），第一個 `/chat` 失敗：

```
psycopg.OperationalError: consuming input failed: server closed the connection unexpectedly
```

- 錯誤發生在 **request 時**，不是啟動時。這是線索：啟動時連得上，表示 URL、帳密、網路都沒問題，壞掉的是「之後」的某件事。

---

## 2. 原因

### 2.1 有問題的程式

```python
# persistence/client.py
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from app.core.config import settings

_saver: AsyncPostgresSaver | None = None


def get_checkpointer() -> AsyncPostgresSaver:
    if _saver is None:
        raise RuntimeError("Checkpointer not initialized - call checkpointer_lifespan() at startup")
    return _saver


@asynccontextmanager
async def checkpointer_lifespan():
    global _saver
    # psycopg 不認得 SQLAlchemy 的 +psycopg，見 01-connection-url.md Section 3
    clean_url = settings.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")
    async with AsyncPostgresSaver.from_conn_string(clean_url) as saver:
        await saver.setup()
        _saver = saver          # 這一個 saver 會被所有 /chat request 共用
        yield
        _saver = None
```

---

### 2.2 `from_conn_string()` 實際做了什麼

實測（離線）：langgraph-checkpoint-postgres 3.2.0 的原始碼：

```python
@classmethod
@asynccontextmanager
async def from_conn_string(cls, conn_string, *, pipeline=False, serde=None):
    async with await AsyncConnection.connect(
        conn_string, autocommit=True, prepare_threshold=0, row_factory=dict_row
    ) as conn:
        ...
        yield cls(conn=conn, serde=serde)
```

- 只呼叫一次 `AsyncConnection.connect()`，得到**一條** connection。
- 這條 connection 會一直用到離開 `async with` 為止，也就是 app 關閉的時候。
- 同時設了三個參數：`autocommit=True`、`prepare_threshold=0`、`row_factory=dict_row`。改用 pool 時要自己補上，見 <u>Section 4.1</u>。

---

### 2.3 圖解：同一條 connection，從啟動到出錯

時間軸是示意，用來說明順序；proxy 的 idle timeout 長度依服務而不同。

```mermaid
sequenceDiagram
    participant App as FastAPI process
    participant Proxy as 雲端 proxy / pooler
    participant DB as PostgreSQL
    Note over App,DB: 09:00 lifespan：from_conn_string() 開出唯一一條 connection（示意）
    App->>DB: 09:01 /chat → aget_tuple() ✅
    Note over App,Proxy: 09:01 之後沒有 request，connection 閒置
    Proxy--xDB: 09:11 閒置超過 timeout，proxy 切斷（示意）
    Note over App: App 不知道 socket 已經死了
    App->>Proxy: 隔天 08:30 /chat → aget_tuple() → cur.execute()
    Proxy-->>App: ❌ OperationalError：server closed the connection unexpectedly
    App->>Proxy: 08:31 /chat
    Proxy-->>App: ❌ 還是失敗：同一條死掉的 connection，沒有重連
```

- 從切斷到下一個 request 之間，app 端完全沒有察覺。只有在下一次送 query 時才會發現。
- 最嚴重的是最後一行：不是失敗一次就恢復，而是**之後每個 request 都失敗**，直到重啟 app。

錯誤在 LangGraph 裡的呼叫路徑（來自原專案的 traceback）：

```
graph.astream_events(...)
  → AsyncPregelLoop.__aenter__
    → checkpointer.aget_tuple(...)
      → cur.execute(...)          ← 在已經死掉的 socket 上送 query
        → psycopg.OperationalError
```

---

### 2.4 誰會切斷閒置的 connection

| 誰 | 什麼時候 | 是否可以控制 |
|---|---|---|
| 託管 PostgreSQL 前面的 proxy / pooler（Supabase、Neon、RDS Proxy 等） | 閒置超過服務的 timeout | 通常不行 |
| NAT、防火牆、load balancer | 閒置的 TCP 連線超過 timeout | 有時可以 |
| PostgreSQL 自己 | `idle_session_timeout`（PG 14+）、重啟、failover | 可以 |
| 網路 | 中斷 | 不行 |

- 上表依各服務的一般行為整理，具體 timeout 數值未查證。
- 共同點：**app 端都不會收到通知**，只有下次使用時才會發現。

---

## 3. 重現（未實測）

### 3.1 思路

不用等一個晚上。在 app 拿到 connection 之後，從另一條 connection 用 `pg_terminate_backend()` 把它砍掉，就可以模擬「被 server 切斷」。

- 這個方法在 sync 的 pool 上實測過，見 [../concept/01-connections-and-sessions/03-connection-pooling.md](../concept/01-connections-and-sessions/03-connection-pooling.md) <u>Section 5.3</u>。
- 那裡得到的錯誤是 `AdminShutdown: terminating connection due to administrator command`，和原專案的 `server closed the connection unexpectedly` 不同。
- 錯誤訊息取決於 connection 是**怎麼被切斷的**：
    - server 主動結束：server 會先送出一個 FATAL 訊息，所以是 `AdminShutdown`
    - 中間的 proxy 直接關掉 socket：client 收不到任何說明，所以是 `server closed the connection unexpectedly`
    - 兩者都是 `psycopg.OperationalError` 的子類別（推論，依 psycopg 的 exception 階層）

---

### 3.2 重現程式

```python
# repro_stale.py
import asyncio

import psycopg
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

DSN = "postgresql://postgres:postgres@localhost:5432/postgres"
CONFIG = {"configurable": {"thread_id": "thread-1"}}


async def kill_saver_connection() -> None:
    # 用另一條 connection 砍掉 application_name = 'stale-demo' 的 backend
    async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
        await admin.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE application_name = 'stale-demo'"
        )


async def main() -> None:
    async with AsyncPostgresSaver.from_conn_string(
        DSN + "?application_name=stale-demo"
    ) as saver:
        await saver.setup()
        print("1st:", await saver.aget_tuple(CONFIG))   # thread 不存在，預期 None

        await kill_saver_connection()

        for label in ("2nd", "3rd"):
            try:
                print(f"{label}:", await saver.aget_tuple(CONFIG))
            except psycopg.OperationalError as e:
                print(f"{label}:", type(e).__name__, "-", e)


asyncio.run(main())
```

預期結果（推論，未實測）：
- `1st`：`None`
- `2nd`：`OperationalError` 的子類別，訊息是 `terminating connection due to administrator command`
- `3rd`：**仍然失敗**，因為沒有重連。訊息可能變成 `the connection is closed`

`application_name=stale-demo` 讓這條 connection 在 `pg_stat_activity` 裡容易被找到，參數說明見 [01-connection-url.md](01-connection-url.md) <u>Section 5</u>。

---

## 4. 修法

### 4.1 修法一：改用 `AsyncConnectionPool`（建議）

實測（離線）：`AsyncPostgresSaver.__init__` 的 `conn` 參數型別是：

```python
Conn = AsyncConnection[DictRow] | AsyncConnectionPool[AsyncConnection[DictRow]]
```

傳 pool 進去時，saver 的每個操作都會用 `async with pool.connection()` **各借一次、用完歸還**（讀自 `_ainternal.get_connection()` 原始碼）。

```python
# persistence/client.py（修正後，未實測）
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import settings

_saver: AsyncPostgresSaver | None = None


@asynccontextmanager
async def checkpointer_lifespan():
    global _saver
    clean_url = settings.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")
    async with AsyncConnectionPool(
        conninfo=clean_url,
        min_size=1,
        max_size=10,
        open=False,                # 交給 async with 開啟（__aenter__ 會呼叫 open()）
        # from_conn_string() 原本幫你設的三個參數，改用 pool 時要自己補上
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        check=AsyncConnectionPool.check_connection,   # 借出前先確認 connection 還活著
        max_idle=300,              # 閒置 5 分鐘就關掉，要比 proxy 的 idle timeout 短
        max_lifetime=1800,         # 不管有沒有在用，30 分鐘就換一條新的
    ) as pool:
        saver = AsyncPostgresSaver(pool)
        await saver.setup()
        _saver = saver
        yield
        _saver = None
```

每個參數在防什麼：

| 參數 | 擋住的情況 |
|---|---|
| `check=AsyncConnectionPool.check_connection` | 借出前送一個空 query。如果 connection 已經死了，就丟掉、換一條新的，request 不會看到錯誤 |
| `max_idle=300` | 閒置的 connection 在 proxy 動手之前先由 pool 自己關掉 |
| `max_lifetime=1800` | 定期汰換，避免一條 connection 用好幾天 |
| `kwargs` 三個參數 | 讓 pool 開出的 connection 和 `from_conn_string()` 開出的一樣 |

- `check_connection` 的實作讀自 psycopg-pool 3.3.3 原始碼：autocommit 時執行 `await conn.execute("")`，否則先切換成 autocommit 再執行。
- `open=False` 加上 `async with` 的行為讀自原始碼：`__aenter__` 會執行 `await self.open()`。
- `max_idle`、`max_lifetime` 的預設值是 600 和 3600（實測 signature）。設成 300 / 1800 是示意，要依 proxy 的實際 timeout 調整。

> [!warning] 少了 `kwargs` 會發生什麼
> 少了 `autocommit=True`：`setup()` 裡的 `CREATE INDEX CONCURRENTLY` 不能在 transaction 裡執行，會失敗（見 [../concept/01-connections-and-sessions/02-transactions-and-autocommit.md](../concept/01-connections-and-sessions/02-transactions-and-autocommit.md)）。少了 `row_factory=dict_row`：saver 會用 `row["..."]` 讀 tuple，也會出錯。以上是推論：依 `Conn` 的型別要求 `DictRow`，以及 02 篇的實測。

---

### 4.2 圖解：同一個情境，換成 pool 之後

```mermaid
sequenceDiagram
    participant App as FastAPI process
    participant Pool as AsyncConnectionPool
    participant DB as PostgreSQL
    Note over Pool,DB: 09:00 lifespan：pool 開出 1 條 connection（min_size=1）
    App->>Pool: 09:01 /chat → pool.connection()
    Pool-->>App: 借出 connection A ✅，用完歸還
    Note over Pool: 09:06 A 閒置超過 max_idle=300，pool 自己關掉 A
    App->>Pool: 隔天 08:30 /chat → pool.connection()
    Pool->>DB: 沒有可用的 connection，開新的 B
    Pool->>DB: check_connection(B) ✅
    Pool-->>App: 借出 B ✅
```

- 和 <u>Section 2.3</u> 用的是同一條時間軸（示意）。差別在 09:06：pool 搶在 proxy 動手前，自己關掉閒置的 connection。
- 就算 proxy 先切斷了，`check` 也會在借出前發現，換一條新的。request 不會看到錯誤。

---

### 4.3 修法二、三：retry 與 keepalive

**修法二：遇到 `OperationalError` 就重連再試一次**
- 可以處理所有斷線的情況，但要自己寫重連邏輯，而且失敗的那次 request 要多花一次往返的時間。
- 寫在 checkpointer 外面時，要注意 LangGraph 的 graph 執行到一半時重試是否安全（推論，未查證）。

**修法三：TCP keepalive**

在 connection URL 加上 libpq 參數：

```
postgresql://app:...@db:5432/loginapi_db?keepalives=1&keepalives_idle=30&keepalives_interval=10&keepalives_count=5
```

- 閒置 30 秒後開始送 TCP keepalive 封包，每 10 秒一次，連續 5 次沒有回應就判定斷線（引自 libpq 文件，未實測）。
- 能防止 **NAT / 防火牆**因為 TCP 閒置而切斷。
- 防不了：
    - DB 重啟
    - 依 PostgreSQL protocol 層判斷閒置的 pooler：TCP keepalive 封包不算 query，對它來說 connection 仍然閒置（推論）

---

### 4.4 三種修法的比較

| 情況 | pool + `check` + `max_idle` | retry | keepalive |
|---|---|---|---|
| proxy / pooler 切斷閒置 connection | ✅ | ✅（失敗一次後重連） | ⚠️ 看 proxy 的判斷方式 |
| NAT / 防火牆切斷 TCP | ✅ | ✅ | ✅ |
| DB 重啟 / failover | ✅ | ✅ | ❌ |
| 多個 request 並行 | ✅ 每個 request 各借一條 | ❌ 仍然共用一條 | ❌ 仍然共用一條 |

上表是推論，依各修法的機制整理，未實測。

- 只有 pool 同時解決「死掉的 connection」和「所有 request 擠在一條 connection 上」這兩個問題。後者見 [../concept/01-connections-and-sessions/03-connection-pooling.md](../concept/01-connections-and-sessions/03-connection-pooling.md) <u>Section 2</u>。

---

## Self-Test

1. 為什麼這個 bug 在剛啟動時不會出現，放一個晚上才出現？
2. `AsyncPostgresSaver.from_conn_string()` 開了幾條 connection？出錯後會自己重連嗎？
3. 用 `pg_terminate_backend()` 重現時，錯誤訊息為什麼和原專案的不同？
4. 改用 `AsyncConnectionPool` 時，`kwargs` 裡要補哪三個參數？為什麼？
5. 只加 TCP keepalive，能不能擋住 DB 重啟造成的錯誤？

<details>
<summary>答案</summary>

1. 剛啟動時那條 connection 是新的。閒置一段時間後，proxy、NAT 或 DB 會切斷它，但 app 端不會收到通知，要等到下一次送 query 才會出錯。
2. 一條（`AsyncConnection.connect()` 只呼叫一次）。不會重連，所以之後每個 request 都會失敗，直到重啟 app。
3. `pg_terminate_backend()` 是 server 主動結束，會先送出 FATAL 訊息，所以是 `AdminShutdown`；proxy 直接關掉 socket 時，client 收不到說明，所以是 `server closed the connection unexpectedly`。兩者都是 `OperationalError`。
4. `autocommit=True`、`prepare_threshold=0`、`row_factory=dict_row`。這三個是 `from_conn_string()` 原本幫你設的；少了 `autocommit`，`setup()` 的 `CREATE INDEX CONCURRENTLY` 會失敗，少了 `dict_row`，saver 讀不到 dict 格式的 row。
5. 不能。keepalive 只能讓 TCP 連線不被當成閒置；DB 重啟後 connection 已經不存在，還是需要 pool 的 `check` 或重連邏輯。

</details>
