---
title: HR.API AL 排程（grantLeave）
aliases:
  - HR.API grantLeave
  - HR.API SCHEDULE_JOB_AL_SKH
tags:
  - skh
  - hr-api
  - annual-leave
created: 2026-11-19
related: ["[[skh-application/leave/HR-API/01-overview]]", "[[03-projected-al]]", "[[04-vs-mbx]]", "[[02-annual-leave-schedule-job]]", "[[03-annual-leave-forfeit]]"]
---

# HR.API AL 排程（grantLeave）

## TL;DR

- `GET /api/grantLeave` 由外部排程呼叫，從 `HRM_SC_SCHEDULE_CONTROL.NextExecDate` 一天一天跑到今天（或 `nextExecuteDate`），每一天各自計算、各自 commit。
- 派假日不再是每月 1 日，而是每個同工自己的 `HRM_LEAVE_BALANCE.cal_start_dt`（AL 那行，`lt_seq_num = 100000000`）的「日」：`cal_start_dt` 是 03-29，就在每月 29 日派；派完把 `cal_start_dt` 推到下個月同一日。
- 每次派 `initEntitleDays / 12`（四捨五入到 4 位）；週期中間轉職或不足一個月，改用 pro-rata：`年假天數 / 365 × 日數`，txn 寫 `LBT_REMARK`。
- forfeit 換年仍在派假時一併處理（`expectedTxn >= forfeit_dt`），規則和 mbx 一樣；另外每次派完再檢查 max limit forfeit。
- 每日寫入：`HRM_LEAVE_BALANCE`、`HRM_LBT_LEAVE_BAL_TXN`、`HRM_LBH_LEAVE_BALANCE_HISTORY`（新），全部用 TVP 批次寫，同一個 SQL transaction。

---
## 1. 全貌（一次 grantLeave 由頭到尾）

下圖把 <u>Section 2</u>（排程控制）和 <u>Section 3</u>（每日流程）串在一起；<u>Section 4</u>–<u>Section 6</u>（分流、派假、寫 DB）只用 Note 帶過。

```mermaid
sequenceDiagram
    participant S as 外部排程
    participant API as ApiController
    participant EX as ExecuteScheduleJob
    participant SJ as ScheduledJobService
    participant LS as LeaveScheduledJobService
    participant AL as AlScheduledJobSkhService
    participant DB as HR DB

    S->>API: GET /api/grantLeave?apiKey=***（2026-04-29）
    API->>EX: ExecuteQueryJob(lastWorkingDate = 2026-04-29)
    EX->>DB: 讀 HRM_SC_SCHEDULE_CONTROL（SCHEDULE_JOB_AL_SKH）
    alt NextExecDate 晚於 2026-04-29
        EX-->>API: No calculation needed（不跑）
    end
    EX->>SJ: CalculateLeave()
    SJ->>DB: getLastStatus()
    SJ->>SJ: HasToRun()：Status 1 或 2，NextExecDate 不晚於 Now
    SJ->>DB: Status = 3（Processing）
    SJ->>DB: 讀一次 HRM_LV_SYSTEM_ENV、leave type、每人最後 ENTITLE txn 日期、HR_ENTITLE_CUT_OFF
    loop calcDate = 2026-04-29 至 lastWorkingDate（ExecType 1：每日 +1）
        SJ->>LS: execute(NextExecDate = 2026-04-29)
        LS->>DB: getStaffFromLvBalance()：有 AL row、排除 363（或 HR_LEAVE_TESTING_STAFFID）
        LS->>DB: 每人 getLvBalanceBySpiSeqNum()
        LS->>LS: ExcludeStaffWithoutAnnualLeaveCalStart()：沒 AL row 或 cal_start_dt 空就剔除
        LS->>DB: 每人最後 ENTITLE txn、rank、policy、latest rank change、rank history
        LS->>LS: determineLeaveRankPolicyApplied()：年資 = 日數 / 365，配 rank 和 policy
        LS->>AL: filter()：cal_start_dt 的日 = 29，而且今天未派
        AL-->>LS: 今天到期的同工
        LS->>LS: handleNewBalance()：init_dt、next_init_dt 都空才開帳
        Note over LS,AL: 第 4–5 節：split、grantLeave 或 pro-rata、adjust、max limit、cal_start_dt 推到 2026-05-29
        LS-->>SJ: 當日 collection
        SJ->>LS: SaveLeaveDataAsync()
        LS->>DB: TVP 批次寫，同一個 transaction（第 6 節）
        alt save 失敗、SQL exception 或 service 有 error message
            SJ->>SJ: break（停在失敗那一日）
        end
        SJ->>SJ: 更新 lastTxnList、calcDate +1 日、Task.Delay(10)
    end
    SJ->>DB: endProcessStatus()：成功 Status 1、NextExecDate = 2026-04-30，失敗 Status 2
    SJ-->>EX: isSuccessful、collection
    EX->>DB: 再讀一次 NextExecDate
    EX-->>API: result
    API-->>S: success、nextExecuteDate = 2026-04-30
```

