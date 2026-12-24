---
title: createStaff 怎樣建立 leave balance
aliases:
  - createStaff
  - createStaffLeaveBalance
  - 新增同工 leave
tags:
  - skh
  - hrmis2
  - leave
created: 2026-11-12
related: ["[[01-hrm-leave-balance]]", "[[01-annual-leave-init-date]]", "[[02-annual-leave-schedule-job]]", "[[hrmis2-vs-hress]]"]
---

# createStaff 怎樣建立 leave balance

## TL;DR

- 新增同工在 HRMIS2（mbx）的 `wcFramework/HR/Personnel/createStaff.aspx`，是一個分頁 wizard：Staff Profile → Rank and Post → Salary → Fund → Cost Allocation。
- leave 只在**第一頁 Staff Profile 按 Save** 時處理：
  - 新同工：`createStaffLeaveBalance()`，為每種 leave type 各 insert 一行 `HRM_LEAVE_BALANCE`，`bal` = 0，日期全部 = 入職日。
  - 再按 Save（已有 balance）：`updateStaffLeaveBalance()`，把日期重設成入職日。
- createStaff 不會派假，也不會計算 init date。這些由之後每月 1 日的 AL schedule job 做。

---
## 1. 步驟

`createStaff.aspx.cs` 的 `command()`（`:116`）按按鈕的 `CommandName` 分步：

| 步驟 | `CommandName` | 做甚麼 | 和 leave 的關係 |
|---|---|---|---|
| 1 | `SaveStaffProfile`（`:721`） | `editNewStaffProfile()`：寫個人資料 | **建立 / 重設 `HRM_LEAVE_BALANCE`**（<u>Section 2</u>） |
| 2 | `SaveNewRankPost`（`:744`） | `editNewRankAndPost()` → `assignNewRank()`（`:1991`）、`assignNewPost()`（`:1888`） | rank 寫進 `hrm_sac_staff_action_change`；AL job 用 rank 找 leave policy |
| 3 | `SaveSalaryPackage`（`:762`） | 薪酬 | 無 |
| 4 | `SaveFund`（`:777`） | `editNewProvidentFund()` | 無 |
| 5 | Cost Allocation | 成本分攤 | 無 |

> [!note] 推論，未查證
> AL job 用 `HRM_SPI` → `HRM_SAC`（現時 rank）→ `HRM_LR_LEAVE_RANK` → `HRM_LP_LEAVE_POLICY` 找同工的 leave policy（例如 `forfeitPeriod`）。這是從之前寫的查詢 SQL 得出的，job 內實際讀 policy 的程式未逐行看。

---
## 2. 第 1 步：Save Staff Profile

`SaveStaffProfile`（`:721-735`）：

```csharp
if (Session["staffID"] != null)
{
    editNewStaffProfile("update");   // 這一頁之前已 save 過
}
else
{
    editNewStaffProfile("create");   // 第一次 save
}
showNextPage("RankAndPost");
```

`editNewStaffProfile()`（`:2376`）先把頁面的欄位放進 `personalInfo`，再按 `action` 分兩條路：

| `action` | 個人資料 | leave balance |
|---|---|---|
| `create`（`:2647`） | `staff.createPersonalInfo()` | `createStaffLeaveBalance(spiSeqNum)`（`:2662`） |
| `update`（`:2719`） | `staff.updatePersonalInfo()` | 沒有 balance → `createStaffLeaveBalance()`（`:2735`）；有 → `staff.updateStaffLeaveBalance(spiSeqNum, appointmentDate)`（`:2739`） |

- `create` 的 `spiSeqNum` 來自 `staff.getTableSeqNum("HRM_SPI_STAFF_PERSONAL_INFO")`（`:2482`）。
- 個人資料寫入失敗會 throw，不會建立 leave balance。
- 已有 balance 的判斷：`staff.getLvBalance(spiSeqNum).Rows.Count == 0`。

`update` 的程式（`:2733-2745`）：

```csharp
if (staff.getLvBalance(spiSeqNum).Rows.Count == 0)
{
    createStaffLeaveBalance(spiSeqNum);
}
else
{
    string result = staff.updateStaffLeaveBalance(spiSeqNum, appointmentDate);
}
```

