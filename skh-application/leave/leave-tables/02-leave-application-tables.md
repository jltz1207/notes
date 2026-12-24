---
title: 請假申請相關的表
aliases:
  - HRM_LD_LEAVE_DETAIL
  - HRM_LDB_LEAVE_DETAIL_BREAKDOWN
  - HRM_LAF_LEAVE_APPR_FLOW
  - leave application tables
tags:
  - skh
  - hrmis2
  - hress
  - leave
  - db
created: 2026-11-12
related: ["[[00-leave-tables]]", "[[01-hrm-leave-balance]]"]
source: "Ticket #LOG/IT/046787"
---

# 請假申請相關的表

## TL;DR

- 一張請假申請 = `HRM_LD_LEAVE_DETAIL` 一行，其他表都用 `LD_SEQ_NUM` 掛在它下面：
  - `HRM_LDB_LEAVE_DETAIL_BREAKDOWN`：按扣哪一份年假分段（例如 LD 2189669 分兩段）
  - `HRM_LAF_LEAVE_APPR_FLOW`：每個批核步驟一行
  - `HRM_LAT_LEAVE_APP_TXN`：申請的交易紀錄
  - `HRM_LEAVE_ATTACHMENT`：附件
- `HRM_LEAVE_APPROVER` 不掛在申請上，是同工的預設批核人。
- 欄位意思來自 MVC-HR `HR.Core/Entity/*.cs` 的註解，狀態值來自 `HR.Core/Const/DataConst.cs`。

---
## 1. `HRM_LD_LEAVE_DETAIL`：請假申請

一行 = 一張請假申請（entity `LeaveDetail`）。

- **用途**：記錄**一張請假申請的基本資料**：誰、甚麼假、由幾時到幾時、多少小時，以及現在的狀態。其他請假相關的表都用 `LD_SEQ_NUM` 掛在它下面。
- **誰寫入**：同工在 HRESS 申請（`CreateLeaveApplication()`，`LeaveService.cs:719`），或 HR 在 mbx `applyLeave.aspx` 代申請（`createLeaveAppDetail()`，`LeaveBO.cs:852`）時 insert 一行。
- **之後怎樣變**：批核、拒絕、取消時只改這一行的 `LD_STATUS` 等欄位，不會新增一行。
- **注意**：這裏的天數 / 時數是整張申請的總數，不分扣哪一份年假；分段要看 `HRM_LDB_LEAVE_DETAIL_BREAKDOWN`（<u>Section 2</u>）。

| 欄位 | Key | Property | 意思 |
|---|---|---|---|
| `LD_SEQ_NUM` | PK | `Id` | primary key，即 LD 號碼（例如 2189669） |
| `LD_SPI_SEQ_NUM` | FK（`HRM_SPI_STAFF_PERSONAL_INFO`） | `StaffSeqNum` | 誰申請（→ `HRM_SPI_STAFF_PERSONAL_INFO`） |
| `LD_LT_SEQ_NUM` | FK（`HRM_LT_LEAVE_TYPE`） | `LeaveTypeSeqNum` | 甚麼假（→ `HRM_LT_LEAVE_TYPE`） |
| `LD_DT_APPLY` | — | `ApplyOn` | 申請日 |
| `LD_DT_START` | — | `LeaveOn` | 放假開始 |
| `LD_DT_END` | — | `LeaveUntil` | 放假結束 |
| `lv_hour` | — | `LeaveHour` | 請假時數（v2.0 用這欄） |
| `LD_LEAVE_DAY` | — | `LeaveDay` | 請假天數；註解：已由 `LeaveHour` 取代 |
| `LD_STATUS` | — | `Status` | 狀態（見下表） |
| `lvl1_appr` | FK（`HRM_SPI_STAFF_PERSONAL_INFO`） | `Level1ApprSeqNum` | 第一層批核人；`-1` = 沒有 |
| `lvl2_appr` | FK（`HRM_SPI_STAFF_PERSONAL_INFO`） | `Level2ApprSeqNum` | 第二層批核人；`-1` = 沒有 |
| `LD_HANDOVER` | — | `LeaveReason` | 原因及工作安排 |
| `LD_SUP_DOC` | — | `IsNeedSupportDoc` | 要不要證明文件（`T` / `F`） |
| `LD_SUP_DOC_SUBMITTED` | — | `HasSupportDocSubmitted` | 交了證明文件沒有 |
| `LD_IS_ADVLEAVE` | — | `IsAdvanceLeave` | 是否預支假期 |
| `LD_ADV_LEAVE_DAY` | — | `AdvanceLeaveDay` | 預支天數 |
| `LD_REJECT_CODE` | — | `RejectCode` | 拒絕原因代碼 |
| `LD_REJECT_REASON` | — | `RejectReason` | 拒絕原因 |
| `LD_SpecifiedDt` | — | `SpecifiedDt` | 指定日期（grant 特別假期時用） |