- 示意，未實測：沿用 `cal_start_dt = 2026-04-29` 的例子，`NextExecDate` 也是 2026-04-29。
- 每一日各自 `SaveLeaveDataAsync()`、各自 commit；失敗時停在當日，前面已處理的日子不會 rollback。
- `cal_start_dt` 和 `NextExecDate` 是兩個不同的推進：前者每個同工各自推一個月（→ 2026-05-29），後者是整個排程推一日（→ 2026-04-30）。

---
## 2. 排程控制（`ScheduledJobService.CalculateLeave()`）

`ExecuteScheduleJob.ExecuteQueryJob()` 先讀 `SCHEDULE_JOB_AL_SKH` 的紀錄；`NextExecDate` 晚於輸入日就直接回「No calculation needed. DB Next execution date is after input date.」（`ExecuteScheduleJob.cs:65-72`）。

之後在 `ScheduledJobService.cs`：

1. `HasToRun()`（`:341-363`）：沒有紀錄、`Status` 不是 Waiting（1）或 Failed（2）、或 `NextExecDate > DateTime.Now`，都不跑。
2. `InitProcessStatusAsync()`：`Status = 3`（Processing）。
3. 讀一次共用資料（`:89-93`）：`HRM_LV_SYSTEM_ENV`、leave type、每人最後一筆 ENTITLE txn 日期、module setting `HR_ENTITLE_CUT_OFF`。
4. `while (calcDate <= query.lastWorkingDate)`（`:107-284`），`calcDate` 由 `NextExecDate` 開始：
   - 呼叫 `LeaveScheduledJobService.execute()` 算當日
   - 當日結果立即 `SaveLeaveDataAsync()`；save 失敗、SQL exception、或 service 有 error message 就 `break`
   - 用當日 txn 更新記憶體的 `lastTxnList`，避免同一天重派
   - 依 `ExecType` 前進：1 = +1 日、2 = +1 月（日對齊原 `NextExecDate.Day`）、3 = +1 年
   - 下一個日期超過終點但終點那天還沒算，補算終點那天（`:277-280`）
   - 每輪 `Task.Delay(10)`
5. `endProcessStatus()`（`:374-398`）：失敗 → `Status = 2`；成功 → `Status = 1`，`NextExecDate = 最後處理的日期 + ExecInterval`。

> [!note] 推論，未查證
> 派假日跟每個同工的 `cal_start_dt` 走，所以 production 的 `SCHEDULE_JOB_AL_SKH` 應該要設成 `SC_EXEC_TYPE = 1`（Daily）；若仍是 Monthly，只會在 `NextExecDate` 那一日派，其他日子的同工會漏派。DB 的實際設定沒有查。

---
## 3. 每日流程（`LeaveScheduledJobService.execute()`，`:67-283`）

