---
title: grant AL 版本總表（V1–V67）
aliases:
  - grant AL version history
  - grant AL commits
tags:
  - skh
  - hr-api
  - annual-leave
  - git
created: 2026-11-19
related: ["[[skh-application/leave/HR-API/01-overview]]", "[[02-grant-al-job]]", "[[03-projected-al]]"]
---

# grant AL 版本總表（V1–V67）

## TL;DR

- 68 個 commit：67 個 "HR: grant AL" V1–V67，加上 `Revert "HRESS: hide projected AL"`。全部是 Kevin 寫的，日期 2026-04-28 至 2026-09-29。
- 2026-11-19 由 `dev_net6` cherry-pick 到 `dev_net6_grantAL`（base `71d4ec6f`），所以兩條 branch 的 hash 不同；下表兩個都列出。
- V19–V21 的 subject 沒有寫 "V"（`HR: grant AL 19: ...`）。V16、V17、V29、V36、V37、V40、V49、V54–V56、V58 的 subject 沒有說明，摘要是看 diff 寫的。
- V46（2026-07-29）的 commit 日期比 V47（2026-07-20）晚，兩個 commit 的順序照 `dev_net6` 的歷史排。

---
## 1. 建立 project 與 API

| 版本 | grantAL | dev_net6 | 日期 | 摘要 |
|---|---|---|---|---|
| V1 | `37978f15` | `3e09f66e` | 2026-04-28 | add API：建 `HR.API` project（template 帶 `WeatherForecast`），加入 `HR.sln` |
| V2 | `e76a06e9` | `84e0ff7d` | 2026-04-28 | connect API：加 `ApiController.cs`，刪 `WeatherForecast` |
| V3 | `f17cc7d2` | `c452c7ff` | 2026-05-07 | create granting leave function：`AlScheduledJobSkhService`、`ExecuteScheduleJob`、`Calculation` |
| V4 | `c0d91228` | `5851a943` | 2026-05-12 | the function can be run |
| V7 | `ef89fdf2` | `7c5ca636` | 2026-05-18 | add iis pubxml：`IISProfile.pubxml`、`FolderProfile.pubxml`、`web.config` |
| V8 | `2d55843f` | `14e3c77d` | 2026-05-19 | change to HttpGet，回傳 `nextExecuteDate` |
| V17 | `5b7727c6` | `ea170a12` | 2026-06-02 | 13 個檔案；調整 projected AL 回傳欄位、`LeaveSysEnvRepository` |
| V20 | `abd4fec0` | `ef164300` | 2026-06-03 | modify the generation AL code |
| V44 | `b15fecfd` | `9e0fd7e8` | 2026-06-30 | 參數缺漏時 `BadRequest` 改 `Ok` |
| V49 | `8dec1038` | `19e7579b` | 2026-08-19 | `grantLeave` 加可選的 `nextExecuteDate`（不填 = 今天）、`staffIDString` |
| V53 | `80b7735f` | `a01ee122` | 2026-08-25 | add check status API：`checkScheduleJobStatus`、`CheckStatusScheduledJob` |
| V54 | `492b8090` | `760a96eb` | 2026-08-28 | check status API 一律回 200，用 `hasError` 表示異常 |

---
## 2. 排程派假邏輯

