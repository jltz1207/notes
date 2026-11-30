---
title: B-Tree Index
aliases: [index, B-Tree, btree, Seq Scan, Index Scan, CREATE INDEX, EXPLAIN]
tags: [database, postgresql, index, performance]
created: 2026-11-06
related: ["[[Transactions and Autocommit]]", "[[Row Locking]]"]
---

# B-Tree Index

> [!summary] TL;DR
> - **index** 是 table 以外另一份**排好序**的資料結構，用來加快查找。PostgreSQL 預設的 index 種類是 **B-Tree**。
> - 沒有 index：在 1,000,000 筆 `users` 裡找一個 email，要從第 1 筆逐筆比對（**Seq Scan**），最壞 1,000,000 次，讀大量 disk。
> - 有 index：在排好序的清單裡二分查找，⌈log₂ 1,000,000⌉ = **20 次比較**。這是原筆記「約 20 次 jump」的來源。
> - ⚠️ 實際讀的 **page** 數更少：B-Tree 每個 page 放幾百個 key，100 萬筆大約只有 **3 層**，讀 3 個 index page + 1 個 table page（推論，示意數字）。
> - 代價：每次 `INSERT` / `UPDATE` / `DELETE` 都要多改 index，也多佔空間。table 很小，或要撈出大部分 row 時，planner 會選 Seq Scan。
> - 上線中的 table 建 index，用 `CREATE INDEX CONCURRENTLY`，避免擋住寫入。

> [!info] 查證
> - 查證日期：2026-11-06。
> - **本篇沒有實測**：`EXPLAIN` 輸出、page 數、每個 page 放幾個 key 都是示意，標「示意」或「推論」。
> - 依據：PostgreSQL 16 官方文件 *Chapter 11. Indexes*（11.1 Introduction、11.2 Index Types）、*CREATE INDEX*、*Chapter 67 B-Tree Indexes*、*73.6 Database Page Layout*（page 大小預設 8 kB）。
> - 原筆記的例子：`users` table 有 1,000,000 筆，用 email 找一個人。本篇全篇沿用。

---
## 1. 100 萬個使用者裡找一個 email，要看幾筆？

### 1.1 沒有 index：從第 1 筆看到最後一筆

```sql
SELECT * FROM users WHERE email = 'jason@example.com';
```

沒有 index 時，database 只能這樣做：

```mermaid
flowchart LR
    R1["row 1<br/>amy@example.com"] -->|"不是"| R2["row 2<br/>ben@example.com"]
    R2 -->|"不是"| R3["row 3 ..."]
    R3 -->|"……"| RN["row 1,000,000"]
    RN --> E["最壞比對 1,000,000 次<br/>整張 table 都讀過"]
```

- 這叫 **Seq Scan**（sequential scan，循序掃描）。
- 找到一筆也不能停：`email` 沒有 unique 限制的話，後面可能還有一樣的。
- 成本主要在 **disk I/O**：整張 table 的 page 都要讀進記憶體（原筆記）。

> 不管要找的那一筆在哪裡，成本都和 table 大小成正比。

---
### 1.2 有 index：查一份排好序的清單

`CREATE INDEX` 之後，database 另外維護一份**按 email 排序**的清單，每一筆附上「這個 row 在 table 的哪裡」：

```
aaron@example.com   → table 的 page 8812, 第 3 筆
amy@example.com     → page 1, 第 1 筆
ben@example.com     → page 1, 第 2 筆
...
jason@example.com   → page 4021, 第 17 筆
...
zoe@example.com     → page 9530, 第 40 筆
```

（示意，位置是編的）

- 清單是排好序的，所以不用從頭找，可以**二分查找**：看中間那筆，比 `jason` 大就往前半找，小就往後半找。
- 找到後，照位置直接去 table 讀那一個 row。
- 這份「位置」在 PostgreSQL 叫 **TID**（tuple identifier）：`(page 編號, page 內第幾筆)`。

---
### 1.3 「約 20 次」是怎麼算的？

二分查找每比一次，範圍砍半。100 萬筆要砍幾次才剩 1 筆：

