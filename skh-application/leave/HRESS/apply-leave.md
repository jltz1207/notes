---
title: HRESS 申請假期的流程
aliases:
  - HRESS apply leave
  - CreateLeaveApplication
tags:
  - skh
  - hress
  - leave
created: 2026-11-13
related: ["[[02-leave-application-tables]]", "[[03-how-policy-is-chosen]]", "[[hrmis2-vs-hress]]"]
---

# HRESS 申請假期的流程

## TL;DR

- 同工在 HRESS 的 ApplyLeave 頁按呈交 → `HomeController.ApplyLeave()` → `LeaveService.CreateLeaveApplication()`。
- `CreateLeaveApplication()` 依次做：驗證 → 揀 policy → （特別假期）自動派假 → 分段（breakdown）→ 檢查結餘 → 讀附件 → 寫 DB → 發通知。
- 申請時**不扣結餘**：只寫 `LD`、`LDB`、`LAF`（和附件），狀態是 Pending。要到批核才扣 `bal` / `overflow_bal`。
- 例外：沒有第一層批核人（`Level1ApprSeqNum == -1`）時，申請即批核，當場扣結餘。
- 例子：LD 2189669（2026-05-13 申請，AL 2026-05-28 至 06-01，5 天）。
- 程式碼：`MVC-HR`（branch `master_net66`，`dc8810c2`），`HR.Service/LeaveService.cs`、`HRss.Web/Controllers/HomeController.cs`。

---
## 1. 呼叫鏈

```text
ApplyLeave 頁按呈交（LD 2189669：AL 2026-05-28 至 06-01）
  → HomeController.ApplyLeave()                    HomeController.cs:849
      → LeaveService.CreateLeaveApplication()      LeaveService.cs:719
          → 驗證、揀 policy                         Step 1-4
          → grantDaysAuto()                        特別假期才有（婚假、產假等）
          → GetBreakdownBalAL()、GenBreakdownDayTaken()   Step 5 分段
          → CheckBalanceAL()                       Step 6 檢查結餘
          → 讀附件
          → CreateDatabaseRecord()                 Step 7
              → SaveLeaveAppInfo()                 寫 LD、LDB、LAF、附件
      → SendLeaveNotificaton()                     通知批核人
```

- 任何一步 `throw new Exception(...)`，`CreateLeaveApplication()` 會 catch，把訊息放進 `errMsg` 回傳，頁面用 `ViewBag.Message` 彈出。
- 回傳的 `errMsg` 是空字串才算成功，controller 才會發通知。

---
## 2. 驗證（Step 1-4）

`CreateLeaveApplication()` `:743-916`，按次序：

| 檢查 | 不通過時的訊息 |
|---|---|
| 結束日不可早於開始日 | 假期結束日期不可早於假期開始日期! |
| `LeaveHour` > 0 | 假期數目必須為大於0及於合理範圍! |
| Step 1：和其他申請重疊（`IsLeaveOverlap()`） | 你所申請的時段已有其他假期! |
| Step 2：性別和 leave type 相符（`IsSexMatch()`） | 你的性別與是項假期不符! |
| Step 3：找到 policy（`GetSuitableLeavePolicy()`） | 找不到假期政策! |
| Step 3a：入職滿 `AllowMinMonthValue` 個月（policy 有設才查） | 是項假期必須於 N 個月前通知! |
| 最少單位（`MinUnit`）、遞增單位（`IncUnit`） | `MinUnit` / `LeaveDaysMustStartFrom` 的訊息 |
| 兼職（`FullPartTime == 401`）申請 AL：最少 12 小時，而且要是 12 小時的倍數（`:788-811`） | `PartTimeMinUnit` |
| 擬返回工作日期不可早於結束日期 | 擬返回工作崗位日期不可早於假期結束日期! |
| policy `SickRequireDay > 0` 時不准在 HRESS 申請 | 病假申請失敗，請聯絡人力資源部門 |
| 產假：預產期（`SpecifiedDt`）要在假期內；policy `IsAffectPayroll = 'T'` 時入職週數要 ≥ `MatWeek` | 預產期於假期之前! / `ContactHRDirectly` |
| 病假：policy `IsSickRequire = 'T'` 時最少日數 | 病假必須滿 N 日才可申請! |
| 有第一層批核人（`HRM_LEAVE_APPROVER`） | 系統找不到第一層督導審批，請與人力資源部聯絡。 |

