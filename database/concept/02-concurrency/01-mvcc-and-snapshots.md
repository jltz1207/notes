---
title: MVCC and Snapshots
aliases: [MVCC, Multi-Version Concurrency Control, snapshot, isolation level, read committed, repeatable read, xmin, xmax]
tags: [database, postgresql, concurrency, mvcc, transaction]
created: 2026-11-06
related: ["[[Row Locking]]", "[[Transactions and Autocommit]]", "[[Connection and Session]]"]
---

# MVCC 與 Snapshot

> [!summary] TL;DR
> - 兩個 session 同時看同一筆庫存，可能一個看到 `1`、一個看到 `0`。原因是 **MVCC（Multi-Version Concurrency Control，多版本並行控制）**：同一個 row 同時存在多個版本，每個 transaction 只看得到「對自己可見」的那個。
> - PostgreSQL 的 `UPDATE` **不覆寫舊 row**，而是寫一個新版本。舊版本留在 table 裡，之後由 `VACUUM` 清掉。PostgreSQL **沒有 undo log**。
> - 哪個版本可見，由 **snapshot** 決定。snapshot 記錄「拍下那一刻，哪些 transaction 已經 commit」。
> - ⚠️ snapshot **不是每個 session 一張**（原筆記的說法），拍攝時機由 isolation level 決定：
>     - `read committed`（PostgreSQL 預設）：**每個 statement** 一張。B commit 之後，A 的下一個 `SELECT` 就看到新值。
>     - `repeatable read`：**每個 transaction** 一張（第一個 statement 時拍）。A 要等自己的 transaction 結束，才看得到新值。
> - 不管哪個 level，PostgreSQL 都**看不到別人還沒 commit 的變更**（沒有 dirty read）。
> - 可見性只解決「讀」。兩個 transaction 改同一個 row 時還是要排隊，見 [02-row-locking.md](02-row-locking.md)。

> [!info] 查證
> - 查證日期：2026-11-06。
> - **本篇沒有實測**：所有 SQL 輸出都依 PostgreSQL 16 官方文件 *Chapter 13. Concurrency Control*（13.1 Introduction、13.2 Transaction Isolation）與 *Chapter 73.6 Database Page Layout*（`t_xmin` / `t_xmax`）推導，標「未實測」。
> - transaction ID（`100`、`101`）是示意數字。
> - 預設 isolation level 是 `read committed`，這點在 [../01-connections-and-sessions/01-connection-and-session.md](../01-connections-and-sessions/01-connection-and-session.md) <u>Section 4</u> 實測過（PostgreSQL 16.2）。

---
## 1. 兩個 session 為什麼看到不同的庫存？

### 1.1 問題：A 看到 1，B 已經把它改成 0

沿用 [../01-connections-and-sessions/05-request-lifecycle.md](../01-connections-and-sessions/05-request-lifecycle.md) 的線上書店：`inventory` 裡 `item_id = 1` 的書只剩 `stock = 1`。

原筆記的情境：

1. **Session A** 讀庫存：看到 `1`。
2. **Session B** 也讀庫存，決定買下，把它改成 `0`。
3. **database** 更新了資料，但 **Session A 還是看到 `1`**，直到 A「刷新」為止。

原筆記用的比喻是拍立得：每個 session 拿著一張照片，照片不會因為實物改變而改變。

這帶出兩個問題：

- B 改了資料，A 看到的 `1` 是從哪裡來的？（<u>Section 1.2</u>）
- A 什麼時候才會「刷新」？（<u>Section 2</u>）

---
### 1.2 `UPDATE` 不覆寫，而是多寫一個版本

B 執行 `UPDATE inventory SET stock = 0 WHERE item_id = 1` 之後，table 裡**同時有兩個版本**（示意，未實測）：

```mermaid
graph LR
    subgraph Heap["inventory 的 table 檔案（heap）"]
        V1["版本 1<br/>item_id=1, stock=1<br/>xmin=100, xmax=101"]
        V2["版本 2<br/>item_id=1, stock=0<br/>xmin=101, xmax=0"]
        V1 -- "UPDATE 產生新版本" --> V2
    end
    A["Session A 的 snapshot<br/>101 還沒 commit"] -. "看得到" .-> V1
    B["Session B（txid 101）"] -. "看得到自己寫的" .-> V2
```

- 舊版本沒有被刪掉，只是被標上「被 transaction `101` 取代」（`xmax=101`）。
- A 和 B 讀同一個 row，拿到的是**不同的版本**。這就是 MVCC 的 multi-version。
- 讀的人不用等寫的人：A 讀版本 1 時，不需要等 B 結束。

<br/>

