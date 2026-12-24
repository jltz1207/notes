---
title: Leave policy 和 leave rank 是甚麼
aliases:
  - leave policy
  - leave rank
  - HRM_LP_LEAVE_POLICY
  - HRM_LR_LEAVE_RANK
tags:
  - skh
  - hrmis2
  - hress
  - leave
created: 2026-11-12
related: ["[[02-policy-columns]]", "[[03-how-policy-is-chosen]]", "[[00-leave-tables]]"]
---

# Leave policy 和 leave rank 是甚麼

## TL;DR

- **Leave policy**（`HRM_LP_LEAVE_POLICY`）：一套假期規則，例如一年派多少天、會不會 forfeit、forfeit 寬限期多少個月。
- **Leave rank**（`HRM_LR_LEAVE_RANK`）：決定「哪些同工用哪個 policy」，按 rank × leave type × 聘用類別 × 全職 / 兼職 × 年資 × 試用期配對。
- 同工本身沒有直接記用哪個 policy，每次都由現時的 rank 經 leave rank 找出來。
- 兩個表都在 HRMIS2（mbx）設定，HRESS 只讀。

---
## 1. 兩個表的分工

| 表 | 一行代表 | 例子 |
|---|---|---|
| `HRM_LP_LEAVE_POLICY` | 一套規則 | 「AL 每年 20 天，forfeit 寬限期 12 個月」 |
| `HRM_LR_LEAVE_RANK` | 一條配對：某 rank + 某 leave type（+ 條件）→ 某 policy | 「rank X、AL、年資 10 年或以上 → policy Y」 |

- 一個 policy 可以被很多條 leave rank 用（多個 rank 共用同一套規則）。
- 同一個 rank、同一種 leave type 可以有多條 leave rank，用聘用類別、全職 / 兼職、年資、試用期分開（見 [03-how-policy-is-chosen.md](03-how-policy-is-chosen.md)）。

---
## 2. 同工怎樣連到 policy

```text
HRM_SPI_STAFF_PERSONAL_INFO（同工）
  → HRM_SAC_STAFF_ACTION_CHANGE（sac_action_type = 'G'，rank 異動）
      SAC_DEST_OBJ_ID = rank 的 GRA_SEQ_NUM
  → HRM_LR_LEAVE_RANK（LR_GRA_SEQ_NUM = rank，LR_LT_SEQ_NUM = leave type）
  → HRM_LP_LEAVE_POLICY（LR_LP_POLICY_NUM）
```

- 同工升職或調 rank 後，下一次計算就會自動用新 rank 的 policy，不用另外改同工資料。
- 欄位的連接見 [../leave-tables/00-leave-tables.md](../leave-tables/00-leave-tables.md) <u>Section 2.1</u>。

---
## 3. 在哪裏設定（mbx）

| 設定 | 頁面 | 寫 DB |
|---|---|---|
| 新增 policy | `wcFramework/HR/Leave/newLeavePolicy.aspx` | `createLeavePolicy()`（`SqlDataProvider.cs:5161`）：insert 一行 |
| 修改 policy | `wcFramework/HR/Leave/editLeavePolicy.aspx` | `updateLeavePolicy()`（`SqlDataProvider.cs:4984`）：`UPDATE ... WHERE LP_SEQ_NUM = @seqNum` |
| policy 列表 | `wcFramework/HR/Leave/listLeavePolicy.aspx` | — |
| rank ↔ policy 配對 | `wcFramework/HR/Leave/editRankPolicy.aspx`、`listRankPolicy.aspx` | `addLeaveRank()`（`SqlDataProvider.cs:7548`） |

- **新增 policy 時 `LP_SEQ_NUM` = `LP_POLICY_NUM`**：`newLeavePolicy.aspx.cs:81` 用 `getTableSeqNum("HRM_LP_LEAVE_POLICY")` 取一個號碼，insert 時兩欄都填這個號碼。
- **修改 policy 是直接覆蓋**：`updateLeavePolicy()` 按 `LP_SEQ_NUM` update 同一行，不會新增版本。所以改了 policy（例如 `LP_FORFEIT_PERIOD`），之後所有用這個 policy 的同工都會用新值。

> [!note] 推論，未查證
> - `LP_DT_EFFECT`、`LP_DT_EXPY`、`LP_CURRENT_FLAG` 看似用來分版本，但 mbx 修改時是覆蓋同一行。DB 裏同一個 `LP_POLICY_NUM` 有沒有多行（例如 v1.0 搬過來的資料），未查。
> - 這個同工的 `forfeitPeriod` 由 2 個月變成 12 個月（見 [../AL/01-annual-leave-init-date.md](../AL/01-annual-leave-init-date.md) <u>Section 2</u>），可能就是有人在 `editLeavePolicy.aspx` 改了 `LP_FORFEIT_PERIOD`。
