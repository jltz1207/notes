---
title: 系統怎樣揀同工的 leave policy
aliases:
  - determineLeaveRankPolicyApplied
  - getLvPolicy
  - GetSuitableLeavePolicy
tags:
  - skh
  - hrmis2
  - hress
  - leave
created: 2026-11-12
related:
  - "[[01-policy-and-rank]]"
  - "[[02-policy-columns]]"
  - "[[annual-leave-schedule-job]]"
---

# 系統怎樣揀同工的 leave policy

## TL;DR

- 兩邊都是：由同工的 rank 找出所有 leave rank，再按條件篩到剩一條，取它的 policy。
- **mbx AL job**：用「上個月 15 號」時的 rank，按 employ type、full / part time、年資篩選（`determineLeaveRankPolicyApplied()`）。
- **mbx 請假**（HR 在 `applyLeave.aspx` 代同工申請）：`LeaveBO.getLvPolicy()`，8 次 fallback，但 SQL 沒有比較 leave rank 的 employ type / full / part time，實際只分試用期。
- **HRESS**：用現時的 rank，由最精確到最寬鬆試 4 層（`5` = 全部），每層先試「試用期後」的設定。平時用 `GetSuitableLeavePolicy()`；`getLvPolicy()` 只在 grant 特別假期時用。

---

## 1. leave rank 的篩選條件

| 條件 | `HRM_LR_LEAVE_RANK` 欄位 | 對同工的哪一欄 |
|---|---|---|
| rank | `LR_GRA_SEQ_NUM` | `HRM_SAC_STAFF_ACTION_CHANGE.SAC_DEST_OBJ_ID`（`sac_action_type = 'G'`） |
| leave type | `LR_LT_SEQ_NUM` | 要計的假期 |
| employ type | `LR_SPI_EMPLOY_TYPE` | `SPI_EMPLOYMENT_TYPE`；`5` = 全部 |
| full / part time | `LR_SPI_WORK_TIME_TYPE` | `SPI_FULL_PART_TIME`；`5` = 全部 |
| 年資 | `LR_HAS_SERVICE`、`LR_START_SYMBOL` / `LR_START_YEAR`、`LR_END_SYMBOL` / `LR_END_YEAR` | 由 `spi_year_service_cal_date` 計 |
| 試用期 | `LR_PROB_ENABLE` | `SPI_PROB_END_DATE`（HRESS 才用） |

<br/>

> **employ type 和 full / part time 是甚麼**
>
> employ type 是同工的聘用類別（長工 / 合約），存在 `HRM_SPI_STAFF_PERSONAL_INFO.SPI_EMPLOYMENT_TYPE`；leave rank 那邊對應 `HRM_LR_LEAVE_RANK.LR_SPI_EMPLOY_TYPE`。full / part time 是同一個模式。
>
> 值（MVC-HR `HR.Core/Const/DataConst.cs:59-71`、`:155-156`）：
>
> **employ type**（`SPI_EMPLOYMENT_TYPE` / `LR_SPI_EMPLOY_TYPE`）
>
> | 值 | 常數 | 意思 |
> |---|---|---|
> | 380 | `Permanent` | 長工 |
> | 381 | `Contract` | 合約 |
> | 385 | `NonContinuous` | 非連續性受僱；註解寫 "for Kwong Yum Only"，SKH 應該用不到 |
> | 5 | `EmployTypeAll` | 只在 `HRM_LR_LEAVE_RANK` 用，代表「全部 employ type 都適用」 |
>
> **full / part time**（`SPI_FULL_PART_TIME` / `LR_SPI_WORK_TIME_TYPE`）
>
> | 值 | 常數 | 意思 |
> |---|---|---|
> | 400 | `FullTime` | 全職 |
> | 401 | `PartTime` | 兼職 |
> | 5 | `FullPartTimeAll` | 只在 `HRM_LR_LEAVE_RANK` 用，代表「全職和兼職都適用」 |
>
> - **在揀 policy 時的作用**：同一個 rank、同一種假，可以按 employ type 用不同的 policy（例如長工和合約的年假日數不同）；leave rank 設成 `5` 就不分。
> - 未查證：380 / 381 的中文名稱是按常數名稱翻譯的，沒有查 code table 的描述；employ type 是 code table 類別 `CodeTable.CatId.EmploymentType = 100000008`（`DataConst.cs:281`），DB 實際有哪些值未查。