| 版本 | grantAL | dev_net6 | 日期 | 摘要 |
|---|---|---|---|---|
| V5 | `ffe48700` | `41e5478d` | 2026-05-14 | 改 init / expiry date；寫 `HRM_LBH_LEAVE_BALANCE_HISTORY`；用 `cal_start_date` 控制派假 |
| V9 | `75ea9f83` | `3ebd1a03` | 2026-05-19 | 修正第一次跑 job 時的新同工 |
| V10 | `dd08447a` | `1691c013` | 2026-05-20 | 修正超上限 forfeit 和 adjust 的衝突 |
| V11 | `a0b8a48b` | `f3054089` | 2026-05-20 | filter 分開處理新同工和舊同工 |
| V12 | `d294fae4` | `c6460dca` | 2026-05-20 | 升職日 = `nextExecuteDate` 時當作足月 |
| V15 | `8bc34e9a` | `9a8b9eb1` | 2026-05-27 | 修正排程和 projected AL |
| V16 | `a90c2f10` | `7d973941` | 2026-06-02 | `LeaveEnvSettingService` 改用 `LeaveSysEnvRepository.getLeaveEnvSetting()` |
| V22 | `a75b22d8` | `bc78a4db` | 2026-06-04 | bugs fix |
| V29 | `93edee0a` | `b78c505e` | 2026-06-15 | +73 / -391；save 改為先批次查出舊資料、三個 TVP DataTable；刪除誤 commit 的 `Logs/` 檔案 |
| V31 | `3966017e` | `ede1095e` | 2026-06-15 | 修正排程派假 |
| V32 | `70884d0d` | `b2ae350a` | 2026-06-15 | 修正 filter |
| V36 | `b4c82cf1` | `cef8e0c3` | 2026-06-16 | 2 月新同工月底、大小月縮水彈回 |
| V37 | `1fd619a5` | `24d2f114` | 2026-06-16 | filter 改為一次 log 所有會處理的 staff ID |
| V40 | `0fa8cf1d` | `63512513` | 2026-06-23 | txn 改用 `HR.Core.Entity.LeaveBalanceTxn` 的欄位（`CreatedBy`、`CreatedOn` 等） |
| V55 | `eae1b425` | `faf3b2f4` | 2026-08-31 | 派假錨點一律用 `cal_start_dt` 的日（`GetGrantCycleBaseDay()`） |
| V56 | `59df0da0` | `fe15ad54` | 2026-09-01 | `EnsureCalStartDateAdvanced()`：撈到的人一律推進 `cal_start_dt`；`IsCalStartDueOnExecuteDate()` |
| V58 | `2d2df2e2` | `e0338dd1` | 2026-09-07 | 精簡 log（沒有人時不寫） |
| V59 | `e17c1e6e` | `25bd76e7` | 2026-09-08 | 只用 `cal_start_dt`，不再用入職日代替；加 `HasAnnualLeaveRecord` |

---
## 3. Pro-rata 與大小月

| 版本 | grantAL | dev_net6 | 日期 | 摘要 |
|---|---|---|---|---|
| V6 | `d60796b3` | `736ea0aa` | 2026-05-18 | pro-rata：`SimpleStaff`、`StaffActionChangeModel` 加轉職資料 |
| 21 | `118587d6` | `7b1b3e9a` | 2026-06-03 | fix pro-rata（同時誤 commit `Logs/*.txt`） |
| V27 | `12633bda` | `cf0d7fb5` | 2026-06-12 | 短月份入職日問題：`SplitStaffByJobChangeAsync()` 加 `DaysInMonth` 處理 |
| V30 | `e6b4be41` | `490af3d9` | 2026-06-15 | 改 `SplitStaffByJobChangeAsync()` |
| V45 | `a00cb2ef` | `3e42bb74` | 2026-07-03 | 轉職 pro-rata 日期；projected AL 轉職不足月；last working date = 派假日時 pro-rata 1 日 |

---
## 4. Projected AL（HR.API）

| 版本 | grantAL | dev_net6 | 日期 | 摘要 |
|---|---|---|---|---|
| V13 | `e3466516` | `f3590a02` | 2026-05-21 | add projected AL function：`leaveCalculation`、`API_JOB_TYPE_PROJECTE_AL` |
| V14 | `58bc68c9` | `66b8608c` | 2026-05-22 | fix projected AL |
| V28 | `70d88cfd` | `875d9af0` | 2026-06-12 | fix projected AL |
| V33 | `83cbafc1` | `681f12c8` | 2026-06-15 | 修正 projected AL 的 `cal_start_date` |
| V34 | `fc793344` | `ac422281` | 2026-06-16 | 用入職日修正 projected AL 的 `cal_start_date`；`QueryModel` 加 `joinedDate`；加快 job |
| V39 | `959fad71` | `d0cfa108` | 2026-06-22 | 新同工派假和 projected AL 結果不一致 |
| V62 | `cd46fa04` | `084e7f90` | 2026-09-15 | fix projected AL |
| V63 | `e3cb1165` | `a1173c35` | 2026-09-15 | last working date = 入職日時顯示該日 txn |
| V67 | `c04af466` | `b198bc7d` | 2026-09-29 | 修正 projected AL termination txn |

