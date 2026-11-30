---
title: Request Lifecycle
aliases: [request flow, place order flow, connection lifecycle, session lifecycle]
tags: [database, postgresql, sqlalchemy, fastapi, connection-pool, transaction]
created: 2026-09-18
related: ["[[Connection and Session]]", "[[Transactions and Autocommit]]", "[[Connection Pooling]]", "[[SQLAlchemy Session]]"]
---

# 一個 Request 的完整生命週期

> [!summary] TL;DR
> - **database session 比 request 活得久**：它在 pool 建立 connection 時誕生，在 pool 關閉或汰換 connection 時結束，中間服務很多個 request。
> - 一個 request 裡真正「開始 → 結束」的是：**SQLAlchemy `Session` 物件**、**connection 的借出 → 歸還**、**transaction 的 `BEGIN` → `COMMIT` / `ROLLBACK`**。
> - 實測兩個連續的下單 request 都由同一個 backend（PID `43682`）處理：第一個 `COMMIT`，第二個因為庫存不足 `ROLLBACK`。

> [!info] 查證
> - 查證日期：2026-09-18 ｜ PostgreSQL 16.2、Python 3.14.4、SQLAlchemy 2.0.54、psycopg 3.3.5
> - <u>Section 3</u> 的 `DEALLOCATE ALL`：2026-11-10 查 psycopg 3.3.5 原始碼

把前 4 篇串起來：線上書店「下單」request 從進來到回應，connection、database session、transaction、SQLAlchemy `Session` 各自在什麼時候出現、什麼時候結束。

---
## 1. 兩條時間軸：app 的一生 vs 一個 request

```mermaid
sequenceDiagram
    participant App as App process
    participant Pool
    participant BE as backend PID 43682<br/>（database session）
    Note over App: App 啟動
    App->>Pool: create_engine()（lazy，還沒有 connection）
    Pool->>BE: 第一次需要時建立 connection
    Note over BE: database session 誕生
    rect rgba(120,160,255,0.15)
    Note over App,BE: Request 1：借出 → BEGIN … COMMIT → 歸還
    end
    rect rgba(255,140,140,0.15)
    Note over App,BE: Request 2：借出 → BEGIN … ROLLBACK → 歸還
    end
    Note over App,BE: … 更多 request 重用同一條 …
    App->>Pool: engine.dispose() / pool.close()
    Pool->>BE: 關閉 connection
    Note over BE: database session 結束
```

原筆記的流程圖把 `START OF DATABASE SESSION` 畫在「從 pool 拿到 connection 之後」，`END OF DATABASE SESSION` 畫在 commit 之後。在有 pool 的架構下，這兩個時間點其實是**借出**與**歸還**，database session 本身沒有開始或結束（見 [03](03-connection-pooling.md) <u>Section 3</u> 的 PID 實測）。

---
## 2. 下單 request 的流程

```mermaid
sequenceDiagram
    participant B as Browser
    participant API as FastAPI endpoint
    participant S as SQLAlchemy Session
    participant P as Pool
    participant DB as backend PID 43682
    B->>API: 1. POST /orders（user_id, item_id）
    API->>S: 2. get_db() → SessionLocal()（尚未借 connection）
    API->>S: 3. with db.begin():
    S->>P: 4. 第一次執行 SQL → 借出 connection
    S->>DB: BEGIN（driver 自動送出）
    S->>DB: INSERT INTO orders2 …
    S->>DB: UPDATE inventory SET stock = stock - 1 …
    S->>DB: INSERT INTO payment_log …
    alt 全部成功
        S->>DB: 5a. COMMIT
    else 任何一步出錯
        S->>DB: 5b. ROLLBACK
    end
    API->>S: 6. get_db() 的 finally → db.close()
    S->>P: 歸還 connection（backend 繼續活著）
    API-->>B: 7. 200 {"status": "Order Placed!"} 或錯誤
```

對應各篇：
- 步驟 2、4、6 的 lazy 借出與歸還 → [04-sqlalchemy-session.md](04-sqlalchemy-session.md)
- 步驟 4 的自動 `BEGIN`、5a / 5b → [02-transactions-and-autocommit.md](02-transactions-and-autocommit.md)
- 借出與歸還 → [03-connection-pooling.md](03-connection-pooling.md)

---
## 3. 實測：server 實際收到的 SQL

```python
from sqlalchemy import update
from sqlalchemy.orm import sessionmaker

engine = create_engine(SA_URL, pool_size=2)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
# Inventory 有 CHECK (stock >= 0)，初始 stock = 1

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def place_order(user_id, item_id, db):
    with db.begin():                                 # 成功 commit、出錯 rollback
        order = Order(user_id=user_id, item_id=item_id)
        db.add(order)
        db.flush()                                   # 先 INSERT，拿到 order.id
        db.execute(update(Inventory)
                   .where(Inventory.item_id == item_id)
                   .values(stock=Inventory.stock - 1))
        db.add(PaymentLog(order_id=order.id))
    return {"status": "Order Placed!"}

# 用 generator 模擬 FastAPI 的 Depends(get_db)，連續下兩張單
for n in (1, 2):
    gen = get_db(); db = next(gen)
    try:
        print(f"request {n}:", place_order(user_id=7, item_id=1, db=db))
    except Exception as e:
        print(f"request {n}:", type(e).__name__)
    finally:
        gen.close()
```