**年資的符號**（`HRConstant.LeaveRankSymbolSKH`，`HRConstant.cs:608`）：

| 值 | 名稱 | 意思 |
|---|---|---|
| 1 | `Empty` | 這一邊不設限 |
| 2 | `Less` | `<` |
| 3 | `LessEqual` | `<=` |

- 例如 `LR_START_SYMBOL = 3`、`LR_START_YEAR = 10`、`LR_END_SYMBOL = 2`、`LR_END_YEAR = 20` → 10 ≤ 年資 < 20（示意）。
- `LR_HAS_SERVICE = 'F'` 時不看年資。

---

## 2. mbx

mbx 有兩處揀 policy：每月的 AL schedule job（<u>Section 2.1</u>），以及 HR 在 mbx 代同工請假（<u>Section 2.2</u>）。

---
### 2.1 AL schedule job

主要在 `determineLeaveRankPolicyApplied()`（`LeaveScheduledJob.cs:509`）。

> **怎樣揀**：在 `HRM_LR_LEAVE_RANK` 裏找，拿它的欄位和同工在 `HRM_SPI_STAFF_PERSONAL_INFO` 的欄位比較。

1. **定基準日**：AL 用「排程日的上一個月 15 號」，例如 2026-06-01 的 job 用 2026-05-15（`getStaffLeavePolicyList()`，`SqlDataProvider.cs:24345`）。
2. **取基準日那天的 rank**：`sac_action_type = 'G'`、`SAC_EFFECTIVE_DATE <= 基準日`，而且 `SAC_DEST_DATE` 是 null 或 `>= 基準日`（`getStaffLeaveRank()` `:24250`、`getStaffLeavePolicy()` `:24460`）。
3. **篩出候選的 leave rank 和 policy**：rank 和 leave type 相同；policy 用 `lr.LR_LP_POLICY_NUM = lp.LP_POLICY_NUM` 連接，沒有篩 `LP_CURRENT_FLAG` 或生效日。
4. **按 employ type、full / part time 篩**（`getStaffRankModelEmploymentType()` `:649`、`getStaffRankModelWorkTimeType()` `:665`）：

   `LR` = `HRM_LR_LEAVE_RANK`，`SPI` = `HRM_SPI_STAFF_PERSONAL_INFO`：

   | | employ type | full / part time |
   |---|---|---|
   | 保留條件 | `LR` 的 = `SPI` 的，或 `LR` 的 = `5`（全部） | `LR` 的 = `SPI` 的，或 `LR` 的 = `5`（全部） |

   - 和 HRESS 不同：不是一層一層試，而是「相同」和「`5`」一次過都保留，沒有優先次序。
   - 不看試用期。
5. **按年資揀**：`servedYear = YearDiff(NextExecDate, servedDate)`，用 start / end symbol 比較。
6. **取 policy**：符合的 leave rank，用 `lp.seqNum == lr.policyNumber` 找 policy，即 `LP_SEQ_NUM` = `LR_LP_POLICY_NUM`。
   - 有多條 leave rank 符合時，loop 會一直覆蓋 `ss.AppliedLeavePolicy`，最後一條勝出。
7. **找不到**：log `cannot determine the leave policy`，這個同工這個月不會派假。

- SL 例外：直接用第一個 policy（`ss.LeavePolicies[0]`）。

> **甚麼時候跑**：