---
## 5. HRESS

| 版本 | grantAL | dev_net6 | 日期 | 摘要 |
|---|---|---|---|---|
| Revert | `a9b04680` | `def175f0` | 2026-06-08 | `Revert "HRESS: hide projected AL"`：`ShowLeave.cshtml` 重新顯示 projected AL 區塊 |
| V25 | `a85342f9` | `914d861c` | 2026-06-09 | `GetProjectedAL()` 改呼叫 HR.API（module setting `HR_PROJECTED_AL_API`） |
| V35 | `d1da8e9a` | `9153ea78` | 2026-06-16 | HRESS 傳入職日 |
| V38 | `07ed2ce8` | `3b28fdb6` | 2026-06-17 | loading 動畫 |
| V46 | `0042bd5f` | `beae5fef` | 2026-07-29 | `LeaveBalanceViewModel`：02-29 在平年的 unrepresentable date |
| V50 | `afc529e9` | `3e946b81` | 2026-08-21 | `EnsureQueryParam()` 補 `joinedDate` / `lastWorkingDate` |

---
## 6. 寫 DB

| 版本 | grantAL | dev_net6 | 日期 | 摘要 |
|---|---|---|---|---|
| V18 | `e3d01a14` | `47ee7856` | 2026-06-02 | 插入 bal txn 改用 TVP |
| 19 | `915cd512` | `87b52b22` | 2026-06-02 | 所有 save 改用 TVP |
| V43 | `b2619987` | `16e213cd` | 2026-06-26 | `SaveLeaveDataAsync()` 內的 `isResetLeaveDaysTaken` |
| V66 | `51b030bb` | `c3ca858d` | 2026-09-29 | txn remark：`LBT_REMARK`（`Pro-Rata:` / `Termination:`），API 回傳 `remark` |

---
## 7. 年資、policy、forfeit 日期

| 版本 | grantAL | dev_net6 | 日期 | 摘要 |
|---|---|---|---|---|
| V41 | `f4a3e6cb` | `054c7e42` | 2026-06-24 | `YearDiff` 改為日數 / 365.25 |
| V42 | `7a1b15c2` | `594b7a08` | 2026-06-24 | `YearDiff` 改為日數 / 365.0（對齊 SQL）；max limit 加 `maxLimit > 0` |
| V47 | `43703cbb` | `7377334e` | 2026-07-20 | 年資改用 `SPI_YEAR_SERVICE_CAL_DATE` |
| V51 | `e254726f` | `813c25fb` | 2026-08-21 | `forfeit_dt` 為 null（1753-01-01）不當作到期；`IsValidSqlDate()` |
| V52 | `f2ca6edf` | `5f7d2af3` | 2026-08-24 | 開帳條件改為 `init_dt`、`next_init_dt` 都空，不再自動填 `expiry_dt` |
| V61 | `496361c0` | `6ed8689e` | 2026-09-15 | AL condition 和 employment type 不符時剔除，不派 0 天 |

---
## 8. Log

| 版本 | grantAL | dev_net6 | 日期 | 摘要 |
|---|---|---|---|---|
| V23 | `b95bfdc6` | `f1ba1a5f` | 2026-06-04 | add logs（同時誤 commit `Logs/*.txt`） |
| V24 | `220ca156` | `654f6a88` | 2026-06-04 | add logs |
| V26 | `309cb043` | `b87db222` | 2026-06-10 | reduce logs size：每人明細改為 Debug level |
| V48 | `be309346` | `3c92d073` | 2026-08-19 | log 加 staff ID |
| V57 | `5a7f9d71` | `8029fa74` | 2026-09-04 | log 到期但沒派假的 staff ID |
| V60 | `97449a34` | `a67584a4` | 2026-09-10 | log `cal_start_dt < execute date` 的 staff ID |
| V64 | `4a251fe7` | `932c9db3` | 2026-09-18 | log leave cycle 更新（`RollLeaveCycle()`） |
| V65 | `4800ade3` | `d095d9bc` | 2026-09-22 | log 不再寫同工姓名 |