```mermaid
flowchart TD
    A["execute: NextExecDate = 2026-04-29"] --> B["getStaffListFromLvBalance: 有 AL row 的同工"]
    B --> C["ExcludeStaffWithoutAnnualLeaveCalStart: 沒 AL row 或 cal_start_dt 空 → 剔除"]
    C --> D["rank / policy / latest rank change / history"]
    D --> E["filter: cal_start_dt 的日 = 29 而且今天未派"]
    E --> F["handleNewBalance: init_dt 和 next_init_dt 都空才開帳"]
    F --> G["SplitStaffByJobChangeAsync"]
    G -->|"足月、沒轉職"| H["grantLeave: initEntitleDays / 12"]
    G -->|"週期內轉職或不足月"| I["grantLeaveWithProRata: 天數 / 365 × 日數"]
    H --> J["adjust: 第 12 個月補尾數"]
    I --> J
    J --> K["HandleMaxLimitForfeit"]
    K --> L["EnsureCalStartDateAdvanced: cal_start_dt → 2026-05-29"]
```

- 例子：`cal_start_dt = 2026-04-29` 的同工（日期取自 `ScheduledJobService.cs:305-307` 的 comment，示意）。
- 被剔除的同工都會把 staff ID 分批（每批 100 個）寫 log，說明原因（`LogFilteredStaffIds()`，`:840-853`）。

---
### 3.1 撈人（`LeaveRepository.getStaffFromLvBalance()`，`:1364-1408`）

每日 loop 的第一步：找出當日要處理 AL 的同工名單。這一步只撈人；按 `cal_start_dt` 篩出當日到期的同工是 3.3 `filter()` 的事。

呼叫鏈：

1. `LeaveScheduledJobService.cs:95-110`：按情況選 wrapper。
   - `grantLeave`，沒傳 `staffIDString`：`getStaffListFromLvBalance(lastStatus.NextExecDate)`（`:100`）。
   - `grantLeave` 有傳 `staffIDString`，或 Projected AL：`getStaffListFromLvBalanceBySeqNum(NextExecDate, staffIDString)`。
2. `LeaveScheduledJobService.cs:958-964`：讀 module setting `HR_LEAVE_TESTING_STAFFID`，取 `data` 當作 `staffIDString`，再呼叫 repository。
3. `LeaveRepository.cs:1315-1335` `getStaffListFromLvBalance()`：執行 SQL，逐行用 `populateSimpleStaff()` 轉成 `SimpleStaff`。
4. `LeaveRepository.cs:1364-1400` `getStaffFromLvBalance()`：實際的 SQL。

SQL 條件：

- 有 `HRM_LEAVE_BALANCE.lt_seq_num = 100000000` 的同工（按 `spi_seq_num` group by），join `V_HRM_SPI_STAFF_PERSONAL_INFO`
- 排除 `HRM_SAC_STAFF_ACTION_CHANGE` 有 `SAC_ACTION_TYPE = 'P'`、`SAC_ACTION_SEQ_NUM = 363`、`SAC_EFFECTIVE_DATE <= @nextExecDt` 的同工
- `SPI_POS_SEQ_NUM > 0`、`spi_id_staff_prefix is not null`
- 有 `staffIDString` 就加 `SPI_ID_STAFF_PREFIX IN @StaffIds`（以逗號分隔）
- `NextExecDate` 在這個 SQL 裡只用來判斷 action 363 是否已生效。
- `staffIDString` 比對的是員工編號 `SPI_ID_STAFF_PREFIX`；wrapper 名叫 `BySeqNum`，傳入的也是員工編號，不是 `SPI_SEQ_NUM`。

`populateSimpleStaff()`（`LeaveRepository.cs:1337-1358`）：

- `servedDate`（年資起計）：`SPI_YEAR_SERVICE_CAL_DATE`；沒有值或不是有效 SQL 日期，就 fallback 到 `SPI_DATE_JOIN`。
- `joinedDate`：直接用 `SPI_DATE_JOIN`。
  - `:1339` 的 comment 說派假週期錨點（`joinedDate`）也用 `SPI_YEAR_SERVICE_CAL_DATE`，但 code 是 `ss.joinedDate = dateJoin`，兩者不一致。