| 甚麼時候 | 呼叫位置 |
|---|---|
| 每月 1 日的 AL schedule job | `LeaveScheduledJob.execute()` → `determineLeaveRankPolicyApplied()`（`LeaveScheduledJob.cs:116`），在 `getLeaveRank()`、`getLeavePolicy()` 之後，`filter()`、`grantLeave()` 之前 |

- 揀到的 policy 放在 `ss.AppliedLeavePolicy`，之後 `grantLeave()`、`handleNewBalance()` 用它的 `initEntitleDays`、`forfeitPeriod` 等（見 [02-policy-columns.md](02-policy-columns.md) <u>Section 2</u>）。

---
### 2.2 請假（`applyLeave.aspx`）

HR 在 mbx `wcFramework/HR/Personnel/applyLeave.aspx` 申請時，用 `LeaveBO.getLvPolicy()` 揀 policy。

- 寫法和 HRESS 的 `getLvPolicy()`（<u>Section 3.2</u>）幾乎一樣。

> **怎樣揀**：

1. **入口**：`LeaveBO.createLeaveAppDetail()`（`LeaveBO.cs:852`）Step 3 → `getLvPolicyList(ltSeqNum, spiSeqNum, DateTime.Now)`（`:718`）。基準日是申請當天（`DateTime.Now`），不是放假那天。
2. **讀同工資料**：`getLvPolicy()`（`LeaveBO.cs:668`）先讀同工的 `SPI_EMPLOYMENT_TYPE`、`SPI_FULL_PART_TIME`。
3. **8 次 fallback**：按以下次序呼叫 `SqlDataProvider.getLvPolicy()`（`:3594`），找到就停：

   參數 = C# 傳入 SQL 的 `@employType` / `@fullPartTime` / `@isProbation`（同工的 `SPI_*` 值或 `5`）；`LR` = `HRM_LR_LEAVE_RANK`，`SPI` = `HRM_SPI_STAFF_PERSONAL_INFO`：

   | 次序 | employ type | full / part time | 試用期 |
   |---|---|---|---|
   | 1 | 參數 = `SPI` 的（一定成立） | 參數 = `SPI` 的（一定成立） | `Y`：`LR_PROB_ENABLE = 'Y'` 而且 `SPI_PROB_END_DATE` < 申請日 |
   | 2 | 同上 | 同上 | `N`：不看試用期 |
   | 3–4 | 參數 = `5`（一定成立） | 參數 = `SPI` 的 | `Y` → `N` |
   | 5–6 | 參數 = `SPI` 的 | 參數 = `5` | `Y` → `N` |
   | 7–8 | 參數 = `5` | 參數 = `5` | `Y` → `N` |

4. **SQL 的條件**
>（完整 SQL 見 <u>Section 3.2</u>：和 HRESS 相同，只是 `from` 用 view `V_HRM_SPI_STAFF_PERSONAL_INFO`）：
   - 現時的 rank：`sac_action_type = 'G' and SAC_CUR_RECORD = 'T' and SAC_DEST_DATE is null`。
   - `LR_LT_SEQ_NUM` = 申請的假。
   - 年資：`spi_year_service_cal_date` 計到申請日，用 start / end symbol 比較。
   - `@isProbation = 'Y'` 時，只取 `LR_PROB_ENABLE = 'Y'` 而且已過試用期（`SPI_PROB_END_DATE < @applyDt`）。
5. **取 policy**：找不到 → "No suitable leave policy is found."；找到就取第一行 `lpList[0]`，再用它檢查 SL 最少天數、證明文件、最少服務月數。

<br/>

