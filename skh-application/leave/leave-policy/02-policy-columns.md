---
title: HRM_LP_LEAVE_POLICY 的主要欄位
aliases:
  - leave policy columns
  - LP_FORFEIT_PERIOD
  - LP_INIT_ENTITLE_DAYS
tags:
  - skh
  - hrmis2
  - hress
  - leave
created: 2026-11-12
related:
  - "[[01-policy-and-rank]]"
  - "[[03-how-policy-is-chosen]]"
  - "[[annual-leave-schedule-job]]"
---

# HRM_LP_LEAVE_POLICY 的主要欄位

## TL;DR

- `HRM_LP_LEAVE_POLICY` 有 60 多個欄位，大部分只給某幾種假用（例如 `LP_SICK_*` 只給 SL）。
- AL schedule job 只用 6 個：`LP_INIT_ENTITLE_DAYS`、`LP_FORFEIT`、`LP_FORFEIT_PERIOD`、`LP_ACCUM_12_MONTHS`、`LP_NO_LIMIT`、`LP_MAX_LIMIT`。
- 欄位名稱和 property 名稱來自 MVC-HR `HR.Core/Entity/LeavePolicy.cs`。

---

## 1. 基本資料

| 欄位 | Property | 意思 |
|---|---|---|
| `LP_SEQ_NUM` | `Id` | primary key |
| `LP_POLICY_NUM` | `PolicyNum` | policy 號碼，`HRM_LR_LEAVE_RANK.LR_LP_POLICY_NUM` 用它連接；mbx 新增時 = `LP_SEQ_NUM` |
| `LP_POLICY_NAME` | `Name` | policy 名稱 |
| `LP_SUB_LEAVE_TYPE` | `LeaveType` | leave type。註解：名字叫 sub type，但 v1.0 和 v2.0 都當 leave type 用 |
| `LP_DT_EFFECT` / `LP_DT_EXPY` | `EffectiveOn` / `EffectiveUntil` | 生效日 / 到期日 |
| `LP_CURRENT_FLAG` | `IsCurrent` | 是否現行 |
| `LP_STATUS` | `Status` | 狀態 |

---

## 2. AL 用的欄位

| 欄位 | Property（mbx 的名稱） | 意思 | 用在哪裏 |
|---|---|---|---|
| `LP_INIT_ENTITLE_DAYS` | `InitialEntitlementDay`（`initEntitleDays`） | 一年派多少天 | 每月 accrual = 這個 ÷ 12，取 4 位小數（`AlScheduledJobSkh.cs:81`） |
| `LP_FORFEIT` | `Forfeit`（`foreit`） | 會不會 forfeit（`T` / `F`） | `handleNewBalance()` 決定怎樣計四個日期（`LeaveScheduledJob.cs:238`） |
| `LP_FORFEIT_PERIOD` | `ForfeitPeriod`（`forfeitPeriod`） | 寬限期月數 | `forfeit_dt` = `next_init_dt` + 這個月數（`LeaveScheduledJob.cs:251`） |
| `LP_ACCUM_12_MONTHS` | `IsAccumulate12Months`（`accumulated12Months`） | `T` 時才走 `bal` / `overflow_bal` 和到期 forfeit 的邏輯 | `AlScheduledJobSkh.cs:88` |
| `LP_NO_LIMIT` / `LP_MAX_LIMIT` | `IsMaxLimit` / `MaxLimitDay`（`noLimit` / `maxLimit`） | 結餘上限（天） | `noLimit == "T"` 而且 `maxLimit > 0` 時，`bal` 超過上限的部分即時 forfeit（`AlScheduledJobSkh.cs:175-178`） |
| `LP_RESTRICT_FORFEIT_INTERCEPT` | `IsRestrictForfeit` | 未查 | HRESS breakdown 用（`GetBreakdownBalAL()`） |
| `LP_ALLOW_ADVANCED_LEAVE` | `IsAllowAdvanceLeave` | 可否預支假期 | HRESS 申請時用 |

**例子：staff no. 004916 的每月 accrual**

- txn 的 accrual 是 1.6667 天（例如 `5360345`，2026-11-01）→ 20 ÷ 12 = 1.66666… → 取 4 位小數 = 1.6667，所以 `LP_INIT_ENTITLE_DAYS` 應該是 20。
- 2026-06-01 那次是 1.6663 天（`5265452`）：`adjust()` 把第 12 個月改成 20 − 前 11 個月的總和 = 20 − 11 × 1.6667 = 1.6663，令一年剛好 20 天（`LeaveScheduledJob.cs:336-369`）。

> [!note] 推論，未查證
> 這個同工的 `LP_INIT_ENTITLE_DAYS` = 20、`LP_FORFEIT_PERIOD` = 12 是從 txn 和日期推算的，沒有直接查 policy。

---

## 3. 其他欄位（按用途分）

| 用途 | 欄位 |
|---|---|
| 入職 / 離職當月怎樣計 | `LP_CALC_RULE`、`LP_CALC_JOIN_DAY`、`LP_CALC_RESIGN_DAY` |
| 按年資加假（rule 1） | `LP_ADD_INUSE_1`、`LP_YEAR_SERV_1`、`LP_ADD_TYPE_1`、`LP_YR_MN_UNIT_1`、`LP_PERIOD_1`、`LP_ADD_ENTITLE_DAYS_1`、`LP_NO_ADD_LIMIT_1`、`LP_ADD_LIMIT_1` |
| 特別假期（例如產假）有效期 | `LP_ADD_INUSE_1 = "T"` 時用 `start_dt` / `end_dt` 記錄（`LeaveService.cs:343-345`） |
| 證明文件 | `LP_SUP_DOC`、`LP_DAY_REQ_SUPPDOC` |
| 影響糧單 | `LP_AFFECT_PAYROLL_1`、`LP_PAYROLL_RATIO_1`、`LP_AFFECT_PAYROLL_2`、`LP_PAYROLL_RATIO_2` |
| SL | `LP_SICK_OVERFLOW`、`LP_SICK_INITIAL_MONTH`、`LP_SICK_INITIAL_ENTITLEMENT`、`LP_SICK_FULL_WEEK`、`LP_SICK_ENTITLMENT`、`LP_SICK2_*`、`LP_SICK_REQUIRE*` |
| 產假 | `LP_MAT_PAID`、`LP_MAT_WEEK`、`LP_MONTH_BEFORE`、`LP_MONTH_AFTER` |
| 提示 | `LP_ALERT`、`LP_ALERT_DAYS`、`LP_SHOW_ADV_WARNING`、`LP_WARNING_MSG_ENG`、`LP_WARNING_MSG_CHI` |
| 已不用 | `LP_EXCLUE_RULE_1`（註解：Java 版找不到輸入畫面）、`LP_OVERFLOW` / `LP_OF_POLICY_NUM`（註解：v1.0 nested policy，SKH 沒有用） |

- 這一節只按欄位名稱分類，個別意思未逐一查證。