> **`xmin` / `xmax` 是什麼**：
>
> PostgreSQL 在每個 row 版本的 header 裡記兩個 transaction ID（依官方文件 *Database Page Layout*，未實測）：
> - `xmin`：**建立**這個版本的 transaction。
> - `xmax`：**刪除或取代**這個版本的 transaction；`0` 表示還沒有人取代它。
>
> 可以用 `SELECT xmin, xmax, * FROM inventory` 直接查看（系統欄位，本篇未實測）。

<br/>

> **PostgreSQL 沒有 undo log**：
>
> 原筆記寫 database 會為每個 session 配置記憶體來放「Undo logs」。這在 PostgreSQL 不成立：
> - PostgreSQL 把舊版本**直接留在 table（heap）裡**，不另外存一份 undo log。
> - 不再被任何 snapshot 需要的舊版本（dead tuple），由 `VACUUM` / autovacuum 回收（引自官方文件 *Routine Vacuuming*，未實測）。
> - Oracle、MySQL InnoDB 才是把舊版本放在 undo log / undo segment 裡（引自各自官方文件，未實測）。
>
> 推論：所以 PostgreSQL 長時間不結束的 transaction（例如 [../01-connections-and-sessions/02-transactions-and-autocommit.md](../01-connections-and-sessions/02-transactions-and-autocommit.md) <u>Section 3</u> 的 `idle in transaction`）會讓 dead tuple 無法回收，table 變肥。

---
### 1.3 snapshot：決定哪個版本對我可見

snapshot 是一份清單，記錄「拍下那一刻，哪些 transaction 已經 commit」。

一個版本對某張 snapshot **可見**，要同時滿足（依官方文件整理，簡化版，未實測）：

- 建立它的 `xmin` 在 snapshot 拍下時**已經 commit**。
- 取代它的 `xmax` 是 `0`，或者在 snapshot 拍下時**還沒 commit**。

套到 <u>Section 1.2</u> 的例子，A 的 snapshot 拍下時 `101` 還沒 commit：

- 版本 1：`xmin=100` 已 commit ✅；`xmax=101` 還沒 commit ✅ → **可見**，A 看到 `stock = 1`。
- 版本 2：`xmin=101` 還沒 commit ❌ → **不可見**。

> 「A 什麼時候看到 `0`」就等於「A 什麼時候拍一張 `101` 已經 commit 的新 snapshot」。

---
## 2. snapshot 什麼時候拍？

### 2.1 原筆記哪裡要修正

> [!note] 和原筆記的差異
> 原筆記：「When you start a **session**, the database gives you a Polaroid photo」，以及「Until Session A refreshes (**ends its transaction** and starts a new one)」。
> - 第一句不成立：snapshot 和 session 無關。一個 session 會先後跑很多個 transaction（見 [../01-connections-and-sessions/01-connection-and-session.md](../01-connections-and-sessions/01-connection-and-session.md) <u>Section 5.2</u>），每個 transaction 都會拍新的 snapshot。
> - 第二句只在 `repeatable read` / `serializable` 成立。PostgreSQL 預設的 `read committed` 是**每個 statement** 拍一張，不用等 transaction 結束。

---
### 2.2 `read committed`（預設）：每個 statement 一張

同一個情境，兩個 session 都在 transaction 裡（未實測，依官方文件 *13.2.1 Read Committed Isolation Level* 推導）：

```mermaid
sequenceDiagram
    participant A as Session A
    participant DB as inventory item_id=1
    participant B as Session B
    A->>DB: BEGIN
    A->>DB: ① SELECT stock
    DB-->>A: 1
    B->>DB: BEGIN
    B->>DB: ② UPDATE stock = 0（txid 101）
    A->>DB: ③ SELECT stock
    DB-->>A: 1（101 還沒 commit）
    B->>DB: ④ COMMIT
    A->>DB: ⑤ SELECT stock
    DB-->>A: 0（新 snapshot，101 已 commit）
    A->>DB: COMMIT
```

- ③ 看到 `1`：B 還沒 commit，所有 isolation level 都看不到未 commit 的變更。
- ⑤ 看到 `0`：A **還在同一個 transaction 裡**，但 ⑤ 是新的 statement，拍了新的 snapshot。
- 同一個 transaction 裡，③ 和 ⑤ 讀到不同的值，這叫 **non-repeatable read**。`read committed` 允許它發生。

---
### 2.3 `repeatable read`：整個 transaction 一張

同樣的步驟，只把 A 的 `BEGIN` 換成 `BEGIN ISOLATION LEVEL REPEATABLE READ`（未實測，依官方文件 *13.2.2 Repeatable Read Isolation Level* 推導）：

```mermaid
sequenceDiagram
    participant A as Session A（repeatable read）
    participant DB as inventory item_id=1
    participant B as Session B
    A->>DB: BEGIN ISOLATION LEVEL REPEATABLE READ
    A->>DB: ① SELECT stock（這時拍 snapshot）
    DB-->>A: 1
    B->>DB: BEGIN
    B->>DB: ② UPDATE stock = 0
    B->>DB: ④ COMMIT
    A->>DB: ⑤ SELECT stock
    DB-->>A: 1（還是 ① 那張 snapshot）
    A->>DB: COMMIT
    A->>DB: ⑥ SELECT stock（新 transaction）
    DB-->>A: 0
```