- 2¹⁹ = 524,288，比 1,000,000 小，19 次不夠。
- 2²⁰ = 1,048,576，大於等於 1,000,000，**20 次**夠了。

所以原筆記說「about 20 jumps instead of 1 million checks」：

| | 最壞比對次數 |
|---|---|
| Seq Scan | 1,000,000 |
| 排序清單 + 二分查找 | 20 |

> 這 20 次是**比較次數**。database 真正在意的是讀了幾個 **page**，見 <u>Section 2</u>。

---
## 2. B-Tree：一個 page 放幾百個 key

### 2.1 為什麼不是 20 次 disk 讀取

原筆記說「usually in a structure called a B-Tree」，沒錯。但 B-Tree 和「一條排好序的清單」不一樣：

- PostgreSQL 以 **page**（預設 8 kB）為單位讀寫 disk。
- B-Tree 的每個 node 就是一個 page，裡面放**幾百個** key，而不是 1 個。
- 所以每往下走一層，範圍不是砍成 1/2，而是砍成**幾百分之一**。

> [!note] 和原筆記的差異
> 原筆記：「find the email in about 20 jumps」。
> - 若「jump」指比較次數：成立，⌈log₂ 1,000,000⌉ = 20。
> - 若「jump」指讀 disk：不成立。B-Tree 大約只讀 3 個 index page + 1 個 table page（<u>Section 2.2</u>，推論）。

---
### 2.2 估算：100 萬筆有幾層？

以下全部是**推論，示意數字**，沒有實際量 index：

- 假設一個 email index 的 entry（key + TID + header）約 40 bytes。
- 一個 page 8,192 bytes，扣掉 page header 等空間，估計放得下約 **200** 個 entry。

逐層往上算：

- 第 3 層（leaf）：1,000,000 ÷ 200 = **5,000** 個 page
- 第 2 層（internal）：5,000 ÷ 200 = **25** 個 page
- 第 1 層（root）：25 個 page 一個 root page 就放得下 → **1** 個 page

換個方向驗算：200 × 200 = 40,000，比 1,000,000 小，2 層不夠；200 × 200 × 200 = 8,000,000，大於等於 1,000,000，3 層夠了。

```mermaid
flowchart TD
    Root["① root page（1 個）<br/>... | jack | kate | ...<br/>jason 介於 jack 和 kate 之間"] -->|"往 jack 那格走"| Int["② internal page（25 個中的 1 個）<br/>... | janet | jay | ...<br/>jason 介於 janet 和 jay 之間"]
    Int -->|"往 janet 那格走"| Leaf["③ leaf page（5,000 個中的 1 個）<br/>janet, jared, jason, ...<br/>jason → TID (4021, 17)"]
    Leaf -->|"用 TID 讀 table"| Heap["④ table page 4021<br/>第 17 筆：jason 的完整 row"]
```

- 全程只讀 **4 個 page**：①②③ 是 index，④ 是 table。
- 對照 Seq Scan：要讀整張 table 的所有 page。
- 推論：資料量變成 100 倍（1 億筆），只多 1 層左右（200⁴ = 16 億）。這是 B-Tree 適合大 table 的原因。

---
## 3. 怎麼建、怎麼確認有用到

### 3.1 建立

```sql
-- 一般建立：建立期間擋住這張 table 的 INSERT / UPDATE / DELETE
CREATE INDEX users_email_idx ON users (email);

-- 上線中的 table：不擋寫入，但不能放在 transaction block 裡
CREATE INDEX CONCURRENTLY users_email_idx ON users (email);
```

- 不指定種類時就是 B-Tree（`USING btree`）。
- `UNIQUE` constraint 和 `PRIMARY KEY` 會**自動建立** B-Tree index（引自官方文件 *11.6 Unique Indexes*，未實測）。`email` 如果本來就設了 `UNIQUE`，就不用再建一次。
- `CONCURRENTLY` 為什麼不能在 transaction 裡、和 driver autocommit 的關係，見 [../01-connections-and-sessions/02-transactions-and-autocommit.md](../01-connections-and-sessions/02-transactions-and-autocommit.md) <u>Section 5</u>。
- 一般 `CREATE INDEX` 會擋寫入，見 [../02-concurrency/02-row-locking.md](../02-concurrency/02-row-locking.md) <u>Section 3.3</u>。