**`LD_STATUS`**（`DataConst.LeaveDetail.Status`）：

| 值 | 常數 | 意思 |
|---|---|---|
| 1 | `Approved` | 已批 |
| 2 | `Pending` | 等批 |
| 3 | `Closed` | 已結束 |
| 4 | `Cancel` | 已取消 |
| 5 | `Rejected` | 被拒 |
| 6 | `Forfeit` | forfeit |
| 7 | `CancelPending` | 取消中，等批 |
| 8 | `CancelProcessing` | 取消中，第一層已批 |

- mbx 計 AL 已用天數時用 `LD_STATUS in (1,7)`，即已批和取消等批的都算（`SqlDataProvider.cs` 的 leave balance 查詢）。

---
## 2. `HRM_LDB_LEAVE_DETAIL_BREAKDOWN`：申請的分段

### 2.1 欄位和分段

一行 = 一張申請的一段（entity `LeaveDetailBreakDown`）。

- **用途**：把一張申請按不同角度分段。最重要的是 `LDB_CAT = 100000000`（`Balance`）：按扣哪一份年假分段，批核時就按這些段扣 `bal` 或 `overflow_bal`。
- **誰寫入**：申請時一起寫入。HRESS 由 `GetBreakdownBalAL()`（`LeaveService.cs:2139`）計段；mbx 由 `insertLvApp()`（`SqlDataProvider.cs:2803`）寫入。
- **之後怎樣變**：申請狀態改變時，HRESS 把每一段的 `LDB_LD_STATUS` 改成和 `LD_STATUS` 一樣（`LeaveService.cs:1290-1293`）。
- **這張單的重點**：LD 2189669 第 1 段只得 2 天，所以舊那份年假剩下 1.75 天，在 2026-06-01 被 forfeit。

<br/>

> **和 `HRM_LD_LEAVE_DETAIL` 的分別**：`LD` 是整張申請，`LDB` 是這張申請拆開後的每一段，好像一張單據和它的明細。
>
> | | `HRM_LD_LEAVE_DETAIL` | `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` |
> |---|---|---|
> | 一行代表 | 一張請假申請 | 申請的一段 |
> | 一張申請有幾行 | 1 行 | 1 行或多行（`LDB_LD_SEQ_NUM` 指回 `LD`） |
> | 日期、天數 | 整張申請的總數 | 每一段自己的日期和天數 |
> | 特別的資料 | 原因、批核人（`lvl1_appr` / `lvl2_appr`）、狀態、證明文件、拒絕原因 | `LDB_REF_INIT_DATE`（這段扣哪一份年假）、`LDB_CAT`（哪一類分段） |
> | 用來做甚麼 | 顯示申請、批核流程 | 批核時決定扣 `bal` 還是 `overflow_bal` |
>
> 用 LD 2189669 對照（`LD` 那行是示意）：
>
> `HRM_LD_LEAVE_DETAIL`，1 行：
>
> | `LD_SEQ_NUM` | 開始 | 結束 | 天數 |
> |---|---|---|---|
> | 2189669 | 2026-05-28 | 2026-06-01 | 5 |
>
> `HRM_LDB_LEAVE_DETAIL_BREAKDOWN`（`LDB_CAT = 100000000`），2 行：
>
> | `LDB_LD_SEQ_NUM` | `LDB_REF_INIT_DATE` | `LDB_LEAVE_DAY` | 扣哪一格 |
> |---|---|---|---|
> | 2189669 | 2026-06-01 | 2 | `bal`（舊那份） |
> | 2189669 | 2027-06-01 | 3 | `overflow_bal`（下一份） |
>
> - **為甚麼要分兩個表**：一張申請可能**跨兩份年假**，`LD` 只有一行，記不了「哪幾天扣哪一份」，所以要在 `LDB` 分段。
> - **這張單的問題在 `LDB`**：`LD` 的 5 天沒錯，錯的是 `LDB` 的分段：第 1 段應該是 3.75 天，卻只有 2 天。
> - `LDB_CAT` 另有 `TakenFiscalYear`、`TakenCurrPeriod` 兩類分段，所以同一張申請在 `LDB` 可能有更多行；看扣哪一份年假，只看 `Balance` 那類。