- 其他欄位：員工編號、`seqNum`、employment type（沒值預設 permanent）、full/part time（沒值預設 FT）、合約開始和結束日。

`getStaffListFromLvBalance()` 回傳後，每個 `SimpleStaff`（`HR.API/Model/SimpleStaff.cs`）有值的欄位：

| 欄位 | 型別 | 來源 |
|---|---|---|
| `seqNum` | `int` | `SPI_SEQ_NUM`（沒值為 `-1`） |
| `staffNo` | `string` | `SPI_ID_STAFF_PREFIX`（員工編號） |
| `name` | `string` | `SPI_NAME_CHN` |
| `joinedDate` | `DateTime` | `SPI_DATE_JOIN` |
| `servedDate` | `DateTime` | `SPI_YEAR_SERVICE_CAL_DATE`，無效時用 `SPI_DATE_JOIN` |
| `employmentType` | `int` | `SPI_EMPLOYMENT_TYPE`（沒值為 `STAFFEMPTYPE_PERM`） |
| `fullPartTime` | `int` | `SPI_FULL_PART_TIME`（沒值為 `STAFFTYPE_FT`） |
| `contractStartDate` | `DateTime?` | `SPI_CONT_START_DATE` |
| `contractEndDate` | `DateTime?` | `SPI_CONT_EXPIR_DATE` |

其餘欄位這時只有 constructor 的預設值（空 list、`new()`、`false`、`null`），之後的步驟才填：

| 欄位 | 在哪裡填（`LeaveScheduledJobService.cs`） |
|---|---|
| `LeaveBalanceModel` | `:697` `getLeaveBalanceModel()`（`execute()` `:118` 呼叫，讀 `HRM_LEAVE_BALANCE` 現時的值）；Projected AL 第 2 次起用 memory 的 `lastMonthBalances` 覆蓋（`:120-129`） |
| `lastLeaveBalanceTxn` | `:745` 最後一筆 txn |
| `LeaveRanks` | `:756` `getStaffLeaveRankList()` |
| `LeavePolicies` | `:776` `getStaffLeavePolicyList()` |
| `LastActionChange` | `:800` `getLatestRankChange()` |
| `ActionChangeHistory` | `:824` `getStaffRankChangeHistoryList()` |
| `AppliedLeaveRank`、`AppliedLeavePolicy` | `:654`、`:659` `determineLeaveRankPolicyApplied()`（3.2） |
| `IsInitializationDay` | `:439-443` `handleNewBalance()`（3.4） |
| `isProjectedTerminationDate` | `:162`，只限 Projected AL |
| `ProjectedCalcStartDate` | `:1177`、`:1236`，只限 Projected AL |
| `isNotFullMonthOnly`、`hasJobChangeInPeriod` | `:1247-1248` `SplitStaffByJobChangeAsync()`（<u>Section 4</u>） |
| `hasForfeit`、`LeaveBalanceKY` | 在 `Services/`、`Repository/` 找不到 `= ...` 的賦值，看來一直維持預設值 |

名單為空時：

- `LeaveScheduledJobService.cs:111-114` 只寫 log "No staff found to process."，回傳 `true`。
- 所以當日沒有派假也算成功，`NextExecDate` 照樣推進。

> [!note] 推論，未查證
> - `SAC_ACTION_SEQ_NUM = 363` 看來是離職（termination）action，即已離職的人不派；code 沒寫明，也沒在 DB 查證。
> - SQL 沒有過濾 `SPI_EMPLOY_STATUS`，在職與否靠 363 判斷。
> - `HR_LEAVE_TESTING_STAFFID` 名稱是 testing；只要 production 有設值，即使沒傳 `staffIDString`，排程也只會跑那幾個人；若為空或 setting 不存在，則跑全部。go-live 前要確認。
> - `getModuleSetting(..., "0")` 的第三個參數是否 default value 未查證；如果令 `data = "0"`，SQL 會變成 `IN ('0')`，一個同工都撈不到。

撈人之後、rank / policy（3.2）之前，`execute()` 的次序：

