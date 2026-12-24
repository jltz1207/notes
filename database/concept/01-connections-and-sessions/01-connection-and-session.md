---
title: Connection and Session
aliases: [database connection, database session, backend process, pg_backend_pid]
tags: [database, postgresql, connection, session]
created: 2026-09-18
related: ["[[Transactions and Autocommit]]", "[[Connection Pooling]]", "[[SQLAlchemy Session]]", "[[MVCC and Snapshots]]", "[[Row Locking]]"]
---

# Connection 與 Session

> [!summary] TL;DR
> - **connection** 是 client 與 database server 之間的一條通道（TCP / Unix socket）。
> - **database session** 是這條 connection 上累積的 state：`SET` 過的設定、temp table、目前的 transaction 狀態等。
> - 在 PostgreSQL，**1 條 connection = 1 個 session = 1 個 backend process**。這是同一件事的三個觀察角度，所以一定是 1:1。
> - session state 只屬於自己那條 connection。A 設 `timezone = 'UTC'` 不影響 B，A 的 temp table B 也看不到。
> - ⚠️ SQLAlchemy 的 `Session` **不是** database session，而是 ORM 層的 unit of work。見 [04-sqlalchemy-session.md](04-sqlalchemy-session.md)。
> - 四者的關係：**pool** 管理多條 **connection**；每條 connection 對應一個 **session**；一個 session 會先後執行很多個 **transaction**，但同一時間最多只有 1 個。見 <u>Section 5</u>。
> - 原筆記的「Process Manager」三點裡，PostgreSQL **沒有 undo log**，row lock 也不是記在 session 的記憶體裡。見 <u>Section 6</u>。

> [!info] 查證
> - 查證日期：2026-09-18 ｜ PostgreSQL 16.2、Python 3.14.4、psycopg 3.3.5（本機 `127.0.0.1`，trust auth，無 SSL）
> - <u>Section 6</u>（2026-11-06 補寫）沒有實測，依 PostgreSQL 16 官方文件整理。

---
## 1. 三個角度看同一件事

```mermaid
graph LR
    subgraph Client["App（Python）"]
        C["psycopg.Connection 物件"]
    end
    subgraph Server["PostgreSQL server"]
        PM["postmaster<br/>（監聽 5432）"]
        B["backend process<br/>PID 43311"]
        S["session state<br/>timezone / search_path<br/>temp tables / 交易狀態"]
        PM -- "fork" --> B
        B --- S
    end
    C == "socket（connection）" ==> B
```

- 一條 connection 對應一個專屬的 backend process，由 postmaster fork 出來。
- Session state 存在 backend 裡，不在 Python 的 `Connection` 物件裡。

| 角度 | 看到的東西 | 怎麼觀察 |
|---|---|---|
| 網路 | 一條 socket（client IP:port ↔ server IP:port） | `pg_stat_activity.client_addr` / `client_port` |
| OS | 一個 postgres backend process | `SELECT pg_backend_pid()`、`ps` |
| 邏輯 | 一份 session state | `SHOW timezone`、`pg_stat_activity.state` |

原筆記說「connection 是水管，session 是水管裡的對話」，比喻本身沒錯。但在 PostgreSQL 裡，兩者的生命週期完全重疊：

- connection 建立時，session 開始。
- connection 關閉時，session 結束。

> 所以不存在「一條 connection 換另一個 session」的情況。

---
## 2. 實測：每條 connection 各自一個 backend、各自一份 state

```python
import psycopg

DSN = "postgresql://postgres@127.0.0.1:54329/postgres"

a = psycopg.connect(DSN, autocommit=True)
b = psycopg.connect(DSN, autocommit=True)

print("a pid:", a.execute("SELECT pg_backend_pid()").fetchone()[0])
print("b pid:", b.execute("SELECT pg_backend_pid()").fetchone()[0])

# session state 各自獨立
a.execute("SET timezone = 'UTC'")
b.execute("SET timezone = 'America/Los_Angeles'")
print("a tz:", a.execute("SHOW timezone").fetchone()[0])
print("b tz:", b.execute("SHOW timezone").fetchone()[0])

# temp table 只存在於建立它的 session
a.execute("CREATE TEMP TABLE scratch (x int)")
try:
    b.execute("SELECT * FROM scratch")
except Exception as e:
    print("b:", type(e).__name__, e)

print("max_connections:", a.execute("SHOW max_connections").fetchone()[0])
```

