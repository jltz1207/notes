---
title: Projected AL（HRESS + HR.API）
aliases:
  - Projected AL
  - leaveCalculation
  - GetProjectedAL
tags:
  - skh
  - hress
  - hr-api
  - annual-leave
created: 2026-11-19
related: ["[[skh-application/leave/HR-API/01-overview]]", "[[02-grant-al-job]]", "[[apply-leave]]"]
---

# Projected AL（HRESS + HR.API）

## TL;DR

- Projected AL = 「假設同工在某一日最後工作，到時會有幾多日 AL」。HR 在 HRESS 的 `ShowLeave` 頁輸入 last working date，HRESS 轉呼叫 `HR.API` 的 `leaveCalculation`。
- HR.API 用同一套排程計算（`API_JOB_TYPE_PROJECTE_AL`），由同工的 `cal_start_dt` 開始逐月模擬派假到 last working date，最後一段不足月按日 pro-rata，**只計算，不寫 DB、不改排程狀態**。
- HRESS 顯示 `staff[0].totalBalance`（= `(bal + overflow_bal) / 24`），四捨五入到 2 位小數。
- 舊版 HRESS 呼叫 HRMIS 的 `GetProjectedALDays`（回 XML），這次改為呼叫 HR.API（回 JSON），URL 由 module setting `HR_PROJECTED_AL_API` 設定。

---
## 1. HRESS 端

### 1.1 畫面（`HRss.Web/Views/Home/ShowLeave.cshtml`）

- Projected AL 區塊原本被 `@* ... *@` 註解掉（`HRESS: hide projected AL`），這次 revert（`def175f0`）後重新顯示，V25 接上新 API。
- 只在 `TempData["Self"] != "Y"` 時顯示，即 HR 看別人的資料才有；同工看自己的不會出現。
- 按 `#btnProjectedALSuggest`：
  - 「一年內」「不可早於今天」兩個檢查已註解掉，任何日期都可以送出
  - 同工已有 `LastWorkingDay`，而輸入日期比它晚 → 改用 `LastWorkingDay`
  - POST `Home/GetProjectedAL`：`staffIDString = ProfileVM.StaffId`、`lastWorkingDate`、`joinedDate = Profile.DateJoin`（V35），附 anti-forgery token
  - 等待時顯示轉圈（V38），成功後顯示 `jsonObj.staff[0].totalBalance`
- form 改成 `onsubmit="return false;"`，按鈕 `preventDefault()`，避免整頁 submit。

---
### 1.2 Controller（`HRss.Web/Controllers/HomeController.cs` `GetProjectedAL()`）

- 參數由 `(spi_seq_num, calDate)` 改為 `(staffIDString, lastWorkingDate, joinedDate)`；移除 `[AllowAnonymous]`，保留 `[ValidateAntiForgeryToken]`。
- URL 範本讀 module setting `HR_PROJECTED_AL_API`，取代 `{staffIDString}`、`{lastWorkingDate}`、`{joinedDate}`、`{apiKey}`；範本沒有 `joinedDate=` / `lastWorkingDate=` 就用 `EnsureQueryParam()` 補上（V50）。
- 直接把 HR.API 的 JSON 字串回傳給前端；出錯時 HTTP 500 加 `{ message }`。
- module setting 為空 → 回 `{"error": "Configuration error: API URL is missing."}`。

---
### 1.3 其他 HRESS 改動：`LeaveBalanceViewModel`（V46）

`HRss.Web/Model/Home/Shared/LeaveBalanceViewModel.cs:155-162`：用 `init_dt` 的月 / 日配今年 / 明年組日期時，若 `init_dt` 是 02-29、而今年不是閏年，`new DateTime()` 會出「unrepresentable date」exception。改為 `Math.Min(day, DaysInMonth)`，02-29 在平年變 02-28。

---
## 2. HR.API 端的分別

和排程（[02-grant-al-job.md](02-grant-al-job.md)）比較，`API_JOB_TYPE_PROJECTE_AL` 不同的地方：