- Step 3 揀 policy 的方法見 [../leave-policy/03-how-policy-is-chosen.md](../leave-policy/03-how-policy-is-chosen.md) <u>Section 3.1</u>。
- policy `IsNeedSupportDoc = 'T'` 而且申請時數 ≥ `DaysForSupprtDoc` × 24 時，`LD` 標記需要證明文件（不會擋申請）。

**特別假期自動派假**（`:835-895`）

- 婚假、產假、Jury Leave、恩恤假、侍產假：先呼叫 `grantDaysAuto(..., "grant", false)`（`:894`），按這次申請的天數派假（`LBT_TXN_TYPE = 100000009`）。
- `isSave = false`，所以這時只在 memory 計好 balance 和 txn；寫 DB 在 Step 7 之後（`:1181-1189`）。
- 之後任何一步出錯，產假 / 侍產假會呼叫 `grantDaysAuto(..., "forfeit")` 把派了的假 forfeit 掉（`:1197-1203`）。
- AL 不走這一段。

---
## 3. 分段（Step 5）

`:919-971`。先拿 balance（特別假期用剛派的 `grantedBal`，否則讀 `HRM_LEAVE_BALANCE`；找不到就報「找不到假期結餘!」，`:923`），再按 leave type 分段：

| Leave type | `Balance` 類分段（扣哪一份結餘） | `Taken*` 類分段（按年度） |
|---|---|---|
| AL | `GetBreakdownBalAL()` `:2139` | `GenBreakdownDayTaken()` `:2473` |
| SL | `GenBreakdownBalSL()` `:2414` | `GenBreakdownDayTakenSL()` `:2581` |
| 產假 | 沒有 | `GenBreakdownDayTaken()` |
| 其他 | 沒有；先 `CheckOtherLeave()` `:3385` | `GenBreakdownDayTaken()` |

- AL 的分段原則：先用快到期那份（`bal`），用完才扣下一份（`overflow_bal`）。詳見 [../leave-tables/02-leave-application-tables.md](../leave-tables/02-leave-application-tables.md) <u>Section 2</u>。
- 分段只是放在 memory 的 list，Step 7 才寫進 `HRM_LDB_LEAVE_DETAIL_BREAKDOWN`。

**例子：LD 2189669 的 `Balance` 類分段**

| 段 | `LDB_REF_INIT_DATE` | 應該 | 實際 |
|---|---|---|---|
| 1 | 2026-06-01（`forfeit_dt` → `bal`） | 3.75 天 | 2 天 |
| 2 | 2027-06-01（`next_forfeit_dt` → `overflow_bal`） | 1.25 天 | 3 天 |

- 第 1 段少了 1.75 天，令 `bal` 剩下 1.75 天，2026-06-01 被 forfeit。
- 原因推論是計時數時扣了日曆假期，未查證（見 [../AL/03-annual-leave-forfeit.md](../AL/03-annual-leave-forfeit.md)）。

---
### 3.1 `GetBreakdownBalAL()` <u>LeaveService.cs:2139</u>

> `GetBreakdownBalAL()` 主要是拿 **同工在表單呈交的申請**，和 **HRM_LEAVE_BALANCE 那一行** 比較。另外還用到 policy、pending 的 LDB 和假期日曆。

把一張 AL 申請拆成 `Balance` 類分段：每一段扣哪一份年假（`bal` / `overflow_bal`）、扣多少小時。只計算，不寫 DB。

<br/>

**(a) 用到的四個日期**

以 LD 2189669 申請時（2026-05-13）的 balance 為例（由 `forfeit_dt` 和 forfeit period 12 個月推算）：