---
### 3.2 用 `EXPLAIN` 看 planner 選了什麼

```sql
EXPLAIN SELECT * FROM users WHERE email = 'jason@example.com';
```

建 index 前後，plan 的**形狀**大致如下（示意，未實測，cost 數字省略）：

```
-- 建 index 前
Seq Scan on users
  Filter: (email = 'jason@example.com'::text)

-- 建 index 後
Index Scan using users_email_idx on users
  Index Cond: (email = 'jason@example.com'::text)
```

- `Seq Scan` + `Filter`：逐筆比對（<u>Section 1.1</u>）。
- `Index Scan` + `Index Cond`：走 B-Tree 找到 TID，再讀 table（<u>Section 2.2</u>）。
- 要看實際執行時間與讀了幾個 page，用 `EXPLAIN (ANALYZE, BUFFERS)`。它會**真的執行**這個 query，對 `UPDATE` / `DELETE` 要小心。

---
## 4. 代價與限制

### 4.1 寫入變慢、多佔空間

- 每次 `INSERT`，每個 index 都要插入一筆 entry。
- `UPDATE` 改到 index 欄位時，index 也要更新。推論：因為 MVCC 的 `UPDATE` 會寫新版本（[../02-concurrency/01-mvcc-and-snapshots.md](../02-concurrency/01-mvcc-and-snapshots.md) <u>Section 1.2</u>），新版本通常也需要新的 index entry。PostgreSQL 的 HOT update 在某些條件下可以省掉，本篇未展開。
- index 本身佔 disk 空間：<u>Section 2.2</u> 的估算約 5,026 個 page × 8 kB ≈ 40 MB（推論，示意）。

> 不是每個欄位都建 index。只建在常出現在 `WHERE`、`JOIN`、`ORDER BY` 的欄位上。

---
### 4.2 有 index 也不一定會用

planner 依統計資料估算成本，自己決定要不要用 index（引自官方文件 *Chapter 14 Performance Tips*，未實測）：

- table 很小：幾個 page 直接 Seq Scan，比走 index 再回 table 便宜。
- 要撈出大部分 row：例如 `WHERE created_at > '2000-01-01'` 符合 90% 的 row，逐筆回 table 讀反而更慢。
- 條件和 index 不符：
    - `WHERE lower(email) = '...'` 用不到 `(email)` 的 index，要建 expression index `ON users (lower(email))`。
    - `WHERE email LIKE '%@example.com'`（開頭是萬用字元）用不到 B-Tree 的排序。

以上情況都未實測。

---
## Self-Test

1. 沒有 index 時，在 1,000,000 筆 `users` 裡找一個 email，最壞要比對幾次？叫什麼 scan？
2. 「約 20 次」是怎麼算出來的？
3. 為什麼 B-Tree 找一筆實際只讀約 4 個 page，而不是 20 個？
4. `email` 欄位已經設了 `UNIQUE`，還要另外 `CREATE INDEX` 嗎？
5. 上線中的 table 要加 index，該用哪個指令？有什麼限制？
6. 舉兩個「有 index 但 planner 不用」的情況。

<details>
<summary>答案</summary>

1. 1,000,000 次，Seq Scan。
2. 二分查找每次砍半：2¹⁹ = 524,288 不夠，2²⁰ = 1,048,576 夠，所以 20 次比較。
3. B-Tree 的每個 node 是一個 8 kB 的 page，放幾百個 key。每往下一層，範圍縮成幾百分之一，100 萬筆約 3 層（推論），加上回 table 讀 1 個 page。
4. 不用。`UNIQUE` constraint 會自動建立 B-Tree index。
5. `CREATE INDEX CONCURRENTLY`。不能在 transaction block 裡執行，driver 要用 autocommit。
6. 任兩個：table 很小；條件會撈出大部分 row；條件對欄位套了函式（`lower(email)`）；`LIKE` 以萬用字元開頭。

</details>
