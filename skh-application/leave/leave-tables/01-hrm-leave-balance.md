---
title: HRM_LEAVE_BALANCE（假期結餘表）
aliases:
  - HRM_LEAVE_BALANCE
  - leave balance
  - 假期結餘
tags:
  - skh
  - hrmis2
  - hress
  - leave
created: 2026-11-12
related: ["[[01-annual-leave-init-date]]", "[[03-annual-leave-forfeit]]"]
source: "Ticket #LOG/IT/046787"
---

# HRM_LEAVE_BALANCE（假期結餘表）

## TL;DR

- `HRM_LEAVE_BALANCE` 每個同工、每種假期各有**一行**，記錄剩餘假期（以小時計）和計算用的日期。
- 「balance」指的是這一行紀錄，不只是剩餘天數。
- AL 那行：
  - `bal` = 快到期那一份年假的剩餘
  - `overflow_bal` = 下一份年假已派的部分

---
## 1. 一行代表甚麼

一行 = 一個同工（`spi_seq_num`）× 一種假期（`lt_seq_num`）。例如 AL 是 `lt_seq_num = 100000000`。

- 新增同工時，由 MsgBox 的 `createStaff.aspx.cs` → `createStaffLeaveBalance()` 為每種假期 insert 一行（見 [AL/01-annual-leave-init-date.md](../AL/01-annual-leave-init-date.md)）。
- 之後由排程（例如 AL job）和請假批核更新數值。

例子：staff no. 004916（`spi_seq_num = 100003335`）在 `Bal` sheet 共有 12 行，每種假期一行：

| `seq_num` | `lt_seq_num` | 假期 | `cal_start_dt` | `init_dt` | `bal`（小時） | `overflow_bal`（小時） |
|---|---|---|---|---|---|---|
| 39625 | 100000000 | Annual Leave | 2007-06-11 | 2025-06-01 | 216（9 天） | 200.004（8.3335 天） |
| 39626 | 100000002 | Sick Leave Cat I | 2026-11-11 | 2007-06-11 | 792（33 天，Cat I） | 2016（84 天，Cat II） |
| 39627 | 100000003 | Injury Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39628 | 100000004 | Marriage Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39629 | 100000005 | Health Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39630 | 100000006 | Maternity Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39631 | 100000007 | No Paid Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39632 | 100000008 | Study Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39633 | 100000009 | Compensation Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39634 | 100000010 | Jury Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39635 | 100000012 | Compassionate Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |
| 39636 | 100000013 | Paternity Leave | 2007-06-11 | 2018-06-01 | 0 | 0 |

- 只有 AL 和 SL 有結餘；其他假期是 0，要申請或 grant 時才會用到。
- **SL Cat II 沒有自己的一行**：它記在 SL Cat I 那行的 `overflow_bal`（見 <u>Section 4</u>）。
- **AL 和 SL 用日期的方式不同**：
  - AL 用 `init_dt`、`forfeit_dt` 計年度和到期日。
  - SL 那行的 `init_dt` 仍是入職日 2007-06-11，`cal_start_dt` 卻是 2026-11-11（SL 排程更新的計算日）。

> [!note] 推論，未查證
> - 假期名稱是用 `lt_seq_num` 對照 `DataConst.LeaveType.SysId`（MVC-HR）和 `HRConstant.LEAVE_TYPE_*`（mbx）得出的，沒有查 `HRM_LT_LEAVE_TYPE` 的實際名稱。
> - SL 的 `cal_start_dt` 是 SL 排程寫入的（`OldSqlDataProvider.cs:18698` 的 update 把 `cal_start_dt` 設成 `@sick_calc_dt`），它的計法未查。
> - `Bal` sheet 可能不是完整匯出（例如沒有 `lt_seq_num = 100000014`），未確認。

---
## 2. 欄位

### 2.1 欄位意思

欄位意思來自 entity `HR.Core/Entity/LeaveBalance.cs`（MVC-HR）的註解。

| 欄位 | 意思 |
|---|---|
| `seq_num` | primary key |
| `spi_seq_num` | 同工 |
| `lt_seq_num` | 假期種類 |
| `cal_start_dt` | 計算起點，即入職日 |
| `init_dt` / `next_init_dt` | 這一份 / 下一份假期的開始日 |
| `forfeit_dt` / `next_forfeit_dt` | 這一份 / 下一份假期的到期日 |
| `bal` | 剩餘假期，**以小時計**（v2.0 起；v1.0 以天計） |
| `overflow_bal` | 另一部分結餘，以小時計（AL、SL 用法不同，見 <u>Section 3</u>、<u>Section 4</u>） |
| `acc_bal` | 未查證 |
| `exemption_dt` | 註解寫 "may be no use" |
| `start_dt` / `end_dt` | 有效期（特別假期用，見 <u>Section 4</u>） |
| `expiry_dt` | 已不用（`[Obsolete]`），到期日看 `forfeit_dt` 或 `end_dt` |

---
### 2.2 例子

staff no. 004916 的 AL 那行（`leave breakdown.xlsx` 的 `Bal` sheet）：

| 欄位 | 值 |
|---|---|
| `cal_start_dt` | 2007-06-11 |
| `init_dt` / `next_init_dt` | 2025-06-01 / 2026-06-01 |
| `forfeit_dt` / `next_forfeit_dt` | 2027-06-01 / 2028-06-01 |
| `bal` | 216（= 9 天） |
| `overflow_bal` | 200.004（= 8.3335 天） |
| `acc_bal` | 288 |

---
## 3. AL 的 `bal` 和 `overflow_bal`