<br/>

> **分段時先扣哪一份**：先用快到期那份（`bal`，ref = `forfeit_dt`），用完才扣下一份（`overflow_bal`）。HRESS `GetBreakdownBalAL()`（`LeaveService.cs:2139`）註解："Consume the current balance first"。
>
> | 申請日期 | 怎樣扣 |
> |---|---|
> | 整張在 `next_init_dt` 之前 | 全部扣 `bal` |
> | 跨 `next_init_dt` 或在寬限期內 | `bal` 夠就全扣 `bal`；不夠就先用完 `bal`，餘下扣 `overflow_bal` |
> | 跨 `forfeit_dt` | `IsRestrictForfeit = T`：`forfeit_dt` 前的日子扣 `bal`；`F`：先用完 `bal` 剩下的時數，餘下扣 `overflow_bal` |
>
> - LD 2189669 跨 `forfeit_dt`，應先扣 `bal` 3.75 天、再扣 `overflow_bal` 1.25 天；實際第一段只得 2 天，是換算時數時扣了日曆假期。
> - `IsRestrictForfeit` 是 `F`、日曆有假期，都是推論，未查證。

<br/>


| 欄位 | Key | Property | 意思 |
|---|---|---|---|
| `LDB_SEQ_NUM` | PK | `Id` | primary key |
| `LDB_LD_SEQ_NUM` | FK（`HRM_LD_LEAVE_DETAIL`） | `LeaveDetailSeqNum` | 屬於哪張申請（→ `HRM_LD_LEAVE_DETAIL`） |
| `LDB_SPI_SEQ_NUM` | FK（`HRM_SPI_STAFF_PERSONAL_INFO`） | `StaffSeqNum` | 同工（和 `LD_SPI_SEQ_NUM` 相同，重複存一份） |
| `LDB_LT_SEQ_NUM` | FK（`HRM_LT_LEAVE_TYPE`） | `LeaveTypeSeqNum` | leave type（和 `LD_LT_SEQ_NUM` 相同，重複存一份） |
| `LDB_START_DATE` | — | `LeaveOn` | 這一段的開始 |
| `LDB_END_DATE` | — | `LeaveUntil` | 這一段的結束 |
| `LDB_LEAVE_DAY` | — | `LeaveDay` | 這一段的天數 |
| `lv_hour` | — | `LeaveHour` | 這一段的時數 |
| `LDB_REF_INIT_DATE` | —（不是 key，靠日期對 balance） | `RefInitDate` | 這一段扣哪一份年假：= balance 的 `forfeit_dt` 或 `next_forfeit_dt` |
| `LDB_LD_STATUS` | — | `LeaveDetailStatus` | 申請的狀態（和 `LD_STATUS` 相同的值） |
| `LDB_CAT` | — | `Category` | 這一段是哪一類 breakdown（見下表） |

<br/>

---
📌 **`LDB_CAT`**（`DataConst.LeaveDetailBreakDown.Category`）：

| 值 | 常數 | 意思 |
|---|---|---|
| 100000000 | `Balance` | 按扣哪一份結餘分段；扣 `bal` / `overflow_bal` 用這類 |
| 100000001 | `TakenFiscalYear` | 按財政年度分段 |
| 100000002 | `TakenCurrPeriod` | 按同工的合約年度分段 |

