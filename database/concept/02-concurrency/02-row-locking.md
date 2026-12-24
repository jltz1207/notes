---
title: Row Locking
aliases: [row-level lock, SELECT FOR UPDATE, lost update, lock wait, lock_timeout]
tags: [database, postgresql, concurrency, locking, transaction]
created: 2026-11-06
related: ["[[MVCC and Snapshots]]", "[[Transactions and Autocommit]]", "[[Request Lifecycle]]"]
---

# Row Lock 與 `SELECT ... FOR UPDATE`

> [!summary] TL;DR
> - 一般的 `SELECT` **不拿 row lock**，也不會被 row lock 擋住。它讀 MVCC 的舊版本（[01-mvcc-and-snapshots.md](01-mvcc-and-snapshots.md)）。
> - `UPDATE`、`DELETE`、`SELECT ... FOR UPDATE` 會鎖住**碰到的那幾個 row**。另一個 transaction 要改**同一個 row** 才需要等；改別的 row 不用等。
> - row lock 一直持有到 transaction **`COMMIT` / `ROLLBACK`**，不是 statement 結束就放。`lock_timeout` 預設 `0`，等待沒有上限。
> - `read committed` 下，等到鎖的 `UPDATE` 會**用最新版本重新算一次**。`stock = stock - 1` 在 `stock = 0` 上會變成 `-1`，被 `CHECK (stock >= 0)` 擋下。
> - 「先 `SELECT` 讀值、在 app 裡判斷、再 `UPDATE` 寫回」會造成 **lost update**（同一本書賣兩次）。修法：`SELECT ... FOR UPDATE`，或把判斷寫進 `UPDATE` 本身。
> - ⚠️ 原筆記的「讀不會被鎖」只對 row lock 成立。`ALTER TABLE`、`DROP TABLE`、`TRUNCATE` 拿的 table lock 連 `SELECT` 都會擋。

> [!info] 查證
> - 查證日期：2026-11-06。
> - **本篇沒有實測**：等待、錯誤訊息與結果都依 PostgreSQL 16 官方文件推導，標「未實測」：*13.2.1 Read Committed Isolation Level*、*13.3 Explicit Locking*（13.3.1 Table-Level Locks、13.3.2 Row-Level Locks）、*20.11 Client Connection Defaults*（`lock_timeout`）。
> - 範例沿用 [01-mvcc-and-snapshots.md](01-mvcc-and-snapshots.md) 與 [../01-connections-and-sessions/05-request-lifecycle.md](../01-connections-and-sessions/05-request-lifecycle.md) 的 `inventory`：`item_id = 1` 只剩 `stock = 1`，另有 `item_id = 2`、`item_id = 3`，table 有 `CHECK (stock >= 0)`。

---
## 1. 誰會擋住誰？

### 1.1 為什麼要注意

[01-mvcc-and-snapshots.md](01-mvcc-and-snapshots.md) <u>Section 3</u> 留下的問題：A 和 B 都看到 `stock = 1`，都想賣出。

- MVCC 讓「讀」和「寫」互不等待，但**兩個寫入**不能同時改同一個 row 的最新版本。
- PostgreSQL 用 **row lock** 讓後到的寫入排隊。
- 搞錯「誰會擋誰」的後果有兩種：
    - 以為會擋、其實沒擋 → 超賣。
    - 以為不會擋、其實擋了 → request 卡住不動。

---
### 1.2 對照表：User 1 做了什麼、User 2 要不要等

原筆記的表格，補上「同一個 row」的條件與一列 `UPDATE` vs `FOR UPDATE`（依官方文件 *13.3.2 Row-Level Locks* 的衝突表，未實測）：

| User 1 正在（還沒 commit） | User 2 想要（**同一個 row**） | User 2 要等嗎？ |
|---|---|---|
| `SELECT` | `SELECT` | 不用。讀不拿 row lock |
| `SELECT` | `UPDATE` | 不用。寫的人不管有沒有人在讀 |
| `UPDATE` | `SELECT` | 不用。User 2 讀舊版本（MVCC） |
| `UPDATE` | `UPDATE` / `DELETE` | **要**，等 User 1 commit / rollback |
| `UPDATE` | `SELECT ... FOR UPDATE` | **要** |
| `SELECT ... FOR UPDATE` | `SELECT ... FOR UPDATE` | **要**。兩邊都要拿同一把鎖 |
| `SELECT ... FOR UPDATE` | `SELECT` | 不用。一般讀不受影響 |