---
## 3. `createStaffLeaveBalance()`：每種 leave type 一行

`createStaff.aspx.cs:1698-1720`：

```csharp
DataTable leaveBalance = initLeaveBalanceTb();               // 先建空的 DataTable
DataTable ltList = md.getLeaveTypeWithCalendar();            // 取所有 leave type
foreach (DataRow dr in ltList.Rows)
{
    // 每種 leave type 加一行
    leaveBalance = initLeaveBalanceTb(leaveBalance, dr["LT_SEQ_NUM"].ToString(), dr["sys_defined_id"].ToString(), spiSeqNum);
}
staff.createStaffLeaveBalance(leaveBalance);                 // 一次過 insert
```

<br/>

`createStaff.aspx.cs:1743-1760`（`initLeaveBalanceTb()`，加一行）：

```csharp
// cal_start_dt、init_dt、next_init_dt：所有 leave type = 入職日
dr["calStartDt"] = appointmentDate;
dr["initDt"] = appointmentDate;
dr["nextInitDt"] = appointmentDate;

// forfeit_dt、next_forfeit_dt、exemption_dt：只有 AL = 入職日，其他 leave type = NULL
dr["forfeitDt"] = (lvSysDefinedId == HRConstant.LEAVE_TYPE_ANNUAL.ToString()) ? appointmentDate : (object)DBNull.Value;
dr["nextFotfeitDt"] = (lvSysDefinedId == HRConstant.LEAVE_TYPE_ANNUAL.ToString()) ? appointmentDate : (object)DBNull.Value;
dr["exempDt"] = (lvSysDefinedId == HRConstant.LEAVE_TYPE_ANNUAL.ToString()) ? appointmentDate : (object)DBNull.Value;
```

- 另有一個無參數的 `initLeaveBalanceTb()`（`:1722`），只是建立空的 `DataTable` 和欄位，沒有資料。

每一行的初始值：

| 欄位 | 所有 leave type | 只有 AL |
|---|---|---|
| `bal`、`overflow_bal`、`acc_bal` | 0 | — |
| `cal_start_dt`、`init_dt`、`next_init_dt` | 入職日 | — |
| `forfeit_dt`、`next_forfeit_dt`、`exemption_dt` | `NULL` | 入職日 |

<br/>

---
**寫 DB：**`SqlDataProvider.cs:16624`（`createStaffLeaveBalance(DataTable)`），在一個 transaction 內逐行 insert：

```sql
insert into HRM_LEAVE_BALANCE(spi_seq_num,lt_seq_num,cal_start_dt,init_dt,
   forfeit_dt,exemption_dt,bal,next_init_dt,next_forfeit_dt,overflow_bal,cre_by,cre_dt,
   mod_by,mod_dt,start_dt,end_dt,expiry_dt,acc_bal)
values(@spiSeqNum,@ltSeqNum,@calStartDt,@initDt,@forfeitDt,@exempDt,@balance,@nextInitDt,@nextFotfeitDt,
   @overflowBal,@userName,@dtNow,@userName,@dtNow,@startDt,@endDt,@expirtDt,@accBalance)
```

- **不會寫 `HRM_LBT_LEAVE_BAL_TXN`**：
  - `HRM_LEAVE_BALANCE` 只存現在剩多少；`HRM_LBT_LEAVE_BAL_TXN` 記每一次結餘變動（派假、請假、forfeit 等）。
  - createStaff 只 insert 一行 `bal` = 0 的 balance，結餘沒有變動，所以沒有交易紀錄。
  - 新同工的第一筆 txn，要等之後第一次跑 AL schedule job 派第一次 accrual 時，才記一筆 `100000000`（ENTITLE）。

> [!note] 推論，未查證
> `MasterData.getLeaveTypeWithCalendar()` 的程式碼不在 mbx repo（可能在已 compile 的 DLL）。它和 leave type 設定頁 `wcFramework/HR/Leave/listLeaveType.aspx` 用同一個 method，所以應該是設定頁列出的所有 leave type。

---
## 4. `updateStaffLeaveBalance()`：重設日期

`SqlDataProvider.cs:16689`：