```mermaid
gantt
    title LD 2189669 申請時的 balance（日期推算）
    dateFormat YYYY-MM-DD
    axisFormat %Y
    section 日期
    2024-06 init_dt                       :milestone, m0, 2024-06-01, 0d
    2025-06 next_init_dt                  :milestone, m1, 2025-06-01, 0d
    2026-06 forfeit_dt                    :milestone, m2, 2026-06-01, 0d
    2027-06 next_forfeit_dt               :milestone, m3, 2027-06-01, 0d
    section bal
    累積 init_dt 至 next_init_dt          :a1, 2024-06-01, 2025-06-01
    forfeit period 仍可用 forfeit_dt 到期          :a2, 2025-06-01, 2026-06-01
    section overflow_bal
    累積 next_init_dt 至 forfeit_dt       :b1, 2025-06-01, 2026-06-01
    變成新的 bal next_forfeit_dt 到期      :b2, 2026-06-01, 2027-06-01
    section 申請
    LD 2189669 2026-05-28 至 06-01        :crit, c1, 2026-05-28, 2026-06-02
```

- `bal`：2024-06 至 2025-06 累積，forfeit period 內仍可用，2026-06-01（`forfeit_dt`）到期。
- `overflow_bal`：2025-06 至 2026-06 累積，2026-06-01 換年後變成新的 `bal`，2027-06-01 到期。
- 紅色那條是申請，剛好跨過 `forfeit_dt`，所以是 Case D。

<br/>

**(b) 開始前**

-  Leave Balance 的 `next_init_dt`、`forfeit_dt`、`next_forfeit_dt` 任何一個是 null 就報錯（`:2143`）。
- 先加總兩份年假各自 pending 中的時數（`curPendingHour`、`nextPendingHour`）。
- **可用 `bal`** = `bal` − `curPendingHour`（下面都用這個）。

<br/>

> **`curPendingHour` 是甚麼**
>
> 同工**已申請、未批核**的 AL 中，打算扣 `bal`（舊年假）的時數總和（`:2162`）。
>
> - **為甚麼要減**：申請時不扣 balance，批核才扣（`DeductLeaveBalance()`，`:4099`），所以 `bal` 仍包括 pending 申請「預留」的時數；不減的話，同一份結餘可以重複申請。
> - **怎樣計**：`GetPendingBreakDownLeaveHour()`（`:2850`）→ `GetPendingBreakdowns()`（`:2827`），在 `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` 加總符合以下條件的 `LeaveHour`：
>
> | 條件 | 意思 |
> |---|---|
> | AL、同一個同工 | — |
> | `RefInitDate == forfeit_dt` | 扣 `bal` 那一段 |
> | `Category == Balance`（100000000） | `Balance` 類分段 |
> | `LeaveDetailStatus == Pending` | 未批核；cancel processing 不計 |
>
> - `nextPendingHour` 一樣，只是 `RefInitDate == next_forfeit_dt`，即扣 `overflow_bal` 的部分。
> - LD 2189669 自己的 LDB 要到 `CreateDatabaseRecord()` 才寫入，不會計進自己的 `curPendingHour`。
> - 下面例子用「可用 `bal` = 90 小時」，即假設 2026-05-13 時沒有其他 pending 而扣 `bal` 的 AL 申請（`curPendingHour` = 0），未查證。

<br/>

**(c) 按申請日期分情況**（由上至下，符合第一個就停）

| Case | 申請日期 | 分段 | 扣哪一份 |
|---|---|---|---|
| — | policy `LP_ACCUM_12_MONTHS != 'T'`（`:2183`） | 一段 | `bal` |
| A | **整張申請**在 `next_init_dt` 之前（`:2193`） | 一段 | `bal` |
| B | 跨 `next_forfeit_dt`（`:2201` 前半） | 一或兩段 | 見 (d) |
| C | **整張申請**在 forfeit period 內（`:2201` 後半） | 一或兩段 | 見 (d) |
| D | 跨 `forfeit_dt`（`:2290`） | 兩段 | 見 (e) |
| E | **整張申請**在 `forfeit_dt` 之後（`:2395`） | 一段 | `overflow_bal` |

- 「扣哪一份」由 ref（`LDB_REF_INIT_DATE`）決定：ref = `forfeit_dt` 扣 `bal`，ref = `next_forfeit_dt` 扣 `overflow_bal`。
- 條件原文：B 是 `LeaveOn < next_forfeit_dt < LeaveUntil`；C 是 `next_init_dt < LeaveOn` 而且 `LeaveUntil < forfeit_dt`。

<br/>