- `TakenFiscalYear` / `TakenCurrPeriod` 的意思見 <u>Section 2.3</u>。

<br/>

> **怎樣分 `bal` / `overflow_bal`**：看 `LDB_REF_INIT_DATE`
>
> 批核時 HRESS `DeductLeaveBalance()`（`LeaveService.cs:4109-4123`）拿它和 `HRM_LEAVE_BALANCE` 比較：
>
> | `LDB_REF_INIT_DATE` | 扣哪一格 |
> |---|---|
> | = `forfeit_dt` | `bal` |
> | = `next_forfeit_dt` | `overflow_bal`；但 `cal_start_dt == forfeit_dt`（沒有 forfeit）時扣 `bal` |
> | 兩個都不等（null，或很舊、已 forfeit 的日期） | 不扣，照樣批核 |
>
> - 取消假期時 `RestoreLeaveBalance()`（`:4240-4244`）用同一套比較，把時數加回去。

<br/>


**例子：LD 2189669（2026-05-28 至 06-01，AL 5 天）的 `LDB_CAT = 100000000` 那兩段**

| 段 | `LDB_REF_INIT_DATE` | `LDB_LEAVE_DAY` | 扣哪一格（申請時） |
|---|---|---|---|
| 1 | 2026-06-01 | 2 | `bal`（當時的 `forfeit_dt`） |
| 2 | 2027-06-01 | 3 | `overflow_bal`（當時的 `next_forfeit_dt`） |

- 第 1 段只得 2 天，是 HRESS `GetBreakdownBalAL()` 計時數時扣了日曆假期（見 [../AL/03-annual-leave-forfeit.md](../AL/03-annual-leave-forfeit.md)）。



<br/>

> [!note] 推論，未查證
> - mbx `insertLvApp()`（`SqlDataProvider.cs:2803`）收兩個 list：`lvAppBalBreakdownList` 和 `lvAppDayBreakdownList`，看來分別對應 `Balance` 和 `Taken*` 兩類，未逐行看。
> - `TakenFiscalYear` / `TakenCurrPeriod` 怎樣切段來自 `GenBreakdownDayTaken()` 的 code；`HRM_LV_SYSTEM_ENV` 的實際日期（系統年度由哪天開始）未查。

<br/>

---
### 2.2 在 code 裏甚麼時候用到

> HRESS（`MVC-HR/HR.Service/LeaveService.cs`）：

| 時候 | Method | 對 LDB 做甚麼 |
|---|---|---|
| 申請 | `CreateLeaveApplication()` `:719` → `GetBreakdownBalAL()` `:2139` / `GenBreakdownDayTaken()` `:2473` | 計出分段：`Balance` 類決定扣哪一份結餘，`Taken*` 類按年度分段 |
| 申請時檢查結餘 | `GetPendingBreakdowns()` `:2827`、`CheckBalanceAL()` `:3026` | 加總 pending 中的 LDB 時數，避免同一份結餘被重複用 |
| 儲存申請 | `SaveLeaveAppInfo()` `:3728` | insert LDB |
| 批核 | `ApproveLeaveApp()` `:1227` → `DeductLeaveBalance()` `:4099`、`SaveLeaveApproveInfo()` `:3935` | 讀 `Balance` 類的分段，按 `LDB_REF_INIT_DATE` 扣 `bal` / `overflow_bal`，再更新 `LDB_LD_STATUS` |
| 拒絕 | `RejectLeaveApp()` `:1640`、`SaveLeaveRejectInfo()` `:4037` | 更新 `LDB_LD_STATUS` |
| 取消 | `CancelLeaveApplication()` `:1776` → `RestoreLeaveBalance()` `:4218`、`SaveLeaveCancelInfo()` `:3851` | 按 `LDB_REF_INIT_DATE` 把時數加回去，再更新狀態 |
| 顯示結餘 | `HRss.Web/.../LeaveBalanceViewModel.cs:105` | 用已批核的 LDB 計今年已放多少 |

<br/>