```sql
update hrm_leave_balance set cal_start_dt = @joinDt, init_dt = @joinDt, next_init_dt = @joinDt,
    forfeit_dt = case when lt_seq_num = 100000000 then @joinDt else null end,
    next_forfeit_dt = case when lt_seq_num = 100000000 then @joinDt else null end,
    exemption_dt = case when lt_seq_num = 100000000 then @joinDt else null end
where spi_seq_num = @spiSeqNum
```

**怎樣重設**：

這句 SQL 會改那個同工**所有** leave type 的行（`where` 只按 `spi_seq_num`，沒有限 leave type），把日期設回 createStaff 剛建立時的樣子：

- 每一行的 `cal_start_dt`、`init_dt`、`next_init_dt` 都設成新的入職日（`@joinDt`）。
- AL 那一行（`lt_seq_num = 100000000`）的 `forfeit_dt`、`next_forfeit_dt`、`exemption_dt` 也設成入職日；其他 leave type 這三欄設成 `NULL`。
- `bal`、`overflow_bal`、`acc_bal` 不在 `set` 裡，所以結餘保持不變。

重設後 AL 那行的 `init_dt` 和 `next_init_dt` 都是入職日，兩者相等。下一次 AL job 的 `handleNewBalance()` 會當它是新的 balance，由 `cal_start_dt` 重新計算四個日期（見 [../AL/01-annual-leave-init-date.md](../AL/01-annual-leave-init-date.md) <u>Section 1.2</u>）。

<br/>

> **例如** -> 入職日改成 2007-06-11：
>
> | 時間點 | `init_dt` | `next_init_dt` | `forfeit_dt` | `next_forfeit_dt` |
> |---|---|---|---|---|
> | 重設前（staff no. 004916 現時，`Bal` sheet） | 2025-06-01 | 2026-06-01 | 2027-06-01 | 2028-06-01 |
> | 重設後 | 2007-06-11 | 2007-06-11 | 2007-06-11 | 2007-06-11 |
> | 下一次 AL job 後（`forfeitPeriod` = 12） | 2007-06-01 | 2008-06-01 | 2009-06-01 | 2010-06-01 |
>
> - `下一次 AL job` 後那一行是按 `handleNewBalance()` 的公式推算的，未實測。
>
> - 除了 createStaff 再按 Save，修改入職日時 `viewStaffProfile.aspx.cs:2479` 也會呼叫它。

<br/>

> **甚麼時候會呼叫 `updateStaffLeaveBalance()`**（兩處都要已有 balance）
>
> | 呼叫位置 | 觸發 | 條件 |
> |---|---|---|
> | `createStaff.aspx.cs:2739` | 新增同工時，第一頁 Staff Profile **再按 Save**（`action = "update"`） | 每次再 save 都會重設 |
> | `viewStaffProfile.aspx.cs:2479` | 修改現有同工的 profile | 只在入職日有改時才重設 |
>
> - **新增同工時**：第一次 Save 走 `create`，只會 `createStaffLeaveBalance()`。成功後 `Session["staffID"]` 被設成新同工的 `spiSeqNum`（`:2664`），所以之後再按 Save 才會走 `update` → `updateStaffLeaveBalance()`。這時 `bal` = 0、日期本來就是入職日，重設沒有實際影響。
> - **修改現有同工的入職日**：四個 AL 日期會由入職年重新計算，不會接續現時的年度（推論，未實測）。

---
## 5. 之後由 AL schedule job 接手

createStaff 完成後，balance 是 0，日期全部 = 入職日。到下一個月 1 日的 AL job（`SCHEDULE_JOB_AL_SKH`）：

1. `filter()`：只處理上個月 15 號或之前入職的同工（`AlScheduledJobSkh.cs:32`）。
2. `grantLeave()`：派第一次 accrual。
3. `handleNewBalance()`：見到 `init_dt == next_init_dt`，計算 `init_dt`、`next_init_dt`、`forfeit_dt`、`next_forfeit_dt`。

詳細見 [../AL/02-annual-leave-schedule-job.md](../AL/02-annual-leave-schedule-job.md) <u>Section 3</u>、<u>Section 6</u>。
