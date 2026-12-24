---
title: HR.API 架構（grant AL）
aliases:
  - HR.API
  - HRMIS3 Leave API
  - grant AL API
tags:
  - skh
  - hress
  - hr-api
  - annual-leave
created: 2026-11-19
related:
  - "[[02-grant-al-job]]"
  - "[[03-projected-al]]"
  - "[[04-vs-mbx]]"
  - "[[05-version-history]]"
  - "[[annual-leave-schedule-job]]"
---

# HR.API 架構（grant AL）

## TL;DR

- `HR.API` 是 MVC-HR solution 新加的 ASP.NET Core（`net6.0`）project，由 "HR: grant AL" V1–V67 建立（2026-04-28 至 2026-09-29，作者 Kevin），把 mbx 的 AL 排程 `SCHEDULE_JOB_AL_SKH` 搬到 MVC-HR，並加上 projected AL 計算。
- 只有一個 controller `HR.API/Controllers/ApiController.cs`，三個 action：
  - `grantLeave`：跑 AL 排程（寫 DB）
  - `leaveCalculation`：計算 projected AL（只計算，不寫 DB）
  - `checkScheduleJobStatus`：檢查 `HRM_SC_SCHEDULE_CONTROL` 的狀態有沒有異常
- 三個 action 都用 query string `apiKey` 對 `ApplicationConfiguration:GrantLeaveApiKey` 驗證，沒有用 cookie login。
- 兩種 job 共用同一條計算路線：`ExecuteScheduleJob` → `ScheduledJobService` → `LeaveScheduledJobService` → `AlScheduledJobSkhService`，用 `QueryModel.JobId` 分流（`SCHEDULE_JOB_AL_SKH` / `API_JOB_TYPE_PROJECTE_AL`）。
- 本報告的程式碼行號以 `dev_net6_grantAL` HEAD `c04af466`（V67）為準。

---
## 1. Project 結構

| 層 | 檔案 | 作用 |
|---|---|---|
| Controller | `Controllers/ApiController.cs` | 三個 API，驗 `apiKey`、組 `QueryModel` |
| Service | `Services/ExecuteScheduleJob.cs` | 入口：讀 `HRM_SC_SCHEDULE_CONTROL`、決定起算日、把結果整理成 response |
| Service | `Services/ScheduledJobService.cs` | 排程控制：狀態機、逐日 while loop、每日 save |
| Service | `Services/LeaveScheduledJobService.cs` | 一般 leave job：撈人、rank / policy、新同工、split pro-rata、adjust、max limit forfeit、save |
| Service | `Services/AlScheduledJobSkhService.cs` | SKH AL 自訂計算（`IAnnualLeaveCalculation`）：filter、grantLeave、pro-rata、forfeit 換年、推進 `cal_start_dt` |
| Service | `Services/CheckStatusScheduledJob.cs` | check status API 的邏輯 |
| Service | `Services/ScheduleCtrlService.cs`、`LeaveEnvSettingService.cs` | 讀寫 `HRM_SC_SCHEDULE_CONTROL`、`HRM_LV_SYSTEM_ENV` |
| Repository | `Repository/LeaveRepository.cs`（1627 行） | 所有 leave SQL，包括 TVP 批次寫入 |
| Repository | `Repository/MbxRepository.cs` | 寫 mbx DB 的 `COM_SYS_PARAM`（`HR_LV_CURR_INIT_DATE` / `HR_LV_NEXT_INIT_DATE`） |
| Repository | `Repository/ScheduleCtrlRepository.cs`、`LeaveSysEnvRepository.cs` | `HRM_SC_SCHEDULE_CONTROL`、`HRM_LV_SYSTEM_ENV` |
| Model | `Model/Calculation.cs` 等 | 日期 helper（`IsValidSqlDate`、`IsCalStartDueOnExecuteDate`、`YearDiff`） |

共用 project 的改動：

- `HR.Core/Const/AppConst.cs`：加 `SCHEDULE_CTRL_STATUS_*`（1 = Waiting、2 = Failed、3 = Processing）、`SCHEDULE_CTRL_EXECTYPE_*`（1 = Daily、2 = Monthly、3 = Yearly）、`SCHEDULE_JOB_AL_SKH`、`API_JOB_TYPE_PROJECTE_AL`、`SCHEDULE_IMPERSONNATED_USER = 100000001`（hradmin）、`LeaveRankSymbolSKH`、`MODULECODE_HR = "19"`
- `HR.Core/Entity/LeaveBalanceHistory.cs`（新）、`ScheduleCtrl.cs`（新）
- `HR.Core/Entity/LeaveBalanceTxn.cs`：加 `LBT_REMARK`，標 `[Computed]`，讓共用 repository insert 時不輸出這欄（V66）
- `HR.sln`：加入 `HR.API`

---
## 2. DI 與設定（`Program.cs`）

- Serilog：一般 log 寫 `.\Logs\log-.txt`，request log 寫 `.\Logs\auditlog-.txt`，每日 rolling（`Program.cs:23-38`）。
- Cookie authentication 沿用 MsgBox 的 `.ASPAUTHMBX`（`Program.cs:73-82`），但 API 本身不靠它驗證。
- Connection：`DefaultConnection` → `HR2_PROD`；`mbx` → `SKH`（`appsettings.json:19-28`）。`MbxRepository`、`UserInfoRepository`、`ModuleSettingsRepository` 用 `mbx`（`Program.cs:139-145`）。
- `IAnnualLeaveCalculation` 註冊為 `AlScheduledJobSkhService`（`Program.cs:148`），其餘 service 都是 `AddScoped`。
- `GrantLeaveApiKey` 只在 `appsettings.Development.json:33` 找到，`appsettings.json` 沒有。

