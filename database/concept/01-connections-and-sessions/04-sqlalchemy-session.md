---
title: SQLAlchemy Session
aliases: [ORM session, sessionmaker, Session.begin, get_db, unit of work]
tags: [database, sqlalchemy, orm, session, fastapi]
created: 2026-09-18
related: ["[[Connection and Session]]", "[[Connection Pooling]]", "[[Transactions and Autocommit]]", "[[Request Lifecycle]]"]
---

# SQLAlchemy `Session` ≠ Database Session

> [!summary] TL;DR
> - SQLAlchemy 的 `Session` 是 **ORM 層的 unit of work**：追蹤你 `add()` 的物件，在 flush / commit 時轉成 SQL。它**不是** [database session](01-connection-and-session.md)。
> - `Session()` 建立時**不會**借 connection，第一次執行 SQL 時才向 engine 的 pool 借；`close()` 時歸還。
> - 很多個 `Session` 物件會先後用到**同一個 backend PID**，也就是同一個 database session。
> - ⚠️ `with Session(engine) as s:` 離開時**只 close、不 commit**。要自動 commit，用 `with SessionLocal.begin() as s:`。
> - FastAPI 的 `get_db()` 每個 request 產生一個新的 `Session` 物件，底下的 connection 仍然來自 pool。

> [!info] 查證
> - 查證日期：2026-09-18 ｜ SQLAlchemy 2.0.54、psycopg 3.3.5、PostgreSQL 16.2、Python 3.14.4
> - <u>Section 3</u> ❌ 範例「沒有借 connection」：2026-11-10 補測，SQLAlchemy 2.0.54

---
## 1. 三層物件的關係

```mermaid
graph TD
    E["Engine<br/>create_engine()"] --> P["Pool（QueuePool）"]
    P --> C1["DBAPI connection #1<br/>= backend PID 43472<br/>= database session"]
    P --> C2["DBAPI connection #2"]
    SM["sessionmaker<br/>（Session factory）"] -. bind .-> E
    S1["Session A<br/>（request 1）"] -- "第一次 execute 時借" --> C1
    S2["Session B<br/>（request 2，之後）"] -- "歸還後被重用" --> C1
    SM --> S1
    SM --> S2
```

- 建立 `Session` 時還沒有 connection，第一次 execute 才向 pool 借。
- Session A 歸還後，Session B 可能拿到同一條 connection #1。

| | SQLAlchemy `Session` | database session |
|---|---|---|
| 在哪裡 | Python process 的記憶體 | PostgreSQL backend process |
| 裝什麼 | identity map、待寫入的物件（pending / dirty） | `SET` 設定、temp table、transaction 狀態 |
| 生命週期 | 通常一個 request / 一個工作單位 | 跟 connection 一樣長；有 pool 時可能活幾小時 |
| 數量關係 | 很多個 | 很少個，被 pool 重用 |

實測：連續建立 4 個 `Session`，各自查 `pg_backend_pid()`：

```
pids over 4 Sessions: [43472, 43472, 43472, 43472]
```

4 個 ORM `Session` 都用到同一個 database session。

---
## 2. Lazy checkout：用到才借

```python
s = Session(engine)
engine.pool.checkedout()        # 0：還沒借
s.execute(text("SELECT 1"))
engine.pool.checkedout()        # 1：第一次執行 SQL 時才借
s.close()
engine.pool.checkedout()        # 0：close() 歸還
```

原筆記寫「進入 `with Session(self.engine)` 的瞬間就向 pool 要 connection，並產生新的 SPID」。實測兩點都不對：
- 建立 `Session` 時不借 connection。
- 借到的 connection 是 pool 裡原本就存在的 backend，PID 不變。

---
## 3. Commit 的三種寫法

```python
from sqlalchemy import create_engine, text, Integer, String
from sqlalchemy.orm import Session, sessionmaker, DeclarativeBase, Mapped, mapped_column

engine = create_engine("postgresql+psycopg://postgres@127.0.0.1:54329/postgres")
SessionLocal = sessionmaker(engine)

class Base(DeclarativeBase):
    pass

class Log(Base):
    __tablename__ = "logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    msg: Mapped[str] = mapped_column(String(100))
```

---
### ❌ 以為會自動 commit

```python
with Session(engine) as s:
    s.add(Log(msg="a"))
# 沒有 flush：沒送 SQL，也沒借過 connection
# 離開 with：close() 直接丟掉 pending 物件
# SELECT count(*) FROM logs -> 0
```

實測：把 engine 指向沒有 server 的 port，任何真正的連線都會報錯。

```
s.add() 之後       checkedout: 0
離開 with          沒有報錯，checkedout: 0，物件已不在 Session 裡
改成先 s.flush()   OperationalError（這時才嘗試借 connection）
```

- 寫入消失的原因是 `add()` 只把物件放進 `Session`，SQL 根本沒有送出。
- 如果 block 裡已經 flush 或執行過 SQL，connection 已經借出，`close()` 歸還時才會 `ROLLBACK`（見 [03](03-connection-pooling.md) <u>Section 4</u>）。

---
### ✅ 寫法 1：明確 `commit()`

```python
with Session(engine) as s:
    s.add(Log(msg="b"))
    s.commit()
# count -> 1
```

---
### ✅ 寫法 2：`begin()`，成功就 commit、出錯就 rollback

```python
with SessionLocal.begin() as s:
    s.add(Log(msg="c"))
# count -> 2

try:
    with SessionLocal.begin() as s:
        s.add(Log(msg="d"))
        raise ValueError("boom")
except ValueError:
    pass
# count -> 2（d 被 rollback）
```

