---
title: Transactions and Autocommit
aliases: [transaction block, autocommit, BEGIN COMMIT ROLLBACK, savepoint, CREATE INDEX CONCURRENTLY]
tags: [database, postgresql, transaction, psycopg, langgraph]
created: 2026-09-18
related: ["[[Connection and Session]]", "[[Connection Pooling]]", "[[SQLAlchemy Session]]"]
---

# Transaction 與 Autocommit

> [!summary] TL;DR
> - **transaction block** 是 `BEGIN` 到 `COMMIT` / `ROLLBACK` 之間的一組 SQL，要嘛全部生效，要嘛全部不生效。
> - PostgreSQL server 本身**沒有 autocommit 開關**。沒有 `BEGIN` 的 statement，server 會把它當成一個獨立的 transaction 直接 commit。
> - `autocommit=False` 是 **driver** 的行為：psycopg 會在第一個 statement 前**自動送出 `BEGIN`**，直到你 `commit()` 或 `rollback()`。
> - `autocommit=False` 下只做 `SELECT` 也會開 transaction。connection 會停在 `idle in transaction`，直到 commit / rollback。
> - `CREATE INDEX CONCURRENTLY` 不能在 transaction block 裡執行。LangGraph 的 `PostgresSaver.setup()` 會用到它，所以 connection 必須是 `autocommit=True`。

> [!info] 查證
> - 查證日期：2026-09-18 ｜ PostgreSQL 16.2、Python 3.14.4、psycopg 3.3.5、psycopg-pool 3.3.1、langgraph-checkpoint-postgres 3.1.2

---
## 1. Transaction block

```sql
BEGIN;                                                     -- 開始
  UPDATE accounts SET balance = balance - 100 WHERE id = 1;
  UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;                                                    -- 兩筆一起生效；出錯就 ROLLBACK，兩筆都不生效
```

- 一個 transaction 是一個 **unit of work**：多個 `INSERT` / `UPDATE` / `DELETE` 綁成一個整體。
- `COMMIT` 之前，其他 connection 看不到這些變更。
    - 這點在 PostgreSQL 的所有 isolation level 都成立，不是 `read committed` 才有，見 [../02-concurrency/01-mvcc-and-snapshots.md](../02-concurrency/01-mvcc-and-snapshots.md) <u>Section 2.4</u>。

---
## 2. Autocommit 到底是誰的設定？

原筆記寫「Transaction block = `Autocommit = False`」。這句在 driver 層成立，但容易誤以為是 server 的模式切換。實際上分兩層：

```mermaid
graph TD
    subgraph Driver["Driver 層（psycopg）"]
        F["autocommit=False（預設）<br/>第一個 statement 前自動送 BEGIN"]
        T["autocommit=True<br/>原封不動送出 statement"]
    end
    subgraph Server["Server 層（PostgreSQL）"]
        B["收到 BEGIN → 進入 transaction block<br/>等 COMMIT / ROLLBACK"]
        I["沒有 BEGIN → 每個 statement<br/>自己就是一個 transaction，執行完即 commit"]
    end
    F --> B
    T --> I
```

- `autocommit` 只存在於 driver：它決定要不要自動送 `BEGIN`。
- Server 只看有沒有收到 `BEGIN`，沒有就每個 statement 自己 commit。

---
### 實測：driver 實際送了什麼

打開 server 的 `log_statement = 'all'`，執行：

```python
with psycopg.connect(DSN) as c:                       # autocommit=False
    c.execute("INSERT INTO t2 VALUES (10) /* first */")
    with c.transaction():
        c.execute("INSERT INTO t2 VALUES (11) /* nested */")

with psycopg.connect(DSN, autocommit=True) as c:
    c.execute("INSERT INTO t2 VALUES (12) /* autocommit */")
    with c.transaction():
        c.execute("INSERT INTO t2 VALUES (13) /* explicit block */")
```

server log 收到的 statement：

```
BEGIN                                        ← driver 自動補上
INSERT INTO t2 VALUES (10) /* first */
SAVEPOINT "_pg3_1"                           ← 已在 transaction 裡，transaction() 變成 savepoint
INSERT INTO t2 VALUES (11) /* nested */
RELEASE "_pg3_1"
COMMIT                                       ← 離開 with psycopg.connect() 時 commit
INSERT INTO t2 VALUES (12) /* autocommit */  ← 沒有 BEGIN，server 自己 commit
BEGIN                                        ← autocommit 下用 transaction() 明確開 block
INSERT INTO t2 VALUES (13) /* explicit block */
COMMIT
```