> mbx（`MsgBox.HR/data/SqlDataProvider.cs`）：

| 時候 | Method | 對 LDB 做甚麼 |
|---|---|---|
| 申請 | `insertLvApp()` `:2803` | insert LDB（兩個 list：balance 和 day） |
| 計 pending 中的假 | `getLvBreakdownPendingLv()` `:3719`、`getLvBreakdownPendingSickLv()` `:3744` | 加總狀態 2（Pending）、8（CancelProcessing）的 `LV_HOUR` |
| 改狀態 | `updateLvAppBreakdown()` `:3154` | 更新 `LDB_LD_STATUS` |
| 查看 / 查詢 | `getLvAppBreakdown()` `:1006`、`getLvBal()` `:1551`、`getLeaveDetailBreakdown()` `:24807` | 讀一張申請的分段、結餘總數、某段日期內的分段 |

- **申請**：計出分段，寫入 LDB；pending 中的分段也用來預留結餘。
- **批核**：每段的 `LDB_REF_INIT_DATE` 決定扣 `bal` 還是 `overflow_bal`。
- **拒絕 / 取消**：改狀態；取消時把時數加回去。
- 以上只是把 code 裏的引用對到所在 method，沒有逐個 method 細看。

---
### 2.3 `TakenFiscalYear` / `TakenCurrPeriod`

- 可以想成同一張假用**兩本不同的年曆**各記一次帳。
- 兩類都由 HRESS `GenBreakdownDayTaken()`（`LeaveService.cs:2473`）產生，只用來**統計**，**不會扣結餘**。

**(a) 兩本年曆**

| 類 | 年度由哪天開始 | 誰的 |
|---|---|---|
| `TakenFiscalYear` | 由 `HRM_LV_SYSTEM_ENV.LV_CUR_INIT_DATE` 到 `LV_NEXT_INIT_DATE` | 全公司同一個年度 |
| `TakenCurrPeriod` | **AL**：balance 的 由 `init_dt` 到 `next_init_dt`；<br/> **其他假**：由 `init_dt` 到 `init_dt` + 1 年 | 每個同工各自不同 |

- 每張申請會有一組 `TakenFiscalYear` 分段和一組 `TakenCurrPeriod` 分段。

<br/>

**(b) 怎樣記**

- 申請落在哪個年度，就記在那個年度；跨了年度開始日，就切成兩段，每段記在自己的年度。
- `LDB_REF_INIT_DATE` = 這段屬於哪個年度，用該年度的開始日表示。

<br/>

**(c) 例子（日期是示意，未查 SKH 實際設定）**

假設:
1. 系統年度由 4 月 1 日開始
2. 同工的年度由 6 月 1 日開始
3. 同工申請 **2026-03-30 至 04-02（4 天）**：

| 類 | 年度開始日 | 有沒有跨過 | 分段 |
|---|---|---|---|
| `TakenFiscalYear` | 2026-04-01 | 有跨 | 03-30 至 03-31（2 天，ref = 2025-04-01）+ 04-01 至 04-02（2 天，ref = 2026-04-01） |
| `TakenCurrPeriod` | 2025-06-01（下一個 2026-06-01） | 沒有跨 | 一段 4 天，ref = 2025-06-01 |

- 這張申請在 LDB 有 3 行 `Taken*`，再加上 `Balance` 類的分段。

<br/>

**(d) 有甚麼用**

要問「某個年度放了多少假」，把那個年度的分段加起來就可以，不用逐張申請計日子：

- 「今個系統年度放了多少」→ 加總 `TakenFiscalYear`、ref = `LV_CUR_INIT_DATE` 的分段。HRESS 顯示結餘頁就是這樣計（`LeaveBalanceViewModel.cs:105`）。
- 「同工自己這個假期年度放了多少」→ 加總 `TakenCurrPeriod`、ref = `init_dt` 的分段。

<br/>

**(e) 和 `Balance` 類的分別**

| 類 | 回答的問題 | ref 是 |
|---|---|---|
| `Balance` | 這段扣哪一份年假（`bal` / `overflow_bal`） | `forfeit_dt` / `next_forfeit_dt` |
| `Taken*` | 這段算是哪個年度放的 | 年度開始日（init date） |