1. `:118` `getLeaveBalanceModel()`：讀每人 `HRM_LEAVE_BALANCE`。
2. `:120-129`：只限 Projected AL，用 memory 的 `lastMonthBalances` 覆蓋。
3. `:131` `ExcludeStaffWithoutAnnualLeaveCalStart()`：剔除不能決定派假日的同工。
4. `:134` `allStaffWithCalStart`：複製一份名單，留作稽核。
5. `:138-140` `dueOnCalStartStaff`：記下今日到期的同工，留作稽核。

`ExcludeStaffWithoutAnnualLeaveCalStart()`（`LeaveScheduledJobService.cs:706-740`）：

- 新制按 `cal_start_dt` 的「日」派假；沒有這個日期，就不知道每月哪一日派，所以剔除。

| 檢查 | 條件 | log 文字 |
|---|---|---|
| 沒有 AL row | `LeaveBalanceModel == null` 或 `HasAnnualLeaveRecord = false` | `skipped: no HRM_LEAVE_BALANCE row with lt_seq_num=100000000 (annual leave)` |
| `cal_start_dt` 是空的 | `!Calculation.IsValidSqlDate(LeaveBalanceModel.BalanceCalcDate)` | `skipped: lt_seq_num=100000000 cal_start_dt is empty; not using joinedDate` |

- `HasAnnualLeaveRecord`：`populateLvBalance()` 讀到 `lt_seq_num = 100000000` 那一行時設為 `true`（`LeaveRepository.cs:281`）。
- `BalanceCalcDate` 就是 `cal_start_dt`（`LeaveRepository.cs:290`）；DB 值是 `null` 時設成 `SqlDateTime.MinValue`，`IsValidSqlDate()`（`Calculation.cs:12-15`）判斷為無效。
- method comment 寫明不會用 `joinedDate` 代替空的 `cal_start_dt`，所以這種同工每日都會被跳過，直到有人在 DB 補上 `cal_start_dt`。
- 被剔除的同工寫 `staffNo`（沒有就寫 `seq:{seqNum}`），由 `LogFilteredStaffIds()` 每 100 個一批寫 log。

兩份稽核名單：

- rank 配不到（V61）、policy 配不到、`filter()` 不派等情況，都會把同工從 `staffList` 剔除；剔除之後就看不出誰漏了，所以先複製。
- `allStaffWithCalStart`（`:134`）：每日最後在 `:277` 傳給 `LogStaffWithCalStartBeforeExecuteDate()`，log 出 `cal_start_dt` 仍早於當日、沒有推進的同工。
- `dueOnCalStartStaff`（`:138-140`）：每日最後在 `:276` 傳給 `LogDueStaffWithoutLeaveGrant()`，log 出今日到期但沒派到假的同工。
- 兩者都只限 `grantLeave`；Projected AL 的 `dueOnCalStartStaff` 是空 list，`:274-278` 也只在 `SCHEDULE_JOB_AL_SKH` 時呼叫這兩個 log。

`dueOnCalStartStaff` 的寫法：

```csharp
var dueOnCalStartStaff = scheduleJobId == AppConst.SCHEDULE_JOB_AL_SKH
    ? staffList.Where(ss => ss.LeaveBalanceModel != null && IsStaffGrantExecuteDate(ss, lastStatus.NextExecDate)).ToList()
    : new List<SimpleStaff>();
```

- `IsStaffGrantExecuteDate()`（`:1054-1063`）檢查 `cal_start_dt` 有效後，呼叫 `Calculation.IsCalStartDueOnExecuteDate()`：
  - 執行日早於 `cal_start_dt`：不到期。
  - 執行日的「日」等於 `cal_start_dt` 的「日」：到期；當月沒有那一日，以月尾為到期日。

例子（示意，未實測）：

| `cal_start_dt` | 執行日 | `IsStaffGrantExecuteDate()` 回傳 | 列入 `dueOnCalStartStaff`？ | 原因 |
|---|---|---|---|---|
| 2026-04-29 | 2026-04-29 | `true`（到期） | 是 | 同一日 |
| 2026-03-29 | 2026-04-29 | `true`（到期） | 是 | 已過起點且「日」相同；落後一個月的同工照樣列入 |
| 2026-05-29 | 2026-04-29 | `false`（不到期） | 否 | 執行日早於 `cal_start_dt` |
| 2026-01-31 | 2026-02-28 | `true`（到期） | 是 | 2 月沒有 31 日，以月尾為到期日 |
| 2026-04-29 | 2026-04-30 | `false`（不到期） | 否 | 「日」不同 |
| 空（`null`） | 任何日子 | `false` | 否 | `cal_start_dt` 無效；實際上已在 `ExcludeStaffWithoutAnnualLeaveCalStart()` 剔除 |

`LogDueStaffWithoutLeaveGrant()`（`:859-900`）逐個檢查 `dueOnCalStartStaff`：

1. 當日 `collection` 有該同工的 `LEAVE_TXN_ENTITLE` txn：已派，跳過。
2. `lastTxnList` 顯示同年同月、當日或之後已有 txn：當作 job 重跑、已派過，跳過。
3. 其餘寫 log：`cal_start_dt due on 2026-04-29 but no leave granted. Staff IDs ...`。

> [!note] 推論，未查證
> - 「沒有 AL row」的檢查在 `grantLeave` 看來是防禦性的：上面的 SQL 只撈有 `lt_seq_num = 100000000` row 的同工，正常不會觸發。
> - Projected AL 第 2 次起用 `lastMonthBalances` 覆蓋 `LeaveBalanceModel`；如果覆蓋進來的 model 沒有 `HasAnnualLeaveRecord = true`，同工會被誤剔除。未追查這個 flag 會否帶過去。
> - `IsCalStartDueOnExecuteDate()` 最後的 `atMonthEnd && start.Day >= maxDays` 看來多餘：`Math.Min(start.Day, maxDays)` 已處理月尾，這一行不會改變結果。
> - `LogDueStaffWithoutLeaveGrant()` 第 2 步的條件是 `lastTxn.Day >= expectedTxn.Day`；同月較後日子如有非 ENTITLE 的 txn（例如人手調整），也會被當作已派，該同工不會出現在 log。

---
### 3.2 rank / policy（`determineLeaveRankPolicyApplied()`，`:559-682`）

- 年資用 `SPI_YEAR_SERVICE_CAL_DATE`（`ss.servedDate`），空值才用 `SPI_DATE_JOIN`（V47，`LeaveRepository.cs:1336-1358`）。
- `servedYear = YearDiff(serviceCalDate, 上個月對齊 serviceCalDate 的日)`，`YearDiff` = 日數 / 365（`Calculation.cs:64-79`，V41 先改成日數 / 365.25，V42 再改成和 SQL `DATEDIFF(day) / 365.0` 一致）。
- 先找相同 employment type 的 rank，沒有就用 All；再找相同 full / part time，沒有就用 All。兩者都不符 → 當作沒有 leave rank，剔除，不派 0 天、不寫 0 天 txn（V61）。
- `LeaveRankSymbolSKH`：1 = Empty（不限）、2 = `<`、3 = `<=`，左右兩邊都成立就採用該 rank 的 policy。

---
### 3.3 filter（`AlScheduledJobSkhService.filter()`，`:24-94`）

- 剔除沒有 AL row、`cal_start_dt` 空的同工；不會用入職日代替（V59）。
- `Calculation.IsCalStartDueOnExecuteDate(cal_start_dt, 今天)`（`Calculation.cs:35-52`）：
  - 今天 >= `cal_start_dt`，而且今天的日 = `min(cal_start_dt.Day, 本月天數)`
  - 或今天是月底、`cal_start_dt.Day >= 本月天數`（例如 31 號的人在 4 月 30 日派）
- 今天已有 ENTITLE txn（`lastTxn` 同年同月而日 >= 今天）就不重派。

---
### 3.4 新同工開帳（`handleNewBalance()`，`:388-452`）