**(d) Case B / C：先看可用 `bal` 夠不夠**（`:2204-2289`）

| 情況 | 第 1 段 | 第 2 段 |
|---|---|---|
| 可用 `bal` ≥ 申請時數 | **整張申請**，扣 `bal` | 沒有 |
| 不夠，policy 准預支（`IsAllowAdvanceLeave = 'T'`） | 開始至 `next_init_dt` 前一日 17:00，扣 `bal` | `next_init_dt` 09:00 至結束，**也扣 `bal`** |
| 不夠，不准預支 | 開始至「用完可用 `bal` 那天」（`CalcLeaveEndDate()`），扣 `bal` | 餘下時數，扣 `overflow_bal` |

- 最後一行就是 code 註解 "consume the current balance first"（`:2257`）。
- 可用 `bal` ≤ 0 時，第 1 段不寫，整張申請都在第 2 段。

<br/>

**(e) Case D：跨 `forfeit_dt`，看 `IsRestrictForfeit`**（`:2290-2394`）

| `IsRestrictForfeit` | 第 1 段（扣 `bal`） | 第 2 段（扣 `overflow_bal`） |
|---|---|---|
| `'T'`，准預支 | 開始至 `forfeit_dt` 前一日 17:00 | 餘下時數 |
| `'T'`，不准預支 | 同上；但時數 > 可用 `bal` 時，縮短到「用完可用 `bal` 那天」 | 餘下時數 |
| `'F'`（`:2362-2368`） | 開始至 `forfeit_dt` 當日 17:00；時數 ≥ 可用 `bal` 時，縮短到「用完可用 `bal` 那天」 | 餘下時數 |

- `'T'` = 嚴格按日期：`forfeit_dt` 當日或之後的日子一定扣 `overflow_bal`。
- `'F'` = 盡量先用完 `bal`：連 `forfeit_dt` 當日也可以扣 `bal`。
- 「縮短」的做法：先用 `CalcLeaveEndDate()` 按可用 `bal` 推出結束日，再用 `CalcLeaveHour()` 按日期重新計第 1 段的時數。
- 第 2 段時數 = 申請總時數 − 第 1 段，所以兩段加起來一定等於申請總時數。
- 第 2 段的開始：第 1 段在 17:00 結束就由下一日 09:00 開始，否則由同一時間開始（半日假）。

<br/>

**(f) 例子：LD 2189669（2026-05-28 至 06-01，5 天 = 120 小時）**

```text
可用 bal = 90 小時（3.75 天）
Case D，假設 IsRestrictForfeit = 'F'
  1. 開始至 2026-06-01 17:00 = 120 小時 ≥ 90 → 要縮短
  2. CalcLeaveEndDate(2026-05-28, 90 小時) → 推出結束日
  3. CalcLeaveHour(2026-05-28, 結束日)     → 只得 48 小時（2 天）   ← 問題在這裏
  4. 第 2 段 = 120 − 48 = 72 小時（3 天）
結果：bal 扣 2 天（應該 3.75 天），overflow_bal 扣 3 天（應該 1.25 天）
```

- 第 2、3 步的結果不一致：按 90 小時推出的結束日，重新計只得 48 小時，所以 `bal` 少扣了 1.75 天，到 2026-06-01 被 forfeit。

<br/>

> [!note] 推論，未查證
> - `IsRestrictForfeit = 'F'`、`CalcLeaveHour()` 扣了日曆假期，都未查證。
> - (d) 准預支那一行，兩段的 ref 都是 `forfeit_dt`（`:2227`、`:2231`），照 code 寫，未測試。
> - `:2201` 的條件用 `next_forfeit_dt`，不是 `next_init_dt`。申請跨 `next_init_dt` 但未到 `forfeit_dt` 時，似乎所有條件都不成立，不會產生分段。和這張 ticket 無關，未測試。

---
### 3.2 `GenBreakdownDayTaken()`<u>LeaveService.cs:2473</u>

把申請按「年度」切開，產生 `Taken` 類分段，用來計每個年度已放了多少假。不影響扣哪一份結餘。

**(a) 整體流程**