實測輸出：

```
a pid: 43311
b pid: 43312
a tz: UTC
b tz: America/Los_Angeles
b: UndefinedTable relation "scratch" does not exist
max_connections: 100
```

`max_connections` 預設是 100。每條 connection 都佔一個 process，所以 server 能同時接受的 connection 數量有上限。這是需要 [connection pool](03-connection-pooling.md) 的原因之一。

---
### 用 `ps` 驗證「一條 connection 一個 process」

開 3 條 connection 後查 OS process（postmaster 的 PID 是 `43290`）：

```
    PID    PPID CMD
  43531   43290 postgres: postgres postgres 127.0.0.1(43156) idle in transaction
  43532   43290 postgres: postgres postgres 127.0.0.1(43166) idle in transaction
  43533   43290 postgres: postgres postgres 127.0.0.1(43174) idle in transaction
```

- 3 個 backend 的 `PPID` 都是 postmaster，它們是 postmaster fork 出來的子 process。
- process title 直接顯示 `user database client_ip(port) 狀態`。
- 狀態是 `idle in transaction`，因為這 3 條是 `autocommit=False` 的 connection，執行 `SELECT` 之後 transaction 還沒結束。原因見 [02-transactions-and-autocommit.md](02-transactions-and-autocommit.md)。

---
## 3. 建立一條 connection 時發生什麼（PostgreSQL）

```mermaid
sequenceDiagram
    participant App
    participant PM as postmaster
    participant BE as backend process
    App->>PM: TCP connect（port 5432）
    PM->>BE: fork() 一個新 process
    App->>BE: StartupMessage（user, database）
    BE->>App: 要求認證（依 pg_hba.conf）
    App->>BE: 密碼 / SCRAM
    BE->>App: AuthenticationOk
    BE->>App: ParameterStatus（server_version, TimeZone ...）
    BE->>App: BackendKeyData（PID + cancel key）
    BE->>App: ReadyForQuery
    Note over App,BE: 之後的每個 query 都由這個 backend 處理
```

- 「fork 出子 process」和「PID 固定」已經用上面的 `ps` / `pg_backend_pid()` 實測過。
- message 名稱與順序依 PostgreSQL 官方文件 *Frontend/Backend Protocol → Message Flow*，**本篇沒有抓封包驗證**。
- 建立成本：本機實測平均每次 `psycopg.connect()` + `close()` 約 **3.6 ms**（50 次平均，trust auth、無 SSL）。真實環境要加上網路 RTT、TLS handshake、SCRAM 認證，成本會更高（推論，未實測）。

> [!note] 和原筆記的差異
> 原筆記描述的是 SQL Server 模型：Connection Manager 把 connection 交給 **worker thread**，並產生 **SPID**。PostgreSQL 不是這樣，它是 **process-per-connection**，識別碼就是 backend 的 OS PID。SQL Server 的部分本篇沒有實測。

---
## 4. Session 裡存了哪些 state

| state | 例子 | 生命週期 | 本篇是否實測 |
|---|---|---|---|
| 設定（GUC） | `SET timezone`、`SET search_path` | 到 session 結束（或 `RESET`） | ✅ `timezone` |
| 交易內設定 | `SET LOCAL timezone ...` | 到目前 transaction 結束 | ✅（見 [03](03-connection-pooling.md) <u>Section 4</u>） |
| temp table | `CREATE TEMP TABLE` | 到 session 結束 | ✅ |
| transaction 狀態 | `IDLE` / `INTRANS` / `INERROR` | 到 `COMMIT` / `ROLLBACK` | ✅（見 [02](02-transactions-and-autocommit.md) <u>Section 3</u>） |
| prepared statement、session-level advisory lock | `PREPARE`、`pg_advisory_lock()` | 到 session 結束 | ❌ 依官方文件 |

幾個相關的 server 預設值（實測 `SHOW`）：

- `default_transaction_isolation` = `read committed`：這個 level 下 snapshot 怎麼運作，見 [../02-concurrency/01-mvcc-and-snapshots.md](../02-concurrency/01-mvcc-and-snapshots.md) <u>Section 2.2</u>
- `work_mem` = `4MB`：每個 sort / hash 操作可用的記憶體上限，是 per-operation 而不是 per-session
- `timezone` = `Asia/Hong_Kong`：`initdb` 時取自系統時區，所以每台機器不一定一樣