- 表格裡每一個「要」都只在**同一個 row** 時成立。User 2 改的是別的 row，一律不用等（<u>Section 1.3</u>）。
- 原筆記寫「Delete and update will lock」，正確；但它們鎖的是 row，不是 table。

<br/>

> **`FOR UPDATE` 是什麼**：
>
> `SELECT ... FOR UPDATE` 讀出 row 的同時，拿下和 `UPDATE` 一樣強的 row lock。
> - 用途：「先讀、在 app 裡判斷、再寫」的時候，讓別人在你寫完之前不能改這個 row。
> - 比它弱的還有 `FOR NO KEY UPDATE`、`FOR SHARE`、`FOR KEY SHARE`。本篇只用 `FOR UPDATE`，其他三種見官方文件 *13.3.2*，未實測。

---
### 1.3 鎖的是 row，不是 table

原筆記的例子是 `SELECT * FROM users WHERE id = 5 FOR UPDATE`：只有 row #5 被鎖，User B 改 row #6、User C 改 row #7 都不用等。

換成本篇的 `inventory`（未實測）：

```mermaid
sequenceDiagram
    participant A as Session A
    participant DB as inventory
    participant B as Session B
    participant C as Session C
    A->>DB: BEGIN
    A->>DB: ① SELECT ... WHERE item_id = 1 FOR UPDATE
    Note over DB: item_id=1 被 A 鎖住
    B->>DB: ② UPDATE ... WHERE item_id = 2
    DB-->>B: 立刻完成（不同 row）
    C->>DB: ③ UPDATE ... WHERE item_id = 1
    Note over C: 等待 A
    A->>DB: ④ COMMIT（放掉 item_id=1 的鎖）
    DB-->>C: ③ 這時才完成
```

- ② 不用等：B 碰的是 `item_id = 2`。
- ③ 從 ① 之後一直等到 ④。鎖在 **commit 時**才放，不是 ① 的 statement 結束就放。
- 好處（原筆記）：同一張 table 可以有幾千個人同時寫，只要大家碰的是不同的 row。

<br/>

> **原筆記的「便利貼」存在哪裡**：
>
> 原筆記說 database 會在 row 上貼一張便利貼：「Session #123 正在改，其他人請等」。在 PostgreSQL，這張便利貼寫在 **row 本身的 header 裡**（`xmax` 等欄位，見 [01-mvcc-and-snapshots.md](01-mvcc-and-snapshots.md) <u>Section 1.2</u>），不是放在記憶體的 lock 表。
> - 官方文件 *13.3.2*：PostgreSQL 不在記憶體裡記住被修改的 row，所以同時鎖住的 row 數量**沒有上限**（引自官方文件，未實測）。
> - 推論：因為這樣，`pg_locks` 不會逐一列出每個被鎖的 row；等待中的 session 在 `pg_locks` 裡看到的是「等某個 transaction ID 結束」。未實測。

---
## 2. 等到鎖之後發生什麼？

### 2.1 問題：兩個人同時買最後一本

兩個下單 request 同時跑 [../01-connections-and-sessions/05-request-lifecycle.md](../01-connections-and-sessions/05-request-lifecycle.md) 的扣庫存：

```sql
UPDATE inventory SET stock = stock - 1 WHERE item_id = 1;
```

B 的 `UPDATE` 要等 A commit。A commit 後 `stock` 已經是 `0`，B 會用哪個值算？

---
### 2.2 `read committed`：用最新版本重新算

依官方文件 *13.2.1*：等待中的 `UPDATE` 拿到鎖後，會**用剛 commit 的最新版本**重新檢查 `WHERE`、重新計算 `SET`（未實測）：