```csharp
// LeaveService.cs:2473 GenBreakdownDayTaken()（簡化，只留邏輯）
breakdowns = new List<LeaveDetailBreakDown>();
int[] categories = { TakenFiscalYear, TakenCurrPeriod };   // 100000001, 100000002

for (int i = 0; i < 2; i++)                 // 跑兩次，每次產生一類
{
    // 1. 決定這一次用哪個年度
    if (i == 0)                             // TakenFiscalYear：系統年度
    {
        currInitDt = leaveSysEnv.CurrentInitDate;   // HRM_LV_SYSTEM_ENV.LV_CUR_INIT_DATE
        nextInitDt = leaveSysEnv.NextInitDate;      // HRM_LV_SYSTEM_ENV.LV_NEXT_INIT_DATE
    }
    else                                    // TakenCurrPeriod：同工自己的年度
    {
        currInitDt = leaveBal.InitDate;             // init_dt
        nextInitDt = (AL) ? leaveBal.NextInitDate   // next_init_dt
                          : currInitDt.AddYears(1); // 其他假：init_dt + 1 年
    }
    lastInitDt = currInitDt.AddYears(-1);   // 上一個年度的開始日

    // 2. 按申請日期分 Case A–F，產生 1 或 2 段（見下表）
    // 3. 每段用 InitDayTakenBreakdown(leaveApp, categories[i], ...) 建立，加進 breakdowns
}
return 0;                                   // 出錯時 catch，breakdowns = null，return -1
```

- 第 1 次的 `currInitDt` / `nextInitDt` 是 null 時當作 `DateTime.MinValue`；`currInitDt` 是 `MinValue` 時 `lastInitDt` 也是 `MinValue`（`:2507`）。

<br/>

**(b) 兩次用的年度**（`:2485-2506`）
| 類 | 年度由哪天開始 | 誰的 |
|---|---|---|
| `TakenFiscalYear` | 由 `HRM_LV_SYSTEM_ENV.LV_CUR_INIT_DATE` 到 `LV_NEXT_INIT_DATE` | 全公司同一個年度 |
| `TakenCurrPeriod` | **AL**：balance 的 由 `init_dt` 到 `next_init_dt`；<br/> **其他假**：由 `init_dt` 到 `init_dt` + 1 年 | 每個同工各自不同 |

<br/>

**(c) 按申請日期分情況**（每一次都一樣，由上至下，符合第一個就停）

> TakenFiscalYear 和 TakenCurrPeriod **各自用自己的年度去判斷 Case A–F**，所以「一段」或「兩段」也是**各自決定的，互不影響**。

-  AL: 一個leave details 最多 6 行

| Case | 條件 | 分段 | ref（`LDB_REF_INIT_DATE`）≈ 開始日 |
|---|---|---|---|
| A | **整張申請** 在 `currInitDt` 之前：`LeaveUntil < currInitDt`（`:2510`） | 一段（**整張申請**） | `lastInitDt` |
| B | 跨 `currInitDt`：`LeaveOn < currInitDt < LeaveUntil`（`:2516`） | 兩段 | `lastInitDt` / `currInitDt` |
| C | **整張申請** 在年度內：`currInitDt < LeaveOn` 而且 `LeaveUntil < nextInitDt`（`:2534`） | 一段（**整張申請**） | `currInitDt` |
| D | 跨 `nextInitDt`：`LeaveOn < nextInitDt < LeaveUntil`（`:2540`） | 兩段 | `currInitDt` / `nextInitDt` |
| E | **整張申請** 在 `nextInitDt` 之後：`nextInitDt < LeaveOn`（`:2558`） | 一段（**整張申請**） | `nextInitDt` |
| F | 以上都不是（`:2564`） | 一段（**整張申請**） | `nextInitDt` |

<br/>