可以看出：
1. `autocommit=False` 的「transaction block」，其實是 driver 幫你補了 `BEGIN`。
2. 已經在 transaction 裡時，`conn.transaction()` 不會開新的 transaction，而是建立 **savepoint**。
3. `autocommit=True` 時仍可以用 `conn.transaction()` 明確包出一個 block。

---
## 3. 實測：transaction 狀態與可見性

```python
c = psycopg.connect(DSN)                     # autocommit=False
print(c.autocommit)                          # False
print(c.info.transaction_status.name)        # IDLE
c.execute("INSERT INTO t2 VALUES (1)")
print(c.info.transaction_status.name)        # INTRANS
# 另一條 connection 查 count(*) -> 0（還沒 commit，看不到）
c.rollback()
print(c.info.transaction_status.name)        # IDLE
# 另一條 connection 查 count(*) -> 0（已撤銷）

with psycopg.connect(DSN) as c3:             # 正常離開 with -> COMMIT，然後 close
    c3.execute("INSERT INTO t2 VALUES (3)")
# 另一條 connection 查 count(*) -> 1

with psycopg.connect(DSN, autocommit=True) as c4:
    c4.execute("INSERT INTO t2 VALUES (4)")
    print(c4.info.transaction_status.name)   # IDLE（已經 commit）
```

註解裡的值都是實測輸出。

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> INTRANS: 第一個 statement（driver 自動 BEGIN）
    INTRANS --> IDLE: commit() / rollback()
    INTRANS --> INERROR: statement 出錯
    INERROR --> IDLE: rollback()
```

- 第一個 statement 就會離開 IDLE，連 `SELECT` 也算。
- 出錯後只有 `rollback()` 能回到 IDLE。

> [!warning] `idle in transaction`
> `autocommit=False` 下執行任何 statement（包括 `SELECT`）都會開 transaction。如果之後沒有 commit / rollback，connection 會停在 `idle in transaction`（[01](01-connection-and-session.md) <u>Section 2</u> 的 `ps` 輸出就是這個狀態），持續佔住 transaction 的資源。
> server 端的保險是 `idle_in_transaction_session_timeout`。實測預設值是 `0`，也就是不限時。

<br/>

> **`INERROR` 狀態**：
>
> transaction 中有 statement 出錯後，後續指令都會被拒絕，必須先 rollback。實測：
> ```
> c.execute("SELECT 1/0")  -> DivisionByZero；狀態變成 INERROR
> c.execute("SELECT 1")    -> InFailedSqlTransaction - current transaction is aborted,
>                             commands ignored until end of transaction block
> c.rollback()             -> 狀態回到 IDLE，SELECT 1 正常
> ```

---
## 4. transaction block 與 autocommit 對照

原筆記的比喻：transaction block 像 Word，改完按「儲存」（`COMMIT`）或「放棄」（`ROLLBACK`）；autocommit 像 Google Docs，每個動作即時存檔。

| | transaction block | autocommit |
|---|---|---|
| 何時對別人可見 | `COMMIT` 之後 | 每個 statement 執行完就可見 |
| 能不能撤銷 | `COMMIT` 前可以 `ROLLBACK` | 執行完就無法撤銷 |
| 適合 | 多個寫入必須一起成功（轉帳、下單） | 單一 statement、DDL、必須在 block 外執行的指令 |

---
## 5. `CREATE INDEX CONCURRENTLY` 與 LangGraph `PostgresSaver.setup()`

### 5.1 錯誤重現

```python
with psycopg.connect(DSN) as c:                 # autocommit=False
    c.execute("CREATE INDEX CONCURRENTLY t3_x ON t3 (x)")
# ActiveSqlTransaction - CREATE INDEX CONCURRENTLY cannot run inside a transaction block

with psycopg.connect(DSN, autocommit=True) as c:
    c.execute("CREATE INDEX CONCURRENTLY t3_x ON t3 (x)")