> [!note] 推論，未查證
> production 的 `GrantLeaveApiKey` 應該在 server 上的 appsettings 或環境變數另外設定；repo 裡的 `appsettings.json` 沒有這個 key，若照 repo 部署，`key` 會是空字串，所有呼叫都會回「Invalid API Key」。

部署：`Properties/PublishProfiles/IISProfile.pubxml`（MSDeploy 到 `S-DEVAPPTUNN1\Sites\DEV\HRMIS3_LEAVE_API_DEV`）、`FolderProfile.pubxml`、`web.config`（V7）。

---
## 3. API

### 3.1 `grantLeave`（`ApiController.cs:138-210`）

| Query | 必填 | 說明 |
|---|---|---|
| `apiKey` | 是 | 對 `GrantLeaveApiKey` |
| `nextExecuteDate` | 否 | 不填 = `DateTime.Today`；填 `yyyy-MM-dd` 用來測試或補跑 |
| `staffIDString` | 否 | 逗號分隔的 `SPI_ID_STAFF_PREFIX`，只跑這些人 |

- 組 `QueryModel`：`JobId = SCHEDULE_JOB_AL_SKH`、`lastWorkingDate = executeDate`（這個欄位在排程模式代表「跑到哪一天」）。
- 成功回 `{ success, jobName = "Scheduled Job AL, SKH", message, nextExecuteDate }`。
- 這個 action 沒有 `[HttpGet]`、`[AllowAnonymous]`，method 上的 comment 寫「calculate projected AL」是從 `leaveCalculation` 抄過來的。

---
### 3.2 `leaveCalculation`（`ApiController.cs:30-137`）

| Query | 必填 | 說明 |
|---|---|---|
| `apiKey` | 是 | |
| `staffIDString` | 是 | 單一 staff ID |
| `lastWorkingDate` | 是 | 預計最後工作日 |
| `joinedDate` | 是（可空值） | 入職日；parse 失敗只 log warning |

- `JobId = API_JOB_TYPE_PROJECTE_AL`，詳見 [03-projected-al.md](03-projected-al.md)。
- 回傳 `staff[]`：`staffSeqNum`、`leftBalance`、`rightBalnce`（拼錯，原文如此）、`totalBalance`、`entitleDays`、`forfeitDays`、`transactions[]`（`txnDate`、`txnType`、`day`、`remark`）。

---
### 3.3 `checkScheduleJobStatus`（`ApiController.cs:212-293`）

- Query：`apiKey`、`scheduleJobId`（例如 `SCHEDULE_JOB_AL_SKH`）。
- 永遠回 HTTP 200、`success = true`，用 `hasError` 表示有沒有問題（V53 加這個 API，V54 改成這個回傳格式）。
- 另外兩個 API 參數缺漏時也回 HTTP 200 加錯誤字串（V44 把 `BadRequest` 改成 `Ok`）。
- 判斷異常（`CheckStatusScheduledJob.cs:69-79`）：
  - `Status = 2`（Failed）
  - `Status = 1`（Waiting）或 `3`（Processing），而且 `NextExecDate <= DateTime.Now`
  - 找不到 `scheduleJobId` 的紀錄

> [!note] 推論，未查證
> Waiting 而 `NextExecDate` 已過，代表排程沒有在該跑的時間被觸發；Processing 而時間已過，代表上次跑到一半中斷、狀態沒有還原。這個 API 看來是給外部 monitoring 定時呼叫。

---
## 4. 呼叫鏈

```mermaid
flowchart TD
    A["GET /api/grantLeave?apiKey=...&nextExecuteDate=2026-03-29"] --> C["ExecuteScheduleJob.ExecuteQueryJob()"]
    B["GET /api/leaveCalculation?staffIDString=1234&lastWorkingDate=2026-12-31&joinedDate=2016-01-30"] --> C
    C -->|"讀 SCHEDULE_JOB_AL_SKH 的 NextExecDate"| D["ScheduledJobService.CalculateLeave()"]
    D -->|"while calcDate 小於或等於 lastWorkingDate，每日一次"| E["LeaveScheduledJobService.execute()"]
    E --> F["AlScheduledJobSkhService: filter / grantLeave / grantLeaveWithProRata"]
    D -->|"只有 SCHEDULE_JOB_AL_SKH：每日 save"| G["LeaveRepository.saveLeaveUpdatingCollectionModel()"]
    D -->|"只有 SCHEDULE_JOB_AL_SKH"| H["HRM_SC_SCHEDULE_CONTROL: Processing → Waiting / Failed"]
```

- 兩個 API 都進同一個 `ExecuteQueryJob()`；差別在 `JobId`，決定起算日、要不要改狀態、要不要寫 DB。
- 例子裡的 URL 取自 `ApiController.cs:55`、`:164` 的 comment（`apiKey` 省略）。

---
## 5. 安全相關

- API key 用 query string 傳，`Program.cs:184-188` 的 request log 會把整個 `QueryString` 寫進 `auditlog`，所以 key 會出現在 log。
- HRESS 端 `HRss.Web/Controllers/HomeController.cs` 的 `GetProjectedAL()` 把 API key 寫死在程式裡，`HRss.Web/Global/AppConst.cs` 也加了 `Api.testApiKey`；`ApiController.cs` 的 comment 也寫了同一個 key。
- `GetProjectedAL()` 設 `ServicePointManager.ServerCertificateValidationCallback = delegate { return true; }`，關掉了 SSL 憑證檢查。

> [!note] 推論，未查證
> `ServicePointManager` 在 .NET 6 對 `HttpClient` 沒有作用（`HttpClient` 用 `SocketsHttpHandler`），所以這行可能根本沒效；如果自簽憑證真的能連上，原因應該在別處。