> **ref 欄是甚麼**：這一行 LDB 的 `LDB_REF_INIT_DATE` 會填哪個日期，表示這一段屬於哪個年度（用該年度的開始日代表）。
>
> | 值 | 意思 | `TakenFiscalYear`（第 1 次） | `TakenCurrPeriod`（第 2 次） |
> |---|---|---|---|
> | `lastInitDt` | 上一個年度的開始日 | `LV_CUR_INIT_DATE` − 1 年 | `init_dt` − 1 年 |
> | `currInitDt` | 這個年度的開始日 | `LV_CUR_INIT_DATE` | balance 的 `init_dt` |
> | `nextInitDt` | 下一個年度的開始日 | `LV_NEXT_INIT_DATE` | AL：`next_init_dt`；其他假：`init_dt` + 1 年 |
>
> 例子（示意：`currInitDt` = 2026-04-01）：
>
> | Case | 寫進 `LDB_REF_INIT_DATE` | 記在 |
> |---|---|---|
> | A | 2025-04-01 | 上一年度 |
> | B | 第 1 行 2025-04-01、第 2 行 2026-04-01 | 前半上一年度，後半這個年度 |
> | C | 2026-04-01 | 這個年度 |
> | D | 第 1 行 2026-04-01、第 2 行 2027-04-01 | 前半這個年度，後半下一年度 |
> | E | 2027-04-01 | 下一年度 |
>
> - 要計「2026-04-01 那個年度放了多少假」，找 `LDB_REF_INIT_DATE` = 2026-04-01 的行加起來就可以。

<br/>

**(d) 切兩段時怎樣計（Case B、D）**

以 Case B 為例（`:2516-2531`），Case D 把 `currInitDt` 換成 `nextInitDt`：

| 段 | 開始 | 結束 | 時數 | ref |
|---|---|---|---|---|
| 1 | `LeaveOn` | `currInitDt` 前一日 17:00 | `CalcLeaveHour(LeaveOn, 結束)` | `lastInitDt` |
| 2 | `currInitDt` 09:00 | `LeaveUntil` | 總時數 − 第 1 段 | `currInitDt` |

- 第 1 段時數用 `CalcLeaveHour()`（`:2864`）按日期重新計，第 2 段用減數，所以兩段加起來一定 = 申請總時數。
- 天數 = 時數 ÷ 24（`InitDayTakenBreakdown()` `:4468`）。

<br/>

**(e) 每一段的其他欄位**（`InitDayTakenBreakdown()` `:4468` → `InitBreakdown()`）

- 同工、leave type、狀態（`LeaveDetailStatus` = 申請的狀態）、`LDB_CAT` 都**抄自申請**。
- 一段（**整張申請**）的情況：日期、天數、時數直接抄申請的。
- 兩段的情況：用上表 (d) 的日期和時數。

<br/>

**(f) 一些邊界情況（照 code 推論，未測試）**

- 條件全部用 `<`，沒有 `<=`。申請的時間有 09:00 / 17:00，而 init date 是 00:00，所以一般不會剛好相等。
- 申請橫跨整個年度（同時跨 `currInitDt` 和 `nextInitDt`）：先符合 Case B，只切成兩段，`nextInitDt` 之後的日子仍算在 `currInitDt` 那段。
- Case F 是後備：只有 A–E 的 `<` 都沒有包括的情況才會到，例如開始或結束剛好等於 `currInitDt` / `nextInitDt`。這時**整張申請**記在 `nextInitDt`。

<br/>

**(g) 和 `GetBreakdownBalAL()` 的分別**

- 這裏的 ref 是年度的開始日（init date），不是 `forfeit_dt`；只用來統計，不扣結餘。
- 不看結餘，也不看 pending，只按日期切。
- 用途：HRESS 顯示結餘時，用 `TakenFiscalYear` 而且 ref = `LV_CUR_INIT_DATE` 的分段計「今年已放」（`LeaveBalanceViewModel.cs:105`）。意思見 [../leave-tables/02-leave-application-tables.md](../leave-tables/02-leave-application-tables.md) <u>Section 2.3</u>。

<br/>

**例子：LD 2189669 的 `TakenCurrPeriod`（推論）**

- 申請時（2026-05-13）balance 的 `init_dt` = 2024-06-01、`next_init_dt` = 2025-06-01（由 `forfeit_dt` = 2026-06-01 和 forfeit period 12 個月推算）。
- 2026-05-28 在 `next_init_dt` 之後 → Case E，一段，ref = 2025-06-01。
- `TakenFiscalYear` 那段要看 `HRM_LV_SYSTEM_ENV` 當時的日期，未查。

---
## 4. 檢查結餘（Step 6）