### 3.1 每月派 accrual 時放進哪一格

`AlScheduledJobSkh.cs:88-146`，每月 1 日：

| 排程日 | 新派的 accrual 放進 | 其他動作 |
|---|---|---|
| 未過 `next_init_dt`（當日也算） | `bal` | — |
| 過了 `next_init_dt`，未到 `forfeit_dt` | `overflow_bal` | — |
| 到了 `forfeit_dt` | 新的 `bal` | 舊 `bal` forfeit；`bal` = `overflow_bal` + 新派的 accrual；`overflow_bal` = 0；四個日期加 1 年 |

- 到了 `forfeit_dt`，如果舊 `bal` 少於 12 小時（0.5 天），不會 forfeit，而是加進新的 `bal`（`AlScheduledJobSkh.cs:97-106`）。

---
### 3.2 用例子驗算

用 staff no. 004916 的資料（`Bal`、`txn`、`breakdown` sheet）：

- **`overflow_bal` = 200.004**：2026-07-01 至 2026-11-01 共 5 次 accrual，每次 40.0008 小時，5 × 40.0008 = 200.004 ✓
- **`bal` = 216**：
  - 2026-06-01 換年後，`bal` = 20 天（480 小時）
  - 扣 breakdown 中 ref 2027-06-01、已批核的假：LD 2189669 第 2 段 3 天 + 2226883 1 天 + 2246199 1 天 + 2279959 3 天 + 2291775 3 天 = 11 天
  - 20 − 11 = 9 天 = 216 小時 ✓

---
## 4. 其他假期

- **SL（病假）**：`bal` = Cat I，`overflow_bal` = Cat II（`LeaveService.cs:2413` 註解）。
- **特別假期**（例如產假，policy `IsRule1Inuse = "T"`）：grant 時用 `start_dt`、`end_dt` 記錄有效期，`forfeit_dt` = `end_dt`（`LeaveService.cs:343-345`、`411-413`）。

> [!note] 未查證
> `acc_bal` 的意思和計法未查。

---
## 5. 交易紀錄（`HRM_LBT_LEAVE_BAL_TXN`）

`HRM_LEAVE_BALANCE` 只存「現在剩多少」；每次結餘有變動，另外在 `HRM_LBT_LEAVE_BAL_TXN` 記一筆交易紀錄。

---
### 5.1 主要欄位

| 欄位 | 意思 |
|---|---|
| `LBT_SEQ_NUM` | primary key |
| `LBT_SPI_SEQ_NUM` | 同工 |
| `LBT_LT_SEQ_NUM` | 假期種類（AL = `100000000`） |
| `LBT_TXN_TYPE` | 交易類型（<u>Section 5.2</u>） |
| `LBT_TXN_DATE` | 交易日期；排程寫的紀錄一律是當月 1 號 |
| `LBT_DAY` / `lbt_hour` | 天數 / 小時（1 天 = 24 小時） |
| `cre_by` / `cre_dt` | 誰建立、何時建立（排程是 `SCHEDULE_JOB_AL_SKH`，批核是批核人） |

---
### 5.2 交易類型（`LBT_TXN_TYPE`）

`HRConstant.LEAVE_TXN_*`（mbx）和 `AppConst.LeaveTransactionType`（MVC-HR）相同：

| 值 | 常數 | 意思 |
|---|---|---|
| 100000000 | `LEAVE_TXN_ENTITLE` | 派假（AL 每月 accrual） |
| 100000001 | `LEAVE_TXN_APPLY` | 請假（批核後扣減） |
| 100000002 | `LEAVE_TXN_CANCEL` | 取消請假 |
| 100000003 | `LEAVE_TXN_FORFEIT` | forfeit |
| 100000004 | `LEAVE_TXN_ADD` | 加 |
| 100000005 | `LEAVE_TXN_MINUS` | 減 |
| 100000006 | `LEAVE_TXN_ADJUST` | 調整 |
| 100000007 | `LEAVE_TXN_BUY` | 買假 |
| 100000008 | `LEAVE_TXN_SELL` | 賣假 |
| 100000009 | `LEAVE_TXN_GRANT` | grant（特別假期） |

- 100000004 至 100000009 的意思只來自常數名稱，未查證。

---
### 5.3 例子

staff no. 004916（`leave breakdown.xlsx` 的 `txn` sheet）：

| `LBT_SEQ_NUM` | `LBT_LT_SEQ_NUM` | `LBT_TXN_TYPE` | `LBT_TXN_DATE` | `LBT_DAY` | `cre_by` | 是甚麼 |
|---|---|---|---|---|---|---|
| 5364283 | 100000000（AL） | 100000001（請假） | 2026-11-02 | 3 | ekwwong | LD 2291775（2026-11-25 至 11-27）第二層批核 |
| 5360345 | 100000000（AL） | 100000000（派假） | 2026-11-01 | 1.6667 | SCHEDULE_JOB_AL_SKH | 每月 accrual |
| 5265451 | 100000000（AL） | 100000003（forfeit） | 2026-06-01 | 1.75 | SCHEDULE_JOB_AL_SKH | 2024-06 那份年假到期 |
| 5265452 | 100000000（AL） | 100000000（派假） | 2026-06-01 | 1.6663 | SCHEDULE_JOB_AL_SKH | 每月 accrual |

- 請假的 `LBT_TXN_DATE` 是批核時間（2026-11-02 09:28），不是放假日期。
- HR 截圖的「2023-05-31 Cancellation 3」就是一筆 `100000002`。
- forfeit 會令結餘減少