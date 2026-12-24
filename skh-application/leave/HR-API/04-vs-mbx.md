---
title: HR.API 與 mbx AL 排程的差異
aliases:
  - HR.API vs mbx
  - AlScheduledJobSkh 差異
tags:
  - skh
  - hrmis2
  - hr-api
  - annual-leave
created: 2026-11-19
related: ["[[02-grant-al-job]]", "[[02-annual-leave-schedule-job]]", "[[01-annual-leave-init-date]]"]
---

# HR.API 與 mbx AL 排程的差異

## TL;DR

- HR.API 保留了 mbx 的主骨架（`ScheduledJob` → `LeaveScheduledJob` → `AlScheduledJobSkh`、rank / policy 判斷、forfeit 換年、adjust），class 和 method 名稱大致對應。
- 最大分別：**派假日由「每月 1 日」改為「每人 `cal_start_dt` 的日」**，txn 日期也由每月 1 日改為實際派假日；並新增 pro-rata（轉職、不足月）。
- 新同工開帳的 init date 由「月初（過了 `incrementDay` 就下月 1 日）」改為「開帳當日」。
- 寫 DB 由逐筆 insert / update 改為 TVP 批次，並新增 `HRM_LBH_LEAVE_BALANCE_HISTORY` 和 `LBT_REMARK`。
- mbx 版說明見 [../AL/02-annual-leave-schedule-job.md](../AL/02-annual-leave-schedule-job.md)。

---
## 1. 對照表

mbx 路徑：`C:\Repos\mbx\MsgBox.HR\Sys\bo\`；HR.API 路徑：`MVC-HR\HR.API\Services\`。

| 項目 | mbx | HR.API |
|---|---|---|
| 觸發 | `ScheduledJob.doJob()`；AL SKH `once = true`，每次只跑一個 `NextExecDate`（`ScheduledJob.cs:56-64`） | `GET /api/grantLeave`；一次由 `NextExecDate` 跑到今天，每日 commit（`ScheduledJobService.cs:107-284`） |
| 派假日 | 每月 1 日：`expectedTxn = NextExecDate 的月初`（`AlScheduledJobSkh.cs:31`、`:57`） | 每人 `cal_start_dt` 的日，月底縮水（`Calculation.IsCalStartDueOnExecuteDate()`） |
| filter | `expectedTxn > lastTxn` 而且入職日 <= 上月 15 日（`AlScheduledJobSkh.cs:29-50`） | `cal_start_dt` 到期而且今天未派；沒有 AL row 或 `cal_start_dt` 空就剔除（`AlScheduledJobSkhService.cs:24-94`） |
| txn 日期 | 月初 | 派假當日 |
| 執行順序 | `grantLeave()` → `handleNewBalance()`（`LeaveScheduledJob.cs:137-143`） | `handleNewBalance()` → split → `grantLeave()` / pro-rata（`LeaveScheduledJobService.cs:166-265`） |
| 開帳條件 | `init_dt == next_init_dt`（`LeaveScheduledJob.cs:234`） | `init_dt`、`next_init_dt` 都空（`LeaveScheduledJobService.cs:394-400`） |
| 開帳 init date | `cal_start_dt` 的月初；日 > `incrementDay` 就下月 1 日（`LeaveScheduledJob.cs:236-248`） | 開帳當日（`LeaveScheduledJobService.cs:402-404`） |
| 無 forfeit policy 開帳 | 四個日期都 = `cal_start_dt`（`LeaveScheduledJob.cs:255-261`） | `next_init_dt = init_dt`，`forfeit_dt` 留空 |
| 年資 | `YearDiff(NextExecDate, servedDate)`（`LeaveScheduledJob.cs:531`） | `YearDiff(SPI_YEAR_SERVICE_CAL_DATE, 上月同日)`，日數 / 365 |
| rank 配對 employment type / FT-PT | 本身或 All（`5`）（`LeaveScheduledJob.cs:649-678`） | 同左；都配不到就剔除並 log staff ID，不派 0 天（V61） |
| 每月派多少 | `round(initEntitleDays / 12, 4)` | 同左；轉職 / 不足月改用 `年假 / 365 × 日數` |
| forfeit 換年 | 在 `grantLeave()` 內；`NextExecDate >= forfeit_dt`（`AlScheduledJobSkh.cs:88-134`） | 同樣在派假時做，但 `forfeit_dt` 為 null（讀成 1753-01-01）不當作到期；`next_forfeit_dt` 空就不推進 |
| max limit forfeit | `grantLeave()` 內，`noLimit == "T"` 而且超過上限（`AlScheduledJobSkh.cs:175-199`） | 獨立的 `HandleMaxLimitForfeit()`，加 `maxLimit > 0`，轉職當期跳過 |
| adjust | 有（`LeaveScheduledJob.cs:288`） | 有，pro-rata 月份跳過；前 11 個月只看 `cre_by = SCHEDULE_JOB_AL_SKH` 的 txn |
| `cal_start_dt` | 不推進 | 每次派完推到下個月同一日 |
| 寫 DB | `saveLeaveUpdatingCollection()`，一個 transaction | TVP 批次（bal、txn、history、reset），每日一個 transaction |
| 歷史紀錄 | 無 | `HRM_LBH_LEAVE_BALANCE_HISTORY`（Before / After） |
| txn remark | 無 | `LBT_REMARK`：`Pro-Rata: ...` / `Termination: ...` |
| Log | `Logger.Write()`，含同工姓名 | Serilog；staff ID 分批記錄，不記姓名 |
| Projected AL | 不在這個 job（舊 HRESS 呼叫 HRMIS `GetProjectedALDays`） | 同一套計算，`API_JOB_TYPE_PROJECTE_AL` |

---
## 2. 派假日改變的影響

```mermaid
flowchart LR
    subgraph mbx["mbx: 每月 1 日"]
        M1["2026-05-01 job"] -->|"入職日在 04-15 或之前的人全部派"| M2["txn 2026-05-01"]
    end
    subgraph api["HR.API: cal_start_dt 的日"]
        A1["2026-04-29 job"] -->|"cal_start_dt 日 = 29"| A2["txn 2026-04-29"]
        A3["2026-04-30 job"] -->|"cal_start_dt 日 = 30 或 31"| A4["txn 2026-04-30"]
    end
```

- 示意，未實測。mbx 一個月只派一次；HR.API 每天都可能有人到期。
- 31 號的人在小月月底派，下月彈回 31 號（`UpdateNextBalanceCalcDate()`）。

> [!note] 推論，未查證
> 由 mbx 切換到 HR.API 時，舊同工的 `cal_start_dt` 必須先有正確的值（日 = 派假錨點）；HR.API 不會用入職日補（V59）。`cal_start_dt` 空的同工只會出現在「skipped: ... cal_start_dt is empty」log，不會派假。