- 和 <u>Section 2.2</u> 的差異只在 ⑤：`1`（repeatable read）vs `0`（read committed）。
- snapshot 是在 transaction 的**第一個 statement** 拍的，不是在 `BEGIN` 時拍（依官方文件，未實測）。
- 這才是原筆記描述的行為：A 要結束 transaction（⑥），才看得到新值。

<br/>

> **如果 A 在 ⑤ 之後也想改這個 row**：
>
> 在 `repeatable read` 下，A 對已經被 B 改過並 commit 的 row 執行 `UPDATE`，會直接失敗（引自官方文件，未實測）：
> ```
> ERROR:  could not serialize access due to concurrent update
> ```
> app 要 rollback 再重試整個 transaction。`read committed` 下的行為不同，見 [02-row-locking.md](02-row-locking.md) <u>Section 2.2</u>。

---
### 2.4 四個 isolation level 對照

以下依官方文件 *Table 13.1 Transaction Isolation Levels* 與 *13.2 Transaction Isolation*，PostgreSQL 的行為，未實測：

| isolation level | snapshot 何時拍 | 看得到別人未 commit 的變更（dirty read） | 同一 transaction 重複讀可能不同（non-repeatable read） |
|---|---|---|---|
| `read uncommitted` | 在 PostgreSQL 等同 `read committed` | ❌ | ✅ 可能 |
| `read committed`（預設） | 每個 statement | ❌ | ✅ 可能 |
| `repeatable read` | transaction 的第一個 statement | ❌ | ❌ |
| `serializable` | 同 `repeatable read`，另外偵測會造成不一致的讀寫組合 | ❌ | ❌ |

- SQL 標準允許 `read uncommitted` 出現 dirty read，但 PostgreSQL 沒有實作，所以**任何 level 都看不到未 commit 的資料**。
- 設定方式：
    - 單一 transaction：`BEGIN ISOLATION LEVEL REPEATABLE READ;`
    - 整個 session：`SET default_transaction_isolation = 'repeatable read';`（session state，會跟著 pool 的 connection 殘留，見 [../01-connections-and-sessions/03-connection-pooling.md](../01-connections-and-sessions/03-connection-pooling.md) <u>Section 4</u>）

---
## 3. 看得到舊值，不代表可以照舊值寫

<u>Section 2.2</u> 的 ③ 裡，A 看到 `stock = 1`。如果 A 照這個值決定「還有貨，賣出」，然後寫回 `stock = 0`，同一本書就賣了兩次。

- MVCC 只保證**讀**不會被寫擋住，也不會讀到半套資料。
- 兩個 transaction **改同一個 row** 時，PostgreSQL 用 row lock 讓後到的排隊。
- 「先讀再寫」的情況，要用 `SELECT ... FOR UPDATE` 先鎖住，或把判斷寫進 `UPDATE` 本身。

> 這是 [02-row-locking.md](02-row-locking.md) 的主題。

---
## Self-Test

1. B 執行 `UPDATE inventory SET stock = 0` 後還沒 commit，A 讀到的 `1` 存在哪裡？
2. PostgreSQL 的舊版本 row 存在 undo log 嗎？誰負責清掉？
3. 「每個 session 開始時拿到一張 snapshot」這句話哪裡不對？
4. 預設的 isolation level 下，A 在同一個 transaction 裡讀了兩次庫存，中間 B commit 了。A 兩次讀到的一樣嗎？
5. 換成 `repeatable read`，同一題答案是什麼？A 什麼時候才看得到 B 的修改？
6. PostgreSQL 設成 `read uncommitted`，能看到別人還沒 commit 的資料嗎？

<details>
<summary>答案</summary>

1. 在 table（heap）裡的舊版本 row。B 的 `UPDATE` 寫了一個新版本，舊版本被標上 `xmax=101`，對 A 的 snapshot 仍然可見。
2. 不是。PostgreSQL 沒有 undo log，舊版本直接留在 table 裡，由 `VACUUM` / autovacuum 回收不再需要的 dead tuple。
3. snapshot 和 session 無關。`read committed` 每個 statement 拍一張；`repeatable read` / `serializable` 每個 transaction 拍一張。一個 session 會先後拍很多張。
4. 不一樣。`read committed` 每個 statement 拍新 snapshot，B commit 後的第二次讀會看到 `0`（non-repeatable read）。
5. 一樣，兩次都是 `1`。A 結束自己的 transaction、開新的 transaction 之後才看得到 `0`。
6. 不能。PostgreSQL 的 `read uncommitted` 行為等同 `read committed`，任何 level 都不會出現 dirty read。

</details>