> [!warning] session state 會跟著 connection 走
> connection 被 pool 重用時，上一個使用者 `SET` 並 commit 過的設定**還在**。實測與解法見 [03-connection-pooling.md](03-connection-pooling.md) <u>Section 4</u>。

---
## 5. Connection、Session、Transaction、Connection Pool 的關係

### 5.1 結構：誰包含誰

```mermaid
graph LR
    subgraph App["App process"]
        RA["Request A"]
        RB["Request B"]
        subgraph Pool["connection pool（每個 process 一個）"]
            C1["connection #1"]
            C2["connection #2"]
        end
    end
    subgraph PG["PostgreSQL server"]
        subgraph BE1["backend process PID 43359"]
            S1["session<br/>timezone / temp table ..."]
            T1["transaction<br/>BEGIN … COMMIT<br/>（同一時間最多 1 個）"]
            Q1["statements<br/>INSERT / UPDATE / SELECT"]
            S1 --> T1 --> Q1
        end
        subgraph BE2["backend process PID 43360"]
            S2["session"]
            T2["transaction"]
            S2 --> T2
        end
    end
    RA -- "借出" --> C1
    RB -- "借出" --> C2
    C1 == "1 : 1" ==> S1
    C2 == "1 : 1" ==> S2
```

- Request 是「借」connection，不是擁有；connection 屬於 pool。
- Connection 和 session 是 1 : 1，而 transaction 一次最多 1 個。

| 關係 | 數量 | 依據 |
|---|---|---|
| pool → connection | 1 : N（`min_size` ~ `max_size`） | [03](03-connection-pooling.md) <u>Section 3</u>：`min_size=2` 的 pool 開了 2 個 backend |
| connection ↔ session ↔ backend process | 1 : 1 : 1 | 本篇 <u>Section 2</u> 的 `pg_backend_pid()` 與 `ps` |
| session → transaction | 1 : 多個（依序執行，同一時間最多 1 個） | [02](02-transactions-and-autocommit.md) <u>Section 2</u>：transaction 中再呼叫 `conn.transaction()`，只會變成 `SAVEPOINT`，不會開第二個 transaction |
| transaction → statement | 1 : 多個 | [02](02-transactions-and-autocommit.md) <u>Section 1</u> |
| request → connection | 借用期間 1 : 1，歸還後給別的 request 使用 | [03](03-connection-pooling.md)、[05](05-request-lifecycle.md) |

---
### 5.2 時間：connection 和 session 長壽，transaction 短命

```mermaid
graph LR
    subgraph Life["connection #1 = session（PID 43682）：從 pool 建立到 pool 關閉都存在"]
        direction LR
        X1["Request 1 借出<br/>BEGIN … COMMIT"] --> I1["歸還 pool<br/>（idle）"]
        I1 --> X2["Request 2 借出<br/>BEGIN … ROLLBACK"] --> I2["歸還 pool<br/>（idle）"]
        I2 --> X3["……"]
    end
```

- 這張圖對應 [05](05-request-lifecycle.md) 的實測：兩個下單 request 先後由同一個 PID `43682` 處理，一個 `COMMIT`、一個 `ROLLBACK`。
- 每個 request 只擁有一段 transaction 和一段借用期。connection 和 session 從頭到尾都是同一個。
- SQLAlchemy 的 `Session` 物件在這之上多加一層，生命週期跟 request 差不多。見 [04](04-sqlalchemy-session.md)。

---
## 6. 原筆記的 Isolation Rule 與 Process Manager

以下由原本的 `architecture/database-fundamentals.md` 併入，**沒有實測**，依 PostgreSQL 16 官方文件與本篇的實測推導。

---
### 6.1 為什麼每條 connection 都要有自己的 session

原筆記：「database creates a new session for every connection to ensure concurrency」。這和 <u>Section 2</u> 的實測一致：每條 connection 各自一個 backend、各自一份 state。

原筆記給的兩個理由，對應到 PostgreSQL 的機制：

- **Privacy**：A 寫到一半的 10 頁報告，B 不能進來刪掉第 5 頁。
    - 對應：A 還沒 commit 的變更，B 在任何 isolation level 都看不到。見 [../02-concurrency/01-mvcc-and-snapshots.md](../02-concurrency/01-mvcc-and-snapshots.md) <u>Section 2.4</u>。
    - B 想改 A 正在改的同一個 row，要等 A 結束。見 [../02-concurrency/02-row-locking.md](../02-concurrency/02-row-locking.md) <u>Section 1.3</u>。