- `Taken*` 不扣結餘，所以和 LD 2189669 的 1.75 天 forfeit 無關。
- 詳細分情況（Case A–F）見 [../HRESS/apply-leave.md](../HRESS/apply-leave.md) <u>Section 3.2</u>。

---
## 3. `HRM_LAF_LEAVE_APPR_FLOW`：批核步驟

一行 = 一張申請的一個批核步驟（entity `LeaveApprovalFlow`）。

- **用途**：記錄一張申請的批核過程：每一層由誰交給誰、甚麼時候送出、批了沒有、批核人的意見。
- **怎樣用**：批核人在 HRESS `ApproveLeaveApp()` 或 mbx `approveLeave.aspx` 處理的，就是自己是 `TO_SPI_SEQ_NUM` 的那一行（mbx 用 `lafSeqNum` 找）。
- **和 `LD` 的分別**：`LD_STATUS` 是整張申請的狀態；`LAF_STATUS` 是某一層批核步驟的狀態。

| 欄位 | Key | Property | 意思 |
|---|---|---|---|
| `LAF_SEQ_NUM` | PK | `Id` | primary key（mbx 批核頁的 `lafSeqNum`） |
| `LAF_LD_SEQ_NUM` | FK（`HRM_LD_LEAVE_DETAIL`） | `LeaveDetailSeqNum` | 屬於哪張申請 |
| `LAF_APPR_LEV` | — | `ApprovalLevel` | 第幾層批核 |
| `FROM_SPI_SEQ_NUM` | FK（`HRM_SPI_STAFF_PERSONAL_INFO`） | `FromStaffId` | 由誰交來批 |
| `TO_SPI_SEQ_NUM` | FK（`HRM_SPI_STAFF_PERSONAL_INFO`） | `ToStaffId` | 交給誰批；`-1` = 沒有下一個批核人 |
| `LAF_DT_SEND` | — | `SubmitOn` | 送出時間 |
| `LAF_DT_APPR` | — | `ApproveOn` | 批核時間 |
| `LAF_ACTION` | — | `Action` | 1 = Approve、2 = Reject、3 = Reference（註解：no use） |
| `LAF_STATUS` | — | `Status` | 狀態（見下表） |
| `LAF_NEXT_APPR` | — | `IsDirectApproval` | 是否直接批（`T` / `F`） |
| `LAF_COMMENT` | — | `Comment` | 批核人意見 |

**`LAF_STATUS`**（`DataConst.LeaveApprovalFlow.Status`）：

| 值 | 常數 |
|---|---|
| 0 | `New` |
| 1 | `Pending` |
| 2 | `Approved` |
| 3 | `Canceled` / `Rejected`（兩個常數都是 3） |
| 4 | `Skipped` |
| 5 | `Hold` |

- 一張有兩層批核的申請，通常會有兩行：第一層批完，再產生第二層那一行（推論，未查證）。

---
## 4. `HRM_LAT_LEAVE_APP_TXN`：申請的交易紀錄

一行 = 申請的一筆交易紀錄（entity `LeaveDetailTxn`）。

- **用途**：記錄已批核的請假，例如給糧單計算時用（有 `LAT_PAY_RATIO`、`LAT_SICK2`）。
- **甚麼時候寫**：只在**批核後**才寫（`LeaveService.cs:1295` 註解："create leaveAppTxn only after approval"）。mbx 經 `insertLvAppTxn()`（`SqlDataProvider.cs:3421`）寫入。
- **一張申請有幾行**：
  - SL Cat I：每一段 `Balance` breakdown 一行，用 `LAT_SICK2` 分 Cat I / Cat II（`LeaveService.cs:1297-1315`）。
  - 其他假期：整張申請一行，日期和天數直接抄 `LD`（`:1317-1330`）。