- 只處理 `init_dt` 和 `next_init_dt` 都是空的同工（V52）。不可用 `init == next_init` 判斷：production 有一批人靠 Max Days 限制、`expiry` 刻意留空，但 `init` 與 `next_init` 相同，舊條件會每次 job 把 `forfeit_dt` 填上（`:397-399` comment）。
- `init_dt = 當日`；policy `foreit = "T"` 時：`next_init_dt = +1 年`、`forfeit_dt = next_init_dt + forfeitPeriod 個月`、`next_forfeit_dt = forfeit_dt + 1 年`；否則 `next_init_dt = init_dt`，`forfeit_dt` 留空。
- 入職當日只開帳、不派假（`ShouldSkipGrantOnJoinDate()`，`:1082-1092`）。

---
## 4. 足月 / pro-rata 分流（`SplitStaffByJobChangeAsync()`，`:1094-1301`）

- 本期起點 `calcStartDate`：`cal_start_dt` 已在未來就往前推一個月，否則取上個月同一日；不早於入職日。
- `hasJobChangeInPeriod`：最新一次 rank change 的 `effectiveDate` 在 `(calcStartDate, 今天)` 之內。
- `isFullMonth`：`calcStartDate + 1 個月 == 今天`，而且今天的日已到 `cal_start_dt` 的日；另外處理幾個大小月情況：
  - 起點和今天都是月底（01-31 → 02-29）
  - 起點在 2 月、今天的日回到原本的日（01-30 入職，02-29 → 03-30）
  - 1 月 29–31 日入職、今天在 2 月：入職滿一個月才算足月，並把日期鎖在 2 月底（V27 起）
- 有轉職或不足月 → pro-rata；兩個情況都會查舊 / 新 policy 的 `initEntitleDays` 和 policy name（`GetPolicyEntitleDaysAtDate()`）。

---
## 5. 派假

### 5.1 足月（`grantLeave()` → `ApplyAnnualLeaveEntitlement()`）

- `entitledDay = round(initEntitleDays / 12, 4)`（`AlScheduledJobSkhService.cs:190`），txn `TxnType = ENTITLE`、`TxnDate = 今天`。
- policy `accumulated12Months = "T"` 而 `init_dt != next_init_dt` 時（`:591-653`）：
  - 今天 >= `forfeit_dt`（有效日期才算，V51）：寫 FORFEIT txn（剩餘 >= 12 小時才記天數，否則記 0 並把零頭帶到新年度）→ `bal = overflow_bal + 本月 + 零頭`（`bal` 為負時把負數也帶過去）→ `overflow_bal = 0` → `RollLeaveCycle()` 把四個日期各推一年
  - 今天 > `next_init_dt`：加到 `overflow_bal`（右格）
  - 否則加到 `bal`（左格）
- 其他 policy：全部加到 `bal`。
- `RollLeaveCycle()`（`:501-539`）：`next_forfeit_dt` 空就保持空白，不自動補日期；有推進才寫「leave cycle updated」log（V64）。

---
### 5.2 Pro-rata（`grantLeaveWithProRata()` → `HandleJobChangeProRata()`，`:356-496`）

- 期間：`periodStart` = 本期起點；足月轉職 `periodEnd = 今天 - 1`，不足月 `periodEnd = 今天`（含當日）。
- 只不足月：`年假天數 / 365 × 日數`，一筆 txn，remark `Pro-Rata: {policy}, {start} to {end} ({n} Days)`。
- 轉職：轉職日前用舊 policy、轉職日起用新 policy，各一筆 txn（0 日不寫）；只更新 `bal` / `overflow_bal`，不做 forfeit 換年（`ApplyProRataBalanceUpdate()`）。
- 轉職當期跳過 max limit forfeit，避免用新 rank 的上限沒收舊 rank 累積的餘額（`LeaveScheduledJobService.cs:326-328`）。

---
### 5.3 第 12 個月補尾數（`adjust()`，`:453-549`）