輸出：

```
request 1: {'status': 'Order Placed!'}
request 2: IntegrityError - (psycopg.errors.CheckViolation) new row for relation "inventory"
           violates check constraint "inventory_stock_check"
orders: 1 stock: 0 payments: 1
```

server log（`log_statement = 'all'`，方括號是 backend PID）：

```
[43682] statement: BEGIN
[43682] execute <unnamed>: INSERT INTO orders2 (user_id, item_id) VALUES ($1::INTEGER, $2::INTEGER) RETURNING orders2.id
[43682] execute <unnamed>: UPDATE inventory SET stock=(inventory.stock - $1::INTEGER) WHERE inventory.item_id = $2::INTEGER
[43682] execute <unnamed>: INSERT INTO payment_log (order_id) VALUES ($1::INTEGER) RETURNING payment_log.id
[43682] statement: COMMIT
[43682] statement: BEGIN                                  ← request 2，同一個 backend
[43682] execute <unnamed>: INSERT INTO orders2 ...
[43682] execute <unnamed>: UPDATE inventory ...
[43682] ERROR:  new row for relation "inventory" violates check constraint "inventory_stock_check"
[43682] statement: ROLLBACK                               ← 連同已 INSERT 的 order 一起撤銷
[43682] statement: DEALLOCATE ALL
```

觀察：
1. 兩個 request 的 PID 都是 `43682`：同一個 database session 服務了兩個 request。
2. request 2 的 `INSERT INTO orders2` 已經執行，但因為 `UPDATE` 失敗而整個 rollback。最後 `orders` 只有 1 筆，沒有「有訂單、沒扣庫存」的半套資料。
    - 這裡兩個 request 是**先後**執行。兩個 request **同時**扣同一本書的庫存時會怎樣，見 [../02-concurrency/02-row-locking.md](../02-concurrency/02-row-locking.md) <u>Section 2</u>（未實測）。
3. `execute <unnamed>` 表示 psycopg 用 extended query protocol 送出帶參數的 statement，參數不會直接拼進 SQL 字串。
4. 最後的 `DEALLOCATE ALL` 只出現在失敗的 request 之後，因為 `COMMIT` 不會觸發它。
    - 依 psycopg 3.3.5 原始碼，`rollback()` 送出 `ROLLBACK` 後會清空 prepared statement 快取。
    - 只有快取不是空的才會送 `DEALLOCATE ALL`。這個例子的快取裡有哪些 statement，沒有追查。

---
## 4. 原流程圖的修正清單

| 原筆記的說法 | 實測 / 修正 | 見 |
|---|---|---|
| 從 pool 拿到 connection 時 database session 開始 | session 在 pool 建立 connection 時就存在；拿到的是舊的 | [03](03-connection-pooling.md) <u>Section 3</u> |
| `with Session(engine)` 一進入就借 connection | 第一次執行 SQL 才借 | [04](04-sqlalchemy-session.md) <u>Section 2</u> |
| 借出時產生新的 SPID | PID 不變；PostgreSQL 也不叫 SPID | [01](01-connection-and-session.md) <u>Section 3</u> |
| 借出時送「Cleaning Handshake」清掉 temp table | SQLAlchemy 在**歸還**時 rollback；commit 過的 `SET` 與 temp table **不會**被清掉（實測下一個借用者仍看得到） | [03](03-connection-pooling.md) <u>Section 4</u> |
| 離開 `with Session(...)` 成功就 COMMIT | 只 close，不 commit（有借 connection 才 rollback）；要用 `begin()` 或明確 `commit()` | [04](04-sqlalchemy-session.md) <u>Section 3</u> |
| Connection Manager 把 connection 分給 worker thread | PostgreSQL 為每條 connection fork 一個 backend process | [01](01-connection-and-session.md) <u>Section 3</u> |

---
## Self-Test

1. 在有 pool 的 FastAPI app 裡，database session 什麼時候誕生、什麼時候結束？
2. 一個 request 裡，哪三樣東西會「開始 → 結束」？
3. request 2 的 `INSERT INTO orders2` 已經執行成功，為什麼最後 `orders` 只有 1 筆？
4. 為什麼 request 1 和 request 2 的 log 都是 `[43682]`？

<details>
<summary>答案</summary>

1. pool 建立 connection 時誕生（SQLAlchemy 是 lazy 的，第一次需要時才建立），pool 關閉（`dispose()`）、汰換或 connection 斷線時結束。它會跨越很多個 request。
2. SQLAlchemy `Session` 物件（`get_db()` 建立 → `close()`）、connection 的借出 → 歸還、transaction 的 `BEGIN` → `COMMIT` / `ROLLBACK`。
3. 同一個 transaction 裡的 `UPDATE` 違反 `CHECK (stock >= 0)`，`db.begin()` 的 block 收到 exception 就 `ROLLBACK`，連已執行的 `INSERT` 一起撤銷。
4. 兩個 request 先後從 pool 借到同一條 connection，也就是同一個 backend process。

</details>
