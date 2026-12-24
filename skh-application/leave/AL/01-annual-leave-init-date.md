---
title: AL init date 怎樣計算
aliases:
  - AL init date
  - 年假 init date
tags:
  - skh
  - hrmis2
  - hress
  - annual-leave
created: 2026-11-12
related: ["[[03-annual-leave-forfeit]]", "[[02-annual-leave-schedule-job]]"]
source: "Ticket #LOG/IT/046787"
---

# AL init date 怎樣計算

## TL;DR

- init date 是按入職日計的，但不是用入職當天，而是取入職月份的 1 號。
- 如果入職日在當月的分界日之後，就從下個月 1 號起計。

---
## 1. 計算邏輯（mbx 排程，即每月跑的 AL job）

### 1.1 Overview 
`init_dt` 會被寫兩次，兩次的值不一樣：

| 時間點 | 誰寫 | `init_dt` 的值（以入職 2007-06-11 為例） |
|---|---|---|
| ① 新增同工 | `createStaff.aspx.cs` → `createStaffLeaveBalance()` | **2007-06-11**（直接用 `appointmentDate`，不取 1 號） |
| ② 之後第一次跑 AL 排程 | `LeaveScheduledJob.cs` → `handleNewBalance()` | **2007-06-01**（跟 15 比較後取月初） |

- **① createStaff**：只是把入職日原封不動放進所有日期，`init_dt` = `next_init_dt` = `forfeit_dt` = 2007-06-11（`createStaff.aspx.cs:1753-1757`）。這只是「待計算」的狀態，不是最終值。
- **② AL 排程**：見到 `init_dt == next_init_dt`（兩個都是 2007-06-11），就知道這是新的 balance。之後才跟 15 比較，把 `init_dt` 改成 2007-06-01，再推出其他三個日期。

> [!note] 推論，未查證
> - 兩步之間有一段空檔：同工剛建立、排程還沒跑時，`init_dt` 仍然是入職當日。如果這時候在 HRESS 請假，breakdown 會用未計算的日期。
> - 這個同工的 balance 是 `PGR` 在 2007-06-29 從舊系統搬過來的，不是經 `createStaff` 建立的。所以「先寫入職日、再由排程改成 06-01」對他來說，只是從結果推論。

<br/>

---
### 1.2 逐步流程與程式碼

新同工的年假日期在 `MsgBox.HR/Sys/bo/LeaveScheduledJob.cs:189` 的 `handleNewBalance()` 設定。`SqlDataProvider.cs:23734` 有一份相同的寫法。步驟如下：

1. **新增同工時**（`createStaff.aspx.cs`）-> <u>insert `HRM_LEAVE_BALANCE`，日期全部 = 入職日</u>
   - 第一次 Save：`createStaffLeaveBalance()`（`:1698`）為每種 leave type 各 insert 一行，`bal` = 0。
   - AL 那一行的 `cal_start_dt`、`init_dt`、`next_init_dt`、`forfeit_dt`、`next_forfeit_dt` 全部 = 入職日（例如 2007-06-11）。這只是「待計算」的狀態，由第 2 步計出真正的值。
   - 再 Save 或修改入職日：`updateStaffLeaveBalance()`（`SqlDataProvider.cs:16689`）把日期重設成入職日，下一次排程會重新計算。

<br/>

   > **詳細流程、程式碼和 SQL** 見 [create-staff-leave.md](../HRMIS2/create-staff-leave.md)：
   >
   > - <u>Section 2</u>：Save Staff Profile 時走 `create` / `update` 哪一條路
   > - <u>Section 3</u>：`createStaffLeaveBalance()`、`initLeaveBalanceTb()` 和每行的初始值
   > - <u>Section 4</u>：`updateStaffLeaveBalance()` 怎樣重設日期、甚麼時候會被呼叫

---
2. **之後排程第一次跑**：AL 排程的 `handleNewBalance()` 重新計算四個日期 -> <u>改 `HRM_LEAVE_BALANCE` 的四個日期欄位</u>
   - **只計一次**：只有 `init_dt == next_init_dt`**（日期剛被設成入職日，通常是第一次行 AL schedule job 的 record）時才計算**；計算後兩者相差 1 年，之後每月都跳過。
   - **條件**：policy 有 forfeit（`foreit == "T"`）；沒有的話見第 4 步。

   | 日期 | 計法 | 這個同工（入職 2007-06-11） |
   |---|---|---|
   | `init_dt` | 入職日的「日」≤ 15 → 當月 1 號；> 15 → 下個月 1 號（`HR_LV_NEWJOIN_SPLIT`，假設是 15） | 2007-06-01 |
   | `next_init_dt` | `init_dt` + 1 年 | 2008-06-01 |
   | `forfeit_dt` | `next_init_dt` + `forfeitPeriod` 個月 | 2008-08-01（當時 `forfeitPeriod` = 2） |
   | `next_forfeit_dt` | `forfeit_dt` + 1 年 | 2009-08-01 |