只在 leave type `annualLeaveAdjustFlag = "N"` 時做：本月是足額 txn、前 11 個月（由 `cre_by = SCHEDULE_JOB_AL_SKH` 的 txn 取）每月都一樣，就把本月改成 `initEntitleDays - 前 11 個月總和`，抹平四捨五入誤差。

---
### 5.4 Max limit forfeit（`HandleMaxLimitForfeit()`，`:321-371`）

`noLimit = "T"`、`maxLimit > 0`、`bal / 24 > maxLimit` → 超出部分寫 FORFEIT txn，`bal = maxLimit × 24`。V42 加 `maxLimit > 0` 條件（`<= 0` 視為無上限，對齊 `LeaveService.balanceBound`）。

---
### 5.5 推進 `cal_start_dt`（`UpdateNextBalanceCalcDate()`，`:742-778`）

- 下個月、日 = `cal_start_dt` 的日；該月沒有那一日就取月底。
- 月底縮水後要彈回：31 號入職，4/30 派完下期是 5/31。
- `EnsureCalStartDateAdvanced()`：filter 撈到的人不論有沒有派到假，`cal_start_dt` 一律推進；已推進的不再 +1 月。

---
## 6. 寫 DB（`LeaveRepository.saveLeaveUpdatingCollectionModel()`，`:473-673`）

每一天一個 SQL transaction，失敗全部 rollback 並 log `currentJob` 和出錯的那筆紀錄：

| 步驟 | 表 | 方式 |
|---|---|---|
| 0 | `HRM_LEAVE_BALANCE` | 一次查出所有人的舊資料（只查 AL） |
| 3-1 | `HRM_LEAVE_BALANCE` | TVP `dbo.HRM_LEAVE_BALANCE_AL_UPDATE_Type`：`cal_start_dt`、`init_dt`、`forfeit_dt`、`exemption_dt`、`bal`、`next_init_dt`、`next_forfeit_dt`、`overflow_bal` |
| 3-2 | `HRM_LEAVE_BALANCE` | 換年時重設 `acc_bal`（AL `100000000`、SL I `100000002`、SL II `100000015`），TVP `dbo.HRM_LEAVE_BALANCE_RESET_Type` |
| 3-3 | `HRM_LBH_LEAVE_BALANCE_HISTORY` | 每人一行 Before / After，TVP `dbo.HRM_LBH_LEAVE_BALANCE_HISTORY_Type` |
| 3-4 | `HRM_LBT_LEAVE_BAL_TXN` | TVP `dbo.HRM_LBT_LEAVE_BAL_TXN_Type`；之後另外 `UPDATE ... SET LBT_REMARK`（TVP 欄位不含 remark） |
| 3-5 | `HRM_LV_SYSTEM_ENV` | 換年時更新 `LV_CUR_INIT_DATE` / `LV_NEXT_INIT_DATE` |

- 沒有 AL row 的同工整個跳過，連 txn 也不寫。
- `cal_start_dt`、`init_dt` 是 NOT NULL，無效日期時寫 `DateTime.Now`。
- 換年時，`saveChange()` 先在 mbx DB 更新 `COM_SYS_PARAM` 的 `HR_LV_CURR_INIT_DATE` / `HR_LV_NEXT_INIT_DATE`（`MbxRepository.cs:20-60`，獨立 transaction），再進上面的 transaction。

> [!note] 推論，未查證
> mbx 的 `COM_SYS_PARAM` 和 HR DB 不是同一個 transaction：HR DB rollback 時，`COM_SYS_PARAM` 已經改了，兩邊的 init date 會不一致。

---
## 7. Log

- 每日 log：filter 到期 / 實際處理 / 今日已派的 staff ID、各種剔除原因、`grantLeave: Processed {n} staff, TotalEntitledDays=...`。
- `cal_start_dt due on {date} but no leave granted`：到期但沒有 ENTITLE txn 的 staff ID（V57）。
- `{n} staff have cal_start_dt < execute date`：跑完仍落後的人（V60）。
- 每人的明細（`GrantAL|Seq=...|Left=...->...`）只在 Debug level 才寫（V26 減 log size）；V65 起 log 不寫同工姓名。
