---
title: CROSS APPLY and OUTER APPLY
aliases: [cross apply, outer apply, APPLY operator, lateral join, top 1 per row]
tags: [database, sql-server, t-sql, apply, join]
created: 2026-12-16
related: []
---

# CROSS APPLY and OUTER APPLY

> 查證日期：2026-12-16 ｜ 在 SQL Server 2019（15.0，LocalDB）用假資料實測，輸出都是真實結果。

---

## TL;DR

- `APPLY` 像 for-each loop：對左邊**每一行**執行一次右邊的 subquery，再把結果接上去。
- 右邊找不到時：
    - `CROSS APPLY` 整行剔除，類似 `INNER JOIN`。
    - `OUTER APPLY` 保留該行，右邊欄位是 `NULL`，類似 `LEFT JOIN`。
- 和 `JOIN` 的分別：`APPLY` 的 subquery **可以用左邊那行的值**。
- 最常見用途：為每一行找「最接近 / 最新的一筆」（`TOP 1` + `ORDER BY`）。

---

## 1. 問題：每張假要配哪一筆 txn？

txn table 沒有 `leave_id`，只能用時間配對。要找的是 patch（`2026-11-30 17:42:40`）**之後**的批核 txn。

`#leave`（status 1 = 已批准，4 = 已取消）：

| leave_id | staff_id | status | mod_dt |
|---|---|---|---|
| 101 | D01 | 4 | 12-10 16:23:08.437 |
| 102 | D01 | 4 | 12-10 16:23:09.953 |
| 103 | D01 | 1 | 11-27 17:39:01.393 |

`#txn`：

| txn_id | staff_id | txn_type | cre_dt |
|---|---|---|---|
| 1 | D01 | APPLY | 11-27 17:39:01.407 |
| 2 | D01 | CANCEL | 12-10 16:23:08.453 |
| 3 | D01 | CANCEL | 12-10 16:23:09.970 |

用普通 `JOIN`，條件是「相差 5 秒內」：

```sql
DECLARE @patchDt DATETIME = '2026-11-30 17:42:40';

SELECT l.leave_id, t.txn_id, t.cre_dt
FROM #leave l
JOIN #txn t ON t.staff_id = l.staff_id
  AND t.txn_type = CASE l.status WHEN 1 THEN 'APPLY' ELSE 'CANCEL' END
  AND t.cre_dt > @patchDt
  AND ABS(DATEDIFF(second, t.cre_dt, l.mod_dt)) <= 5
ORDER BY l.leave_id, t.txn_id;
```

```text
leave_id|txn_id|cre_dt
101|2|2026-12-10 16:23:08.453
101|3|2026-12-10 16:23:09.970
102|2|2026-12-10 16:23:08.453
102|3|2026-12-10 16:23:09.970
```

> 兩筆 txn 只差約 1.5 秒，都在 5 秒內，所以每張假配到兩筆，變成重複行。

---

## 2. CROSS APPLY：每張假只取最接近的一筆

```sql
SELECT l.leave_id, t.txn_id, t.cre_dt
FROM #leave l
CROSS APPLY (
    SELECT TOP 1 x.txn_id, x.cre_dt
    FROM #txn x
    WHERE x.staff_id = l.staff_id          -- 用到左邊那行的值
      AND x.txn_type = CASE l.status WHEN 1 THEN 'APPLY' ELSE 'CANCEL' END
      AND x.cre_dt > @patchDt
      AND ABS(DATEDIFF(second, x.cre_dt, l.mod_dt)) <= 5
    ORDER BY ABS(DATEDIFF(millisecond, x.cre_dt, l.mod_dt))   -- 最接近的排第一
) t
ORDER BY l.leave_id;
```

```text
leave_id|txn_id|cre_dt
101|2|2026-12-10 16:23:08.453
102|3|2026-12-10 16:23:09.970
```

- 101、102 各配到一筆，不再重複。
- 103 **消失**：它的 txn 早於 patch，subquery 沒有結果。這裏正好用來過濾「patch 後才批核」。

---

## 3. OUTER APPLY：找不到也保留

同一句 SQL，只把 `CROSS` 改成 `OUTER`：

```text
leave_id|txn_id|cre_dt
101|2|2026-12-10 16:23:08.453
102|3|2026-12-10 16:23:09.970
103|NULL|NULL
```

```mermaid
flowchart LR
    L1["leave 101<br>16:23:08.437"] -->|"最接近，差 17ms"| T2["txn 2<br>16:23:08.453"]
    L2["leave 102<br>16:23:09.953"] -->|"最接近，差 17ms"| T3["txn 3<br>16:23:09.970"]
    L3["leave 103<br>11-27 17:39:01"] -->|"patch 後沒有 txn"| N["沒有結果"]
    N -->|"CROSS APPLY"| X["整行剔除"]
    N -->|"OUTER APPLY"| K["保留，txn_id = NULL"]
```

- 101 和 102 在兩種 APPLY 的結果都一樣，因為右邊有配對到 txn。
- 差別只在 103 這種沒有配對的列：`CROSS APPLY` 剔除，`OUTER APPLY` 保留並補 NULL。

> [!warning] `WHERE` 用到右邊欄位，`OUTER APPLY` 就變回 `CROSS APPLY`
> 加上 `WHERE t.cre_dt > @patchDt` 後，103 又消失了（實測），因為 `NULL > ...` 不是 true。
> 這和 `LEFT JOIN` 的陷阱一樣：右邊的條件要寫在 subquery **裏面**。

---

## 4. 怎樣選

| 想要 | 用 |
|---|---|
| 只是用 key 對 key | `JOIN` / `LEFT JOIN` |
| 每行取最接近 / 最新的 N 筆，沒有就不要 | `CROSS APPLY` + `TOP N` |
| 同上，但沒有也要列出 | `OUTER APPLY` + `TOP N` |

`JOIN` 的 subquery 看不到左邊那行，寫 `WHERE x.staff_id = l.staff_id` 會報錯（實測）：

```text
Msg 4104: The multi-part identifier "l.staff_id" could not be bound.
```

---

## 5. 要留意

- **`TOP 1` 一定要配 `ORDER BY`**：否則取到哪一筆沒有保證（引自官方文件，未實測）。
- **排序的單位要夠細**：用 `second` 比較時，相差 1 秒內的 txn 可能同分，`TOP 1` 便不確定。本例用 `millisecond`。
    - `DATEDIFF(millisecond, ...)` 相差超過約 24 天會 overflow（引自官方文件，未實測）。日期可能相距很遠時，改用 `second`。
- **沒有 `GROUP BY` 的 aggregate 永遠有一行**：`CROSS APPLY (SELECT COUNT(*) ...)` 找不到時回傳 `0`，所以 103 **不會**被剔除（實測）。
- **效能**：邏輯上是每行執行一次，所以右邊的 table 最好有對應 `WHERE` 的 index，例如 `(staff_id, txn_type, cre_dt)`（推論，未實測）。