| 欄位 | Key | Property | 意思 |
|---|---|---|---|
| `LAT_SEQ_NUM` | PK | `Id` | primary key |
| `LAT_LD_SEQ_NUM` | FK（`HRM_LD_LEAVE_DETAIL`） | `LeaveDetailSeqNum` | 屬於哪張申請 |
| `LAT_LT_SEQ_NUM` | FK（`HRM_LT_LEAVE_TYPE`） | `LeaveTypeSeqNum` | leave type |
| `LAT_DT_START` | — | `LeaveOn` | 開始 |
| `LAT_DT_END` | — | `LeaveUntil` | 結束 |
| `LAT_LEAVE_DAY` | — | `LeaveDay` | 天數 |
| `lv_hour` | — | `LeaveHour` | 時數 |
| `LAT_PAY_RATIO_INUSE` | — | `IsUsePayRatio` | 是否按比例支薪 |
| `LAT_PAY_RATIO` | — | `PayRatio` | 支薪比例 |
| `LAT_SICK2` | — | `IsSick2` | 是否 SL Cat II |

> [!note] 和 `HRM_LBT_LEAVE_BAL_TXN` 的分別
> `LBT` 記結餘變動（派假、扣假、forfeit），沒有 `LD_SEQ_NUM`；`LAT` 記已批核的申請，有 `LAT_LD_SEQ_NUM`，可以直接對到申請。用來給糧單計算是推論，未查證。

---
## 5. `HRM_LEAVE_ATTACHMENT`：附件

一行 = 一個附件（entity `LeaveAttachment`）。

- **用途**：存請假申請的證明文件，例如醫生紙。檔案內容直接存在 DB 的 `DATA` 欄（`varbinary(max)`），不是存檔案路徑。
- **和 `LD` 的關係**：一張申請可以有多個附件，用 `LD_SEQ_NUM` 連回申請。`LD_SUP_DOC` 決定要不要證明文件，`LD_SUP_DOC_SUBMITTED` 記錄交了沒有。
- `HRM_LD_LEAVE_DETAIL` 另有 `LD_ATTACHMENT` 欄位（`Attachment`，`nvarchar(254)`）；mbx `applyLeave.aspx.cs:384` 用 `SaveLeaveFile()` 存附件。兩者和這個表的關係未查（推論：舊做法存檔名，HRESS 用這個表存內容）。

| 欄位 | Key | Property | 意思 |
|---|---|---|---|
| `ID` | PK | `Id` | primary key |
| `LD_SEQ_NUM` | FK（`HRM_LD_LEAVE_DETAIL`） | `LeaveAppId` | 屬於哪張申請 |
| `FILENAME` | — | `Filename` | 檔名 |
| `CONTENT_TYPE` | — | `ContentType` | 檔案類型 |
| `DATA` | — | `Data` | 檔案內容（`varbinary(max)`），直接存在 DB |

- HRESS 經 `AddLeaveAttachment()`（`LeaveService.cs:120`）寫入。

---
## 6. `HRM_LEAVE_APPROVER`：預設批核人

一行 = 同工的一個預設批核人（entity `LeaveApprover`）。

- **用途**：設定每個同工請假時由誰批：第幾層（`appr_level`）、同一層有多個人時的次序（`appr_priority`）。
- **和其他表的分別**：它是設定，不屬於任何一張申請。申請時的實際批核人記在 `LD` 的 `lvl1_appr` / `lvl2_appr` 和 `LAF`。
- HRESS 的設定入口：`GetLeaveApprSetting()`、`AddLeaveApprSetting()`、`UpdateLeaveApprSetting()`（`LeaveService.cs:237-263`），是否寫入這個表未查。

| 欄位 | Key | Property | 意思 |
|---|---|---|---|
| `sys_id` | PK | `Id` | primary key |
| `spi_seq_num` | FK（`HRM_SPI_STAFF_PERSONAL_INFO`） | `StaffSeqNum` | 同工 |
| `appr_spi_seq_num` | FK（`HRM_SPI_STAFF_PERSONAL_INFO`） | `ApproverSeqNum` | 批核人 |
| `appr_level` | — | `Level` | 第幾層 |
| `appr_priority` | — | `Priority` | 優先次序 |

- 申請時應該是用它填 `LD` 的 `lvl1_appr` / `lvl2_appr`，再產生 `LAF`（推論，未查證）。