| 項目 | 排程 `SCHEDULE_JOB_AL_SKH` | Projected AL |
|---|---|---|
| `NextExecDate > 輸入日` | 不跑 | 不受影響（`ExecuteScheduleJob.cs:64-65`） |
| 排程狀態 | Processing → Waiting / Failed | 不改 |
| 起點 | `HRM_SC_SCHEDULE_CONTROL.NextExecDate` | 該同工的 `cal_start_dt`（`getCalStartDateByStaffId()`） |
| 前進 | 依 `ExecType`（日 / 月 / 年） | 每月一次，日 = `joinedDate.Day`（沒有就用 `cal_start_dt.Day`），月底縮水 |
| 撈人 | 全部（或 `HR_LEAVE_TESTING_STAFFID`） | 只有 `staffIDString` |
| `filter()` | 有 | 不做，每個模擬日都計算 |
| 餘額 | 每日從 DB 讀 | 用上一個模擬月算完的餘額接力（`lastMonthBalances`） |
| 寫 DB | 每日 commit | 不寫 |
| 不足月 | 排程日不是到期日就跳過 | 一定要算（離職日不是派假日） |

> [!note] 推論，未查證
> `ExecuteScheduleJob` 對 projected AL 也先讀 `SCHEDULE_JOB_AL_SKH` 的紀錄，找不到就回「Cannot find scheduled job record for SKH」，所以 projected AL 依賴排程紀錄存在。

---
## 3. 計算流程

```mermaid
flowchart LR
    A["cal_start_dt 2026-03-29"] -->|"足月: initEntitleDays / 12"| B["2026-04-29"]
    B -->|"足月: initEntitleDays / 12"| C["2026-05-29 超過 lastWorkingDate"]
    B -->|"改為補算終點"| D["2026-05-15 lastWorkingDate"]
    D -->|"不足月: 年假 / 365 × 17 日"| E["txn remark: Termination: 2026-04-29 to 2026-05-15 (17 Days)"]
```

- 示意，未實測：`cal_start_dt = 2026-03-29`、入職日是 29 號、`lastWorkingDate = 2026-05-15`。
- 每個模擬日都經過 `LeaveScheduledJobService.execute()`；超過終點的那一個月不算，改為補算終點那天（`ScheduledJobService.cs:277-280`）。
- 最後一段走 pro-rata，`periodEnd = lastWorkingDate`（含當日），remark 寫 `Termination:` 而不是 `Pro-Rata:`（`RemarkForProjectedTermination()`）。

---
### 3.1 起點（`ResolveProjectedCalcStartDate()`，`ScheduledJobService.cs:308-322`）

- `cal_start_dt <= lastWorkingDate` → 由 `cal_start_dt` 開始。
- `cal_start_dt` 已推到下期（例如 04-29），而 `lastWorkingDate`（例如 03-30）在上一個派假日（03-29）之後 → 直接由 `lastWorkingDate` 開始，只結算尾段；`HandleJobChangeProRata()` 的 `grantAlreadyDoneThisCycle` 讓 `periodStart = lastWorkingDate`，不重複計入已派的 03-29（`AlScheduledJobSkhService.cs:387-394`）。

---
### 3.2 最後工作日的特殊情況

| 情況 | 處理 | 位置 |
|---|---|---|
| last working date = 入職日（例如 08-15） | 顯示 08-15 的 txn | `ShouldSkipGrantOnJoinDate()`，`LeaveScheduledJobService.cs:1082-1092`（V63） |
| last working date 在入職日之後（08-17、09-15） | 模擬經過 08-15 時不出 08-15 txn | 同上 |
| last working date 剛好是派假日（例如 07-31） | 足月派假之外，再補 1 日 pro-rata（`年假 / 365 × 1`），remark `Termination: 07-31 to 07-31 (1 Days)` | `grantProjectedOneDayProRata()`，`AlScheduledJobSkhService.cs:284-345`（V45、V67） |
| 同一期轉職又離職（04-01 轉職、04-02 離職） | 優先走轉職 pro-rata，出兩筆 txn | `AlScheduledJobSkhService.cs:404-405` |
| 轉職後的派假日離職（04-29） | 補的 1 日用新 rank 的年假天數 | `AlScheduledJobSkhService.cs:323-326` |

- 「剛好是派假日」要在 `SplitStaffByJobChangeAsync()` 之前判斷：split 會把 31 號入職的 `BalanceCalcDate` 回推到 06-30，再用 06-30 對 07-31 會判定不是派假日（`LeaveScheduledJobService.cs:200-212` comment）。

---
### 3.3 回傳（`ExecuteScheduleJob.cs:110-160`）

- `totalBalance = (最後一個月的 bal + overflow_bal) / 24`
- `entitleDays` = 所有模擬月 ENTITLE txn 的 `Day` 總和
- `forfeitDays` = 所有模擬月 FORFEIT txn 的 `Day` 總和
- `transactions[]` 依 `txnDate`、`day` 排序，含 `remark`（V66）