<br/>

   > **詳細解釋、例子和程式碼**見 [02-annual-leave-schedule-job.md](02-annual-leave-schedule-job.md)：
   >
   > - <u>Section 3</u>：`handleNewBalance()` 在排程中的位置
   > - <u>Section 6</u>：怎樣認出要計算、甚麼時候 `init_dt == next_init_dt`
   > - <u>Section 6.1</u> (a)–(d)：逐個日期解釋、時間線、`next_forfeit_dt` 的用途、為甚麼叫 overflow
   > - <u>Section 6.2</u>：`handleNewBalance()` 完整程式碼

3. **之後每年**：到了 `forfeit_dt`，`AlScheduledJobSkh.cs:130-133` 把四個日期全部加 1 年。

   ```csharp
   updatingBalance.annualLeaveInitDate = updatingBalance.annualLeaveNextInitDate;
   updatingBalance.annualLeaveNextInitDate = updatingBalance.annualLeaveNextInitDate.AddYears(1);
   updatingBalance.annualLeaveForfeitDate = updatingBalance.annualLeaveNextForfeitDate;
   updatingBalance.annualLeaveNextForfeitDate = updatingBalance.annualLeaveNextForfeitDate.AddYears(1);
   ```

4. **policy 沒有 forfeit 時**：四個日期都等於入職日（見 [02-annual-leave-schedule-job.md](02-annual-leave-schedule-job.md) <u>Section 6.4</u>）。

> [!note] 推論，未查證
> `HR_LV_NEWJOIN_SPLIT` 是系統參數（`LeaveEnvSettingBO.cs:81`），實際值未查。每月派 accrual 的 filter 寫死了「上個月 15 號或之前入職」（`AlScheduledJobSkh.cs:32`），所以這個參數很可能也是 15，但這只是推論。

---
## 2. 套用到這個同工

| 項目 | 計算 | 結果 |
|---|---|---|
| 入職日（`cal_start_dt`） | — | 2007-06-11 |
| 第一個 init date | 11 號不大於 split day（假設是 15） | **2007-06-01** |
| 第一個 next init date | + 1 年 | 2008-06-01 |
| 第一個 forfeit date | 2008-06-01 + `forfeitPeriod` | 2008-08-01（HR 截圖）→ 當時 `forfeitPeriod` 應該是 2 個月 |
| 現時 | `init_dt` 2025-06-01，`forfeit_dt` 2027-06-01（`Bal` sheet） | 2026-06-01 + 12 個月，所以現在 `forfeitPeriod` 是 12 個月 |

所以這個同工每年 6 月 1 日的分界，是由入職月份（6 月）來的。

歷年 forfeit 日期由 08-01 改成 06-01，改的其實是 forfeit date，init date 一直都是 06-01。原因應該是 policy 的 `forfeitPeriod` 由 2 個月改成 12 個月。這是推論，2011 年轉制時日期怎樣調整，未查到。

---
## 3. HRESS（MVC-HR）的情況

- **HRESS 只有一處寫 init date**：`HR.Service/LeaveService.cs:457` 的 `createLvBal()`。
  - 寫法是 `InitDate = joinDt.AddYears(已做滿年數)`，即入職週年的**當日**，不會取 1 號。
- **這個 function 平時不會被用到**：它只在 `grantDaysAuto()` 的 grant / forfeit 流程中，同工完全沒有 balance 紀錄時才會被呼叫（`:532-534`）。一般 AL 用的是 mbx 排程設定的日期。
- **兩邊規則不一致**：如果真的經 HRESS 建立 AL balance，init date 會變成例如 06-11，和 mbx 的 06-01 不同。這可能是另一個潛在問題，但和這張單無關。

---
### 3.1 為甚麼 HRESS 只有一處寫 init date

建立同工和 leave balance 都由 MsgBox（mbx）負責，HRESS 只用已存在的 balance。

- **MsgBox（mbx）**：建立同工時先把日期設成入職日（見 <u>Section 1</u> 第 1 步），再由 AL 排程的 `handleNewBalance()` 計算出「月初」的 init date。
- **HRESS（MVC-HR）**：
  - 整個 MVC-HR 沒有建立同工的功能。`HRMIS.Web` 也只有 Leave、Payroll、Report、Settings、Taxation 等 controller。
  - 對 `HRM_LEAVE_BALANCE` 只有一處 `Add`，就是 `createLvBal()`（`LeaveService.cs:466`），是 grant / forfeit 時找不到 balance 的後備做法。
  - 其他地方都只是 `Update` balance 的數值（`LeaveService.cs:3805`、`3869`、`3950`、`4994`），不會改 init date。

所以 HRESS 只沿用 MsgBox 設定的日期，只有 `createLvBal()` 這個很少會用到的後備會寫 init date。
