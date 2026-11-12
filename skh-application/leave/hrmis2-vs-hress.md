---
title: HRMIS2（MsgBox）和 HRESS 的分工（Leave）
aliases:
  - HRMIS2 vs HRESS
  - mbx vs HRESS
  - leave 分工
tags:
  - skh
  - hrmis2
  - hress
  - leave
created: 2026-11-12
related:
  - "[[hrm-leave-balance]]"
  - "[[annual-leave-init-date]]"
  - "[[annual-leave-schedule-job]]"
---

# HRMIS2（MsgBox）和 HRESS 的分工（Leave）

## TL;DR

- **只有 HRMIS2（mbx）做的**：建立同工、建立 leave balance、設定 leave type / policy，以及每月的 schedule job（accrual、forfeit、計算 init date）。
- **兩邊都做的**：申請、breakdown、批核請假。兩邊寫的是同一個 DB 的同一批表。
- **主要在 HRESS（MVC-HR）做的**：同工自助申請、批核、取消；grant 特別假期；月結 balance。
- 同工通常在 HRESS 請假，所以查 leave breakdown 要先看 MVC-HR。

---

## 1. 系統

| 系統 | Repo | Leave 相關的位置 |
|---|---|---|
| HRMIS2 / MsgBox（mbx） | `C:\Repos\mbx` | `wcFramework/HR/`（頁面）、`MsgBox.HR/`（BO、DB、schedule job） |
| HRESS（MVC-HR） | `C:\Users\jthlee\Documents\Jason-codespace\work\MVC-HR` | `HRss.Web`（同工自助）、`HRMIS.Web`（HR 後台，例如月結）、`HR.Service/LeaveService.cs` |

---

## 2. 分工流程

用 staff no. 004916（入職 2007-06-11）做例子：

```mermaid
flowchart TB
    subgraph MBX["HRMIS2 / MsgBox（mbx）"]
        A1["createStaff：建立同工"]
        A2["createStaffLeaveBalance()：每種假期 insert 一行，日期全部 = 2007-06-11"]
        A3["AL schedule job 第一次跑：handleNewBalance() 計 init_dt = 2007-06-01"]
        A4["AL schedule job 每月 1 日：accrual、到 forfeit_dt 時 forfeit 和換年"]
        A5["applyLeave.aspx / approveLeave.aspx"]
        A1 --> A2 --> A3 --> A4
    end

    subgraph DB["同一個 DB"]
        T1["HRM_LEAVE_BALANCE"]
        T2["HRM_LBT_LEAVE_BAL_TXN"]
        T3["HRM_LD_LEAVE_DETAIL + HRM_LDB_LEAVE_DETAIL_BREAKDOWN"]
    end

    subgraph HRESS["HRESS（MVC-HR）"]
        B1["ApplyLeave：申請 + 計 breakdown"]
        B2["ApproveLeaveApp：批核，按 breakdown 扣 bal / overflow_bal"]
        B3["CancelLeaveAjax：取消，加回結餘"]
        B1 --> B2
    end

    A2 -- "insert" --> T1
    A4 -- "update 結餘和日期" --> T1
    A4 -- "insert accrual / forfeit" --> T2
    A5 -- "申請、批核" --> T3
    T1 -- "讀 init_dt、forfeit_dt、bal" --> B1
    B1 -- "insert" --> T3
    B2 -- "update" --> T1
    B2 -- "insert 請假 txn" --> T2
    B3 -- "update" --> T1
```

- 左邊：只有 mbx 會建立 balance 和計算日期。HRESS 只讀這些值（例如 `init_dt` 2025-06-01、`forfeit_dt` 2027-06-01）。
- 兩邊都可以申請和批核，寫的是同一批 `HRM_LD_*` / `HRM_LDB_*` 表。
- LD 2189669 的 breakdown（2026-05-28 至 06-01）是 HRESS 的 `GetBreakdownBalAL()` 計的。

---

## 3. 逐項對照

| 功能 | HRMIS2（mbx） | HRESS（MVC-HR） |
|---|---|---|
| 建立同工 | `wcFramework/HR/Personnel/createStaff.aspx.cs` | 沒有 |
| 建立 leave balance | `createStaffLeaveBalance()`（`createStaff.aspx.cs:1698`），日期全部 = 入職日 | 只有後備 `createLvBal()`（`LeaveService.cs:457`），grant / forfeit 時找不到 balance 才用 |
| 改入職日、重設日期 | `viewStaffProfile.aspx.cs:2479` → `updateStaffLeaveBalance()`（`SqlDataProvider.cs:16689`） | 沒有 |
| leave type / policy 設定 | `wcFramework/HR/Leave/newLeaveType.aspx`、`editLeavePolicy.aspx` 等 | 只讀：`getLvPolicy()`（`LeaveService.cs:271`） |
| 每月 accrual、forfeit、計 init date | `executeScheduleJob.aspx.cs`：`SCHEDULE_JOB_AL_SKH`（`:55`）、`SCHEDULE_JOB_SL_SKH`（`:75`） | 沒有 |
| 申請 | `wcFramework/HR/Personnel/applyLeave.aspx` → `LeaveBO.createLeaveAppDetail()`（`LeaveBO.cs:852`） | `HomeController.ApplyLeave()`（`HRss.Web`，`:849`）→ `LeaveService.CreateLeaveApplication()`（`:719`） |
| breakdown | `SqlDataProvider.insertLvApp()`（`:2803`，insert `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` 在 `:2825`） | `GetBreakdownBalAL()`（`LeaveService.cs:2139`） |
| 批核 | `wcFramework/HR/Personnel/approveLeave.aspx` → `LeaveBO.approveLeaveApp()`（`LeaveBO.cs:3162`） | `ApproveLeaveApp()`（`:3146`）、`ApproveLeaveAppBatch()`（`:3246`）→ `ProcessLeaveApplication()`（`LeaveService.cs:1207`）→ `DeductLeaveBalance()`（`:4099`） |
| 取消 | `LeaveBO.approveCancelLvApp()`（`LeaveBO.cs:3152`） | `CancelLeaveAjax()`（`:939`）→ `CancelLeaveApplication()`（`LeaveService.cs:1776`）→ `RestoreLeaveBalance()`（`:4218`） |
| grant 特別假期 | 未查 | `grantDaysAuto()`（`LeaveService.cs:485`） |
| 月結 balance | 未查 | `HRMIS.Web` `LeaveController.CalMonthEndBalance()`（`:119`）、`ApplyMonthEndCalculation()`（`:205`） |

> [!note] 推論，未查證
> - mbx 的 `applyLeave.aspx` 要有 control point `hr_leaveApplyLv` 才可以用（`applyLeave.aspx.cs:45`），所以應該是 HR 代同工申請，同工自己則用 HRESS。
> - mbx 和 HRESS 的 breakdown 是兩套不同的程式，計法未逐行比較，結果可能不一樣。
> - mbx 有沒有 grant 特別假期、月結的功能，未查。