```mermaid
sequenceDiagram
    participant A as Request A
    participant DB as inventory item_id=1
    participant B as Request B
    A->>DB: BEGIN，UPDATE stock = stock - 1
    Note over DB: stock 1 → 0（A 未 commit），鎖住
    B->>DB: BEGIN，UPDATE stock = stock - 1
    Note over B: 等待 A
    A->>DB: COMMIT
    DB-->>B: 拿到鎖，用最新版本 stock=0 重算
    Note over DB: 0 - 1 = -1
    DB-->>B: ERROR：違反 inventory_stock_check（stock 不可小於 0）
    B->>DB: ROLLBACK
```

- B 沒有用「自己開始時看到的 `1`」，而是用 A commit 後的 `0`。所以**不會超賣**。
- 擋下 B 的是 `CHECK (stock >= 0)`。05 實測的 `inventory_stock_check` 錯誤就是這個 constraint，只是 05 的兩個 request 是先後跑、沒有互相等待。
- 推論：如果沒有這個 `CHECK`，B 會把 `stock` 改成 `-1` 並成功 commit。

<br/>

> **`repeatable read` 下不會重算**：
>
> 同樣的情況，B 拿到鎖後直接失敗（引自官方文件 *13.2.2*，未實測）：
> ```
> ERROR:  could not serialize access due to concurrent update
> ```
> app 要 rollback，再從頭重試整個 transaction。見 [01-mvcc-and-snapshots.md](01-mvcc-and-snapshots.md) <u>Section 2.3</u>。

---
### 2.3 lost update：先讀、判斷、再寫

如果扣庫存的邏輯寫在 app 裡，問題就出現了（未實測，依 <u>Section 1.2</u> 的對照表推導）：

```python
# ❌ 讀值 -> app 判斷 -> 寫回「算好的值」
stock = db.execute(text("SELECT stock FROM inventory WHERE item_id = 1")).scalar()
if stock > 0:
    db.execute(text("UPDATE inventory SET stock = :s WHERE item_id = 1"), {"s": stock - 1})
    db.add(Order(user_id=user_id, item_id=1))
```

```mermaid
sequenceDiagram
    participant A as Request A
    participant DB as inventory item_id=1
    participant B as Request B
    A->>DB: SELECT stock
    DB-->>A: 1
    B->>DB: SELECT stock
    DB-->>B: 1（SELECT 不拿鎖）
    A->>DB: UPDATE SET stock = 0
    B->>DB: UPDATE SET stock = 0
    Note over B: 等待 A
    A->>DB: COMMIT（訂單 1）
    DB-->>B: 重算：SET stock = 0 是常數，結果還是 0
    B->>DB: COMMIT（訂單 2）
    Note over DB: 2 張訂單，stock = 0：超賣 1 本
```

- B 等了鎖，也重算了，但 `SET stock = 0` 是 app 算好的常數，重算結果一樣。
- `CHECK (stock >= 0)` 擋不住：`0` 符合條件。
- 這叫 **lost update**：A 的「減 1」被 B 用舊值算出的結果蓋掉。

---
### 2.4 該怎麼寫

```mermaid
flowchart TD
    Q{"判斷能寫進一條 UPDATE 嗎？"}
    Q -->|"能：stock 大於 0 才減 1"| U["UPDATE ... SET stock = stock - 1<br/>WHERE item_id = 1 AND stock 大於 0<br/>檢查 rowcount 是否為 1"]
    Q -->|"不能：要先查會員等級、算折扣"| L["SELECT ... FOR UPDATE<br/>判斷完再 UPDATE"]
    Q -->|"⚠️ 先 SELECT 再 UPDATE 常數"| X["lost update：超賣"]
```

- 寫法 1（優先）：讓 database 自己算。`rowcount = 0` 代表賣完了。
- 寫法 2：判斷太複雜、只能在 app 裡做時，第一個 `SELECT` 就加 `FOR UPDATE`。B 會在 `SELECT` 就開始等，等到時讀到的是 `0`。
- 兩種寫法都加上 `CHECK (stock >= 0)` 當最後防線。

```python
# ✅ 寫法 1：判斷寫進 UPDATE
result = db.execute(text(
    "UPDATE inventory SET stock = stock - 1 WHERE item_id = 1 AND stock > 0"
))
if result.rowcount == 0:
    raise OutOfStock()

# ✅ 寫法 2：FOR UPDATE 先鎖住
stock = db.execute(text(
    "SELECT stock FROM inventory WHERE item_id = 1 FOR UPDATE"
)).scalar()
if stock > 0:
    db.execute(text("UPDATE inventory SET stock = stock - 1 WHERE item_id = 1"))
```