> [!note] SQL 沒有比較 leave rank 的 employ type / full / part time
>
> ```sql
> and (@employType = spi.SPI_EMPLOYMENT_TYPE or @employType = 5)
> and (@fullPartTime = spi.SPI_FULL_PART_TIME or @fullPartTime = 5)
> ```
>
> - 參數是和**同工自己**的 `SPI_*` 比較，沒有用 `lr.LR_SPI_EMPLOY_TYPE` / `lr.LR_SPI_WORK_TIME_TYPE`：參數 = 同工的值一定相等，參數 = `5` 一定成立。
> - 所以 8 次之中 employ type、full / part time 兩欄永遠成立，**實際只有試用期 `Y` / `N` 有分別**；同一個 rank、同一種假的 leave rank 不會按長工 / 合約、全職 / 兼職分開。
> - SQL 沒有 `ORDER BY`，多於一行符合時，`lpList[0]` 是哪一行視乎 DB 回傳次序。
> - 影響（推論，未用 DB 實測）：如果某個 rank 的 AL 按長工 / 合約設定了不同 policy，HR 在 mbx 代同工請假時可能揀錯。

---

## 3. HRESS

HRESS 有兩個揀 policy 的 function：
1. `GetSuitableLeavePolicy()` 是平時用的
2. `getLvPolicy()` 只在 **grant 特別假期**那條路

---
### 3.1 `GetSuitableLeavePolicy()`（平時用）

**`GetSuitableLeavePolicy()`**（`LeaveService.cs:1942`）

> **怎樣揀**：在 `HRM_LR_LEAVE_RANK` 裏找，拿它的欄位和同工在 `HRM_SPI_STAFF_PERSONAL_INFO` 的欄位比較。

1. **取同工現時的 rank**：`_movementRepo.GetCurrentRankMovement()`（`LeaveService.cs:1938`）。
2. **篩出候選的 leave rank**：rank 和 leave type 相同，而且 `LR_DT_EFFECT <= today`，按生效日由新到舊排。
3. **由最精確到最寬鬆試 4 層，找到就停**：

   `LR` = `HRM_LR_LEAVE_RANK`，`SPI` = `HRM_SPI_STAFF_PERSONAL_INFO`：

   | 次序 | employ type | full / part time |
   |---|---|---|
   | 1 | `LR` 的 = `SPI` 的 | `LR` 的 = `SPI` 的 |
   | 2 | `LR` 的 = `5`（全部） | `LR` 的 = `SPI` 的 |
   | 3 | `LR` 的 = `SPI` 的 | `LR` 的 = `5`（全部） |
   | 4 | `LR` 的 = `5`（全部） | `LR` 的 = `5`（全部） |

   - 每層如果已過試用期，先試 `LR_PROB_ENABLE = 'Y'` 的設定，再試其他。
4. **按年資揀一條**：年資由 `ServiceYearCalculationDate` 計到今日，一年當 365 日（`FilterByServiceYear()`）。
5. **取 policy**：`_leavePolicyRepo.Get(result.PolicyNum)`，即以 `LP_SEQ_NUM` 取。

<br/>

>**甚麼時候跑**：

| 甚麼時候 | 呼叫位置 | 用 policy 做甚麼 |
|---|---|---|
| 同工提交請假申請 | `CreateLeaveApplication()` Step 3（`LeaveService.cs:762`），由 `HomeController.ApplyLeave()` 呼叫 | 找不到 → 報錯「找不到假期政策!」；決定要不要證明文件（`IsNeedSupportDoc`、`DaysForSupprtDoc`） |
| 申請頁計建議天數 | `GetSuggestLeave()`（`:211`），由 `HomeController.GetSuggestLeaveAjax()`（`:1077`）呼叫 | 計建議天數 |
| 取消請假、加回結餘 | `RestoreLeaveBalance()`（`:4226`） | 取 `MaxLimitDay` |
| HR 後台月結 | `GetStaffMonthEndCalculation()`（`:4672`），由 `HRMIS.Web` `CalMonthEndBalance` → `GetMonthEndCalCollection()` 呼叫 | 月結計算 |
| 同工看自己的假期 / 結餘 | `ShowLeaveViewModel`（`HRss.Web/Model/Home/ShowLeaveViewModel.cs:59`，`ShowLeave()` 建立）、`GetLeaveBalanceAjax()`（`HomeController.cs:3051`） | 每種假揀一個 policy 顯示 |