- **Safety**：rollback 只撤銷一個人的工作，不會撤銷整台 server 上所有人的工作。
    - 對應：transaction 屬於 session，`ROLLBACK` 只影響自己那條 connection 上的 transaction。見 [02-transactions-and-autocommit.md](02-transactions-and-autocommit.md) <u>Section 3</u>。
    - 反例：兩個 request 共用一條 connection，B 的 rollback 就會吃掉 A 的寫入。見 [03-connection-pooling.md](03-connection-pooling.md) <u>Section 2.2</u>（實測）。

> session 隔離的是 **state 與 transaction**；資料本身的可見性和寫入衝突，由 MVCC 和 row lock 處理。

---
### 6.2 Process Manager 的三點，哪些在 PostgreSQL 成立

原筆記描述 app 連上 database 時，「Process Manager」做的三件事：

| 原筆記 | PostgreSQL 的實際情況 | 見 |
|---|---|---|
| ① 分配一個唯一的 Process ID（PID），這就是你的 session | ✅ 成立。postmaster fork 一個 backend process，`pg_backend_pid()` 就是它的 OS PID（實測） | <u>Section 2</u>、<u>Section 3</u> |
| ② 配置一小塊 RAM，放 session 的變數與「Undo logs」 | ⚠️ 一半成立。每個 backend 有自己的記憶體放 session state；但 PostgreSQL **沒有 undo log**，舊版本 row 留在 table 裡 | <u>Section 4</u>、[../02-concurrency/01-mvcc-and-snapshots.md](../02-concurrency/01-mvcc-and-snapshots.md) <u>Section 1.2</u> |
| ③ session 開始改一個 row 時，在 row 上貼便利貼：「Session #123 正在改，其他人請等」 | ⚠️ 行為成立，位置不對。row lock 記在 **row 本身的 header**，不是 session 的記憶體；而且只擋其他寫入，不擋一般 `SELECT` | [../02-concurrency/02-row-locking.md](../02-concurrency/02-row-locking.md) <u>Section 1.3</u> |

- 「Process Manager」不是 PostgreSQL 的元件名稱。對應的是 **postmaster**（<u>Section 3</u>）。
- 推論：原筆記 ② 的 undo log 描述比較接近 Oracle / MySQL InnoDB 的設計，和 <u>Section 3</u> 的 SQL Server 描述一樣，是把別的 database 的模型套到 PostgreSQL 上。

---
## Self-Test

1. 在 PostgreSQL，一條 connection 可以同時承載兩個 session 嗎？為什麼？
2. 怎麼確認兩個 Python connection 物件連到的是不是同一個 backend？
3. A connection 建立了 temp table `scratch`，B connection 查詢它會怎樣？
4. `max_connections = 100` 跟 connection pool 有什麼關係？
5. 原筆記的 SPID / worker thread 描述，放在 PostgreSQL 上哪裡不對？
6. 一個 session 可以同時有兩個進行中的 transaction 嗎？pool 裡的一條 connection 一生會經歷幾個 transaction？
7. 原筆記說 database 為每個 session 配置記憶體放「Undo logs」，在 PostgreSQL 哪裡不對？

<details>
<summary>答案</summary>

1. 不行。session 就是這條 connection 上的 state，由唯一一個 backend process 持有，兩者生命週期重疊。要第二個 session 就要開第二條 connection。
2. 各自執行 `SELECT pg_backend_pid()`，PID 相同就是同一個 backend。
3. `UndefinedTable: relation "scratch" does not exist`。temp table 屬於 session。
4. 每條 connection 佔一個 backend process，server 同時能接受的數量有上限。pool 用少量長壽的 connection 服務大量 request，避免撞到上限，也省下每次建立 connection 的成本。
5. PostgreSQL 是 process-per-connection：postmaster 為每條 connection fork 一個 backend process，識別碼是 OS PID，而不是從 thread pool 分配 worker thread 再產生 SPID。
6. 不行，同一時間最多 1 個；在 transaction 中再開只會變成 savepoint。pool 裡的 connection 很長壽，會依序服務很多個 request，所以會經歷很多個 transaction。
7. PostgreSQL 沒有 undo log。`UPDATE` 會寫一個新版本，舊版本留在 table（heap）裡供其他 snapshot 讀取，之後由 `VACUUM` 回收。

</details>