以上 code 未實測。

---
## 3. 限制與細節

### 3.1 鎖持有到 transaction 結束

- row lock 在 `COMMIT` / `ROLLBACK` 才放掉。
- 推論：transaction 拖得越久，別人等得越久。不要在 `FOR UPDATE` 之後呼叫外部 API、等使用者輸入。
- [../01-connections-and-sessions/02-transactions-and-autocommit.md](../01-connections-and-sessions/02-transactions-and-autocommit.md) <u>Section 3</u> 的 `idle in transaction` 如果持有 row lock，其他 request 會一直等下去。

---
### 3.2 等待沒有上限

依官方文件 *20.11*，`lock_timeout` 預設 `0`，代表不限時（未實測）。

- 單一 transaction 設上限：`SET LOCAL lock_timeout = '2s';`
- 超過時間會報錯，transaction 進入 `INERROR`，要 rollback（見 [../01-connections-and-sessions/02-transactions-and-autocommit.md](../01-connections-and-sessions/02-transactions-and-autocommit.md) <u>Section 3</u>）。
- 不想等、拿不到就跳過：`FOR UPDATE NOWAIT`（直接報錯）、`FOR UPDATE SKIP LOCKED`（略過被鎖的 row）。本篇未展開，未實測。

---
### 3.3 table lock 連 `SELECT` 都擋

> [!warning] 「讀不會被鎖」只對 row lock 成立
> 依官方文件 *13.3.1 Table-Level Locks*（未實測）：
> - `ALTER TABLE`（大部分形式）、`DROP TABLE`、`TRUNCATE` 拿 `ACCESS EXCLUSIVE` lock，**連一般的 `SELECT` 都會被擋**。
> - 一般的 `CREATE INDEX`（不加 `CONCURRENTLY`）拿 `SHARE` lock：`SELECT` 可以跑，`INSERT` / `UPDATE` / `DELETE` 要等。這就是 `CREATE INDEX CONCURRENTLY` 存在的原因，見 [../01-connections-and-sessions/02-transactions-and-autocommit.md](../01-connections-and-sessions/02-transactions-and-autocommit.md) <u>Section 5.2</u>。
>
> 推論：上線中的 table 做 migration，可能讓所有讀取 request 一起卡住。

---
## Self-Test

1. A 執行 `UPDATE inventory ... WHERE item_id = 1` 還沒 commit。B 執行 `SELECT stock FROM inventory WHERE item_id = 1`，要等嗎？B 看到什麼？
2. 同一個情況，C 執行 `UPDATE inventory ... WHERE item_id = 2`，要等嗎？
3. row lock 什麼時候放掉？
4. `read committed` 下，兩個 request 同時執行 `UPDATE inventory SET stock = stock - 1 WHERE item_id = 1`（`stock = 1`，有 `CHECK (stock >= 0)`），結果如何？
5. 為什麼「先 `SELECT stock`、app 判斷、再 `UPDATE SET stock = 0`」會超賣？`CHECK` 為什麼擋不住？
6. 「讀不會被鎖」在什麼情況下不成立？

<details>
<summary>答案</summary>

1. 不用等。一般 `SELECT` 不拿 row lock，B 讀 MVCC 的舊版本，看到 `1`。
2. 不用。row lock 只鎖 `item_id = 1`。
3. transaction `COMMIT` 或 `ROLLBACK` 時，不是 statement 結束時。
4. 後到的那個等先到的 commit，拿到鎖後用最新的 `stock = 0` 重算，得到 `-1`，違反 `CHECK` 而失敗，要 rollback。只賣出 1 本。
5. 兩邊的 `SELECT` 都不拿鎖，都讀到 `1`。後到的 `UPDATE` 雖然會等、也會重算，但 `SET stock = 0` 是常數，結果還是 `0`，所以 `CHECK (stock >= 0)` 成立。最後 2 張訂單、`stock = 0`。
6. table lock。`ALTER TABLE`、`DROP TABLE`、`TRUNCATE` 拿 `ACCESS EXCLUSIVE`，會擋住一般的 `SELECT`。

</details>