- 這張單：LD 2189669 是一般 AL 申請，走 `CreateLeaveApplication()` → 用 `GetSuitableLeavePolicy()`，不會用 `getLvPolicy()`。

---
### 3.2 `getLvPolicy()`（grant 特別假期）

**`getLvPolicy()`**（`LeaveService.cs:271`）→ `LeaveAppRepository.getLvPolicy()`（SQL）

- 用現時的 rank：`sac_action_type = 'G' and SAC_CUR_RECORD = 'T' and SAC_DEST_DATE is null`。
- 年資用申請日計：`DATEDIFF(day, spi_year_service_cal_date, @applyDt) / 365.0`。
- 由最精確到最寬鬆試，找到就停：

參數 = C# 傳入 SQL 的 `@employType` / `@fullPartTime` / `@isProbation`（同工的 `SPI_*` 值或 `5`）；`LR` = `HRM_LR_LEAVE_RANK`，`SPI` = `HRM_SPI_STAFF_PERSONAL_INFO`：

| 次序 | employ type | full / part time | 試用期 |
|---|---|---|---|
| 1 | 參數 = `SPI` 的（一定成立） | 參數 = `SPI` 的（一定成立） | `Y`：`LR_PROB_ENABLE = 'Y'` 而且 `SPI_PROB_END_DATE` < 申請日 |
| 2 | 同上 | 同上 | `N`：不看試用期 |
| 3–4 | 參數 = `5`（一定成立） | 參數 = `SPI` 的 | `Y` → `N` |
| 5–6 | 參數 = `SPI` 的 | 參數 = `5` | `Y` → `N` |
| 7–8 | 參數 = `5` | 參數 = `5` | `Y` → `N` |

<br/>

> **甚麼時候跑**：

| 甚麼時候 | 呼叫位置 |
|---|---|
| grant 特別假期，或申請日已過 balance 到期日、要用新的 balance | `grantDaysAuto()`（`:585`），條件：申請日 > balance 到期日，或 policy `IsRule1Inuse = "T"` |
| grant 時寫 txn | `insertLvBalTxnSpecifiedDtSet()`（`:357`），由 `grantDaysAuto()`（`:682`）呼叫 |
| grant / forfeit 時同工完全沒有 balance | `createLvBal()`（`:442`），取 AL policy |
| 沒有人呼叫 | `hasLeavePolicy()`（`:480`） |

- `grantDaysAuto()` 本身在申請特別假期時 grant（`:894`），以及批核 / 取消時 forfeit（`:1199`、`:1505`、`:1677`、`:1807`、`:1840`）。

<br/>

---
#### `HR.Infrastructure/LeaveAppRepository.cs:43`（`getLvPolicy()`）：