`:974-1021`。AL 用 `CheckBalanceAL()`（`:3026`），SL 用 `CheckBalanceSL()`（`:3208`），其他用 `CheckBalance()`（`:3322`）。

AL 的做法：

1. 先加總同一份結餘裏還在 pending 的分段時數（`GetPendingBreakDownLeaveHour()` `:2850`），避免同一份結餘被兩張申請重複用。
2. 每一段比較：
   - ref = `forfeit_dt`：`bal` < 這段時數 + pending → 不夠。
   - ref = `next_forfeit_dt`：`overflow_bal` < 這段時數 + pending → 不夠。
3. 不夠時：
   - policy `IsAllowAdvanceLeave = 'T'`：准預支；`IsShowWarningForAdvanceLeave = 'T'` 時帶出 policy 的中文警告。
   - 否則報錯：「剛過去年度之假期結餘不足」（`:3098`）或「下年度之假期結餘不足」（`:3132`）。

- `ForfeitDate` 或 `NextForfeitDate` 是 null 會直接報錯（例如新同工還未跑過 AL schedule job）。

---
## 5. 讀附件

`:1023-1158`

- 只准 `.jpeg`、`.jpg`、`.png`、`.bmp`、`.pdf`，並檢查檔案 signature（任何一種准許格式的 signature 都可以）。
- 每個檔案最大 5MB。
- 檔名改成 GUID，寫進 `LD` 的 `Attachment`，多個用逗號分隔。
- 檔案內容讀進 memory（`LeaveAttachmentModel`：檔名、content type、`Data`），Step 7 寫進 `HRM_LEAVE_ATTACHMENT`，不存到硬碟。

---
## 6. 寫 DB（Step 7）

`CreateDatabaseRecord()`（`:3449`）先決定是否即批，再由 `SaveLeaveAppInfo()`（`:3728`）在同一個 transaction 裏寫入。

| | 有第一層批核人（一般情況） | 沒有（`Level1ApprSeqNum == -1`） |
|---|---|---|
| `LD_STATUS` | 2 Pending | 1 Approved |
| `LDB` 狀態 | Pending | Approved |
| `LAF` | 一行，level 1，Pending，送給第一層批核人 | 一行，Approved |
| 扣結餘 | 不扣 | 當場 `DeductLeaveBalance()`（`:3484`），並寫 `LBT` |
| `LAT` | 不寫 | 寫 |
| 通知 | `App4Approval`（通知批核人） | `AppApproved` |

寫入的表（`SaveLeaveAppInfo()`，任何一步失敗就 rollback）：

1. `HRM_LD_LEAVE_DETAIL`：申請本身，`LD_SEQ_NUM` 由 `GetandUpdateTableSeqNum()` 取號。
2. `HRM_LDB_LEAVE_DETAIL_BREAKDOWN`：`Balance` 類和 `Taken*` 類的分段。
3. `HRM_LAF_LEAVE_APPR_FLOW`：第一層批核步驟。
4. 即批時才有：`HRM_LBT_LEAVE_BAL_TXN`、`HRM_LAT_LEAVE_APP_TXN`、`HRM_LEAVE_BALANCE`。
5. 有附件時：`HRM_LEAVE_ATTACHMENT`。

- 各表的欄位見 [../leave-tables/02-leave-application-tables.md](../leave-tables/02-leave-application-tables.md)。
- LD 2189669 是一般情況：申請時只寫了 LD、LDB、LAF，批核後才扣 `bal` 2 天、`overflow_bal` 3 天。

---
## 7. 發通知

回到 `HomeController.ApplyLeave()`（`:866` 之後）：

- `errMsg` 為空而且通知類型不是 `None`，就呼叫 `SendLeaveNotificaton()`（`:887`）。發送失敗只會提示「注意:未能發出通知」，申請照樣成功。
- 成功後頁面彈出「假期已成功呈交」。

> [!note] 未查證
> - `Level1ApprSeqNum` 從哪裏來（表單揀，還是由 `HRM_LEAVE_APPROVER` 帶出），未看 `ApplyLeaveViewModel.SetLeaveApp()`。
> - `LeaveHour` 是前端計好傳上來，還是 server 計，未查。
> - 特別假期 `grantDaysAuto()` 只看了開頭，派假和 forfeit 的細節未逐行看。