# ok
```

---
### 5.2 為什麼不能在 block 裡

`CONCURRENTLY` 的目的是建 index 時不鎖住整張表的寫入（一般 `CREATE INDEX` 會擋寫入，見 [../02-concurrency/02-row-locking.md](../02-concurrency/02-row-locking.md) <u>Section 3.3</u>；index 本身見 [../03-indexing/01-btree-index.md](../03-indexing/01-btree-index.md)）。依 PostgreSQL 官方文件（`CREATE INDEX` → *Building Indexes Concurrently*），它的流程大致如下：

```mermaid
sequenceDiagram
    participant CIC as CREATE INDEX CONCURRENTLY
    participant DB as 其他進行中的 transaction
    CIC->>CIC: transaction 1：登記 index（標記 invalid）並 commit
    CIC->>DB: 等待所有可能修改這張表的 transaction 結束
    CIC->>CIC: transaction 2：第一次掃描表、建 index
    CIC->>DB: 再次等待
    CIC->>CIC: transaction 3：第二次掃描，補上期間的變更，標記 valid
```

它需要**自己分段 commit** 好幾次：

- 如果外面已經包著你的 transaction block，它就無法中途 commit。
- 推論：它要等待的「進行中 transaction」也會包括你自己那一個（由上圖的兩個等待步驟推得，未實測）。

> 所以 PostgreSQL 直接拒絕執行。

以上流程依官方文件整理，本篇只實測了錯誤訊息，沒有觀察內部的分段。

---
### 5.3 LangGraph 的實際案例

`PostgresSaver.setup()` 會執行 migration。實測 `BasePostgresSaver.MIGRATIONS` 裡有 3 條 `CONCURRENTLY`：

```
CREATE INDEX CONCURRENTLY IF NOT EXISTS checkpoints_thread_id_idx ON checkpoints ...
CREATE INDEX CONCURRENTLY IF NOT EXISTS checkpoint_blobs_thread_id_idx ON checkpoint_blobs ...
CREATE INDEX CONCURRENTLY IF NOT EXISTS checkpoint_writes_thread_id_idx ON checkpoint_writes ...
```

所以傳進去的 connection 或 pool 必須是 autocommit：

```python
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from langgraph.checkpoint.postgres import PostgresSaver

# ❌ kwargs 沒有 autocommit
with ConnectionPool(DSN, max_size=4, kwargs={"row_factory": dict_row}) as pool:
    PostgresSaver(pool).setup()
# ActiveSqlTransaction - CREATE INDEX CONCURRENTLY cannot run inside a transaction block

# ✅ pool 裡每條 connection 都是 autocommit
with ConnectionPool(DSN, max_size=4,
                    kwargs={"autocommit": True, "row_factory": dict_row}) as pool:
    PostgresSaver(pool).setup()
# ok
```

- 單一 connection（`psycopg.connect(..., autocommit=True, row_factory=dict_row)`）實測結果相同。
- `row_factory=dict_row` 是 LangGraph 文件要求的設定。本篇只測了「有 `dict_row`」的情況，沒有測拿掉後的行為。
- 和 SQLAlchemy 共用同一個 database 時的 pool 設定，見 [07-sharing-db-with-langgraph.md](07-sharing-db-with-langgraph.md)。
- LangGraph checkpointer 的用法見 [ai/agent/04-persistence/01-checkpointer-and-thread-id.md](../../../ai/agent/04-persistence/01-checkpointer-and-thread-id.md)。

---
## Self-Test

1. PostgreSQL server 有沒有「autocommit 模式」可以開關？
2. psycopg 預設 `autocommit` 是什麼？第一個 `execute()` 之前 driver 做了什麼？
3. `autocommit=False` 的 connection，在已經執行過 statement 之後再用 `with conn.transaction():`，server 收到的是什麼？
4. `autocommit=False` 下只跑了一個 `SELECT` 就放著不管，會有什麼狀況？
5. 為什麼 `PostgresSaver.setup()` 在預設的 psycopg connection 上會失敗？怎麼修？

<details>
<summary>答案</summary>

1. 沒有。沒有 `BEGIN` 的 statement 本來就是各自獨立 commit。「autocommit」是 driver 層的概念。
2. `False`。driver 會先送出 `BEGIN`，connection 狀態從 `IDLE` 變成 `INTRANS`。
3. `SAVEPOINT "_pg3_1"` … `RELEASE "_pg3_1"`，也就是巢狀的 savepoint，而不是新的 transaction。
4. transaction 沒有結束，connection 停在 `idle in transaction`，持續佔住 transaction 資源。`idle_in_transaction_session_timeout` 預設是 `0`，server 不會幫你斷開。
5. migration 裡有 `CREATE INDEX CONCURRENTLY`，不能在 driver 自動開的 transaction block 裡執行。修法：connection 或 pool 的 `kwargs` 設 `autocommit=True`（加上 `row_factory=dict_row`）。

</details>
