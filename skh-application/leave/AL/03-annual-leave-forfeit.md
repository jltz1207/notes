---
title: Forfeit AL（年假過期作廢）
aliases:
  - Forfeit AL
  - 年假 forfeit
tags:
  - skh
  - hrmis2
  - hr
  - annual-leave
created: 2026-11-11
related: ["[[01-annual-leave-init-date]]"]
source: "Ticket #LOG/IT/046787"
---

# Forfeit AL（年假過期作廢）

## TL;DR

- Forfeit AL 就是「過期作廢的年假」：一份年假有使用期限，到了 forfeit date 還沒用完的部分，系統會自動清掉，不能再用。

---
## 1. 在這個系統的運作

每一份年假都有一個使用期，系統記錄兩個日期：

- **init date**：這份年假開始可以使用的日期
- **forfeit date**：使用期限，過了這天就作廢

這兩個日期怎樣計算，見 [01-annual-leave-init-date.md](01-annual-leave-init-date.md)。簡單來說，init date 取入職月份的 1 號，所以分界日因人而異；這個同工在 6 月入職，分界就是每年 6 月 1 日。

「一份年假」是一個年度（init date 起 12 個月）每月派的 accrual 加起來，不是每個月各算一份。

以黎應銳的情況為例（數字是 Vicky 在 email 裡說的）：

| 項目 | 數值 |
|---|---|
| 使用期 | 2024-06-01 至 2026-06-01 |
| 年假額 | 20 天 |
| 期內已用 | 18.25 天 |
| 2026-06-01 被 forfeit | **1.75 天** |

到了 forfeit date（這個同工是每年 6 月 1 日），排程 `SCHEDULE_JOB_AL_SKH` 會做兩件事：

1. 入新一個月的 AL accrual，即 transaction type `100000000`（這一步每月 1 日都會做）
2. 把剛到期那份年假的剩餘清零，記一筆 Forfeit transaction，即 type `100000003`

HR 截圖中那一列列「2026-06-01 Forfeit 1.75」、「2019-06-01 Forfeit 4.75」，就是每年這個 job 寫進去的紀錄。0 表示那年到期時剛好用完。

---
## 2. 為甚麼請假要做 breakdown

同一個時間，同工手上可能同時有兩份年假：

- 舊的一份，快到期（ref 2026-06-01）
- 新的一份（ref 2027-06-01）

同工請假時，系統要決定扣哪一份。合理的做法是**先扣快到期的那份**，盡量不讓假期作廢。breakdown 表 `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` 的 `LDB_REF_INIT_DATE` 欄位，就是記錄每段假扣的是哪一份。

---
## 3. 和這張單的關係

同工 5/28–6/1 請了 5 天假，當時舊年假還有 3.75 天（90 小時）：

- **正常情況**：3.75 天扣舊年假，1.25 天扣新年假，6/1 沒有東西要 forfeit。
- **實際情況**：HRESS 計算 breakdown 時出錯，舊年假只扣了 2 天，新年假扣了 3 天。舊年假剩下的 3.75 − 2 = **1.75 天**在 6/1 被 job 當作過期清掉，和 HR 看到的 forfeit 數字一致。

出錯的地方在 HRESS（`MVC-HR` 的 `HR.Service/LeaveService.cs`）：

- `CalcLeaveEndDate` 把 90 小時算成 06-01 01:00，不是 quarter 時間點（應該是 05-31 15:00）。
- `CalcLeaveHour` 計算第 1 段時扣了 calendar 的假期，但申請的 5 天沒有扣，所以少扣的部分被推到新年假那邊。

所以同工說「有按期限前申請，不應有 forfeit」，他說得對。問題出在系統的 breakdown 分配錯誤，不是同工遲了請假。

> [!note] 推論，未查證
> - 「先扣快到期那份」是從 HRESS `GetBreakdownBalAL` 的邏輯推斷出來的。程式碼註解寫著 "Consume the current balance first"。至於 SKHWC 的正式年假政策，例如可以保留多久，要以 HR 的規定為準，未查證。
> - 要得出「第 1 段 2 天」，AL 的 calendar 在 2026-05-28 至 2026-06-01 之間要有 1 天假期（很可能是 05-31 星期日），未在 `HRM_HOLIDAY_CALENDAR` 查證。