---
### ✅ 寫法 3：手動 try / except / finally（原筆記的寫法）

```python
def create_log_entry(message):
    session = SessionLocal()
    try:
        session.add(Log(msg=message))
        session.commit()
    except:
        session.rollback()
        raise
    finally:
        session.close()        # 歸還 connection 給 pool
```

寫法 2 和寫法 3 效果相同，寫法 2 比較短。寫法 3 沒有單獨跑，它就是寫法 2 展開後的樣子。

```mermaid
flowchart LR
    A["with Session(engine)"] --> B{"有呼叫 commit()？"}
    B -- "有" --> C["寫入生效"]
    B -- "沒有" --> D["close() 丟棄未 commit 的變更<br/>寫入消失"]
    E["with SessionLocal.begin()"] --> F{"block 有 exception？"}
    F -- "沒有" --> C
    F -- "有" --> G["ROLLBACK"]
```

- `with Session(engine)` 只保證 close，不會自動 commit；忘了 commit，寫入就消失。
- `SessionLocal.begin()` 在 block 正常結束時自動 commit，有 exception 就 rollback。

---
## 4. FastAPI 的 `get_db()`

```python
SessionLocal = sessionmaker(bind=engine, autoflush=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

用 generator 手動模擬 FastAPI 的呼叫方式，實測：

```
same Session object? False           ← 兩次呼叫各得到一個新的 Session
pid 43661 checkedout 1               ← 執行 SQL 後借出 1 條
  finally: db.close()                ← FastAPI 結束 dependency 時跑到 finally
checkedout after g1 close 0          ← connection 歸還 pool
```

- `get_db()` 本身也**不會 commit**。要寫入，endpoint 裡要自己呼叫 `db.commit()`。
- dependency 的 scope 概念見 [code/python/fastapi/dependency-injection/lifetime-scoped-vs-transient.md](../../../code/python/fastapi/dependency-injection/lifetime-scoped-vs-transient.md)；專案設定見 [code/python/fastapi/database/sqlalchemy-orm-setup.md](../../../code/python/fastapi/database/sqlalchemy-orm-setup.md)。

<br/>

> **`sessionmaker(autocommit=False, ...)` 在 2.0 還能用嗎？**
>
> 原筆記的 `sessionmaker(autocommit=False, autoflush=False, bind=engine)` 是 1.x 時代的寫法。實測 2.0.54：
> - `autocommit=False`：仍然接受，但這就是唯一的行為，寫了等於沒寫。
> - `autocommit=True`：`ArgumentError - autocommit=True is no longer supported`。
>
> `declarative_base()` 在 2.0 仍可從 `sqlalchemy.orm` import（實測可用）。2.0 文件推薦的新寫法是繼承 `DeclarativeBase`（本篇範例用的就是這個）。

---
## 5. 對照：不用 ORM 時（psycopg）

| 動作 | psycopg | SQLAlchemy ORM |
|---|---|---|
| 取得 connection | `psycopg.connect()` 或 `pool.connection()` | `Session` 第一次執行 SQL 時自動借 |
| 開 transaction | driver 自動 `BEGIN`（[02](02-transactions-and-autocommit.md) <u>Section 2</u>） | 同樣由底下的 driver 自動 `BEGIN` |
| 離開 `with` | `with psycopg.connect()`：commit，然後 **close connection** | `with Session()`：**不 commit**，有借 connection 就 rollback 後歸還 |
| 自動 commit 的 block | `with conn.transaction():` | `with SessionLocal.begin():` |

兩者的 `with` 語意相反，這是最容易搞混的地方：psycopg 的 `with connect()` 離開時會 commit，SQLAlchemy 的 `with Session()` 不會。

SQLAlchemy 本身的 setup 筆記見 [code/python/sqlalchemy/setup/setup-and-session.md](../../../code/python/sqlalchemy/setup/setup-and-session.md)。

---
## Self-Test

1. `s = Session(engine)` 執行後，`engine.pool.checkedout()` 是多少？為什麼？
2. `with Session(engine) as s: s.add(obj)`，離開後 `obj` 有寫進 DB 嗎？
3. 想要「成功就 commit、出錯就 rollback」，最短的寫法是什麼？
4. 一個 FastAPI app 處理了 1,000 個 request，產生了幾個 SQLAlchemy `Session`？大概有幾個 database session？
5. `with psycopg.connect()` 和 `with Session(engine)` 離開時，各自做了什麼？

<details>
<summary>答案</summary>

1. `0`。`Session` 是 lazy 的，第一次執行 SQL 才向 pool 借 connection。
2. 沒有。`add()` 之後沒有 flush，所以沒送 SQL，也沒借 connection。離開時 `close()` 直接丟掉 pending 物件，實測 `count` 是 `0`。
3. `with SessionLocal.begin() as s:`。
4. 1,000 個 `Session` 物件（`get_db()` 每次都產生新的）。database session 同時存在最多 5 + 10 = 15 個，常駐的 5 個會被重複使用。overflow 的 10 條用完就關閉，下次尖峰再新建，所以累計建立過的 database session 可以超過 15 個（overflow 關閉的行為依 SQLAlchemy 文件，未實測）。
5. psycopg：沒有 exception 就 commit，然後關閉 connection。SQLAlchemy：不 commit，丟棄未 commit 的變更；有借 connection 的話 rollback 後歸還 pool（不關閉）。

</details>