```sql
select lp.*
from HRM_SPI_STAFF_PERSONAL_INFO spi
-- 現時的 rank
inner join HRM_SAC_STAFF_ACTION_CHANGE sac on spi.SPI_SEQ_NUM = sac.SAC_SPI_SEQ_NUM and sac.sac_action_type = 'G' and SAC_CUR_RECORD = 'T' and SAC_DEST_DATE is null
inner join HRM_LR_LEAVE_RANK lr on sac.SAC_DEST_OBJ_ID = lr.LR_GRA_SEQ_NUM
inner join HRM_LP_LEAVE_POLICY lp on lr.LR_LP_POLICY_NUM = lp.LP_POLICY_NUM
where spi.spi_seq_num = @spiSeqNum
and lr.LR_LT_SEQ_NUM = @lvType
-- employ type、full / part time：參數和 spi 自己比較，沒有用 lr.LR_SPI_EMPLOY_TYPE / lr.LR_SPI_WORK_TIME_TYPE
and (@employType = spi.SPI_EMPLOYMENT_TYPE or @employType = 5)
and (@fullPartTime = spi.SPI_FULL_PART_TIME or @fullPartTime = 5)
-- 試用期：唯一有用 lr 的條件
and ((@isProbation = 'N') or (lr.LR_PROB_ENABLE = @isProbation and spi.SPI_PROB_END_DATE < @applyDt))
-- 年資：1 = 不設限，2 = <，3 = <=
and ((lr.LR_HAS_SERVICE = 'F') or ( lr.lr_has_service = 'T' and
(
( (lr.LR_START_SYMBOL = 1 and lr.LR_END_SYMBOL = 1 )) or
( (lr.LR_START_SYMBOL = 1 and lr.LR_END_SYMBOL = 2 and DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 < lr.lr_end_year)) or
( (lr.LR_START_SYMBOL = 1 and lr.LR_END_SYMBOL = 3 and DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 <= lr.lr_end_year)) or

( (lr.LR_START_SYMBOL = 2 and lr.LR_END_SYMBOL = 1 and lr.lr_start_year < DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0)) or
( (lr.LR_START_SYMBOL = 2 and lr.LR_END_SYMBOL = 2 and lr.lr_start_year < DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 and DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 < lr.lr_end_year)) or
( (lr.LR_START_SYMBOL = 2 and lr.LR_END_SYMBOL = 3 and lr.lr_start_year < DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 and DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 <= lr.lr_end_year)) or

( (lr.LR_START_SYMBOL = 3 and lr.LR_END_SYMBOL = 1 and lr.lr_start_year <= DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0)) or
( (lr.LR_START_SYMBOL = 3 and lr.LR_END_SYMBOL = 2 and lr.lr_start_year <= DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 and DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 < lr.lr_end_year)) or
( (lr.LR_START_SYMBOL = 3 and lr.LR_END_SYMBOL = 3 and lr.lr_start_year <= DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 and DATEDIFF(day, spi.spi_year_service_cal_date, @applyDt)/365.0 <= lr.lr_end_year))
)
))
-- 沒有 order by
```

> [!note] 實際上 employ type / full / part time 沒有作用
> `LeaveAppRepository.getLvPolicy()` 的 SQL 和 mbx 一樣，只拿參數和同工自己的 `SPI_EMPLOYMENT_TYPE` / `SPI_FULL_PART_TIME` 比較，沒有用 `LR_SPI_EMPLOY_TYPE` / `LR_SPI_WORK_TIME_TYPE`，也沒有 `ORDER BY`。所以上表 8 次實際只分試用期 `Y` / `N`（見 <u>Section 2.2</u>）。`GetSuitableLeavePolicy()`（<u>Section 3.1</u>）就有正確比較 `LeaveRank.EmployType` / `FullPartTime`。


---

## 4. 兩邊的分別

| | mbx AL job | HRESS |
|---|---|---|
| 用哪個 rank | 基準日（上個月 15 號）有效的 rank | 現時的 rank（`SAC_CUR_RECORD = 'T'`） |
| 年資計到 | `NextExecDate` | 今日（`GetSuitableLeavePolicy()`）/ 申請日（`getLvPolicy()`） |
| 試用期 | 不看 | 先試「試用期後」的設定 |
| employ type / full / part time 是 `5` | 和「相同」一次過保留，沒有優先次序；多條符合時最後一條勝出 | 一層一層試，先精確後 `5` |
| policy 用哪欄對 | SQL 用 `LP_POLICY_NUM`，程式再用 `LP_SEQ_NUM` 比較 | `getLvPolicy()` 用 `LP_POLICY_NUM`；`GetSuitableLeavePolicy()` 用 `LP_SEQ_NUM` |

> [!note] 推論，未查證
> - mbx 新增 policy 時 `LP_SEQ_NUM` = `LP_POLICY_NUM`（見 [01-policy-and-rank.md](01-policy-and-rank.md) <u>Section 3</u>），所以兩欄混用平時不會出問題；如果 DB 有兩欄不相等的舊資料，兩邊可能揀到不同的 policy。
> - 兩邊揀 policy 的條件不完全一樣，同一個同工在 mbx 和 HRESS 可能用不同的 policy（例如試用期剛完、或剛調 rank 時），未實測。
