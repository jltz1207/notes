---
title: AL 排程（SCHEDULE_JOB_AL_SKH）
aliases:
  - SCHEDULE_JOB_AL_SKH
  - AL schedule job
  - 年假排程
tags:
  - skh
  - hrmis2
  - annual-leave
created: 2026-11-12
related:
  - "[[annual-leave-init-date]]"
  - "[[annual-leave-forfeit]]"
  - "[[hrm-leave-balance]]"
---

# AL 排程（SCHEDULE_JOB_AL_SKH）

## TL;DR

- `每月 1 日跑一次`（txn 的 `cre_dt` 多數是當日 04:30，2026-11-01 是 04:00），程式在 mbx（`MsgBox.HR`）。
- 每次做四件事：
  1. 為每個同工派一個月的 AL accrual
  2. 到了 `forfeit_dt` 的同工：forfeit 舊年假、換年
  3. 新同工：計算 init date（`handleNewBalance()`）
  4. 全部在同一個 transaction 寫回 DB
- 寫入的表：`HRM_LEAVE_BALANCE`（AL 那行）、`HRM_LBT_LEAVE_BAL_TXN`（accrual / forfeit 紀錄）、`HRM_SC_SCHEDULE_CONTROL`（排程狀態）。

---

## 1. 呼叫鏈

| 層 | 檔案 | 做甚麼 |
|---|---|---|
| ① 入口 | `wcFramework/HR/service/executeScheduleJob.aspx.cs:55` | `case SCHEDULE_JOB_AL_SKH`：讀排程狀態，建立 `LeaveScheduledJob(lastStatus, new AlScheduledJobSkh())` |
| ② 排程控制 | `MsgBox.HR/Sys/bo/ScheduledJob.cs` → `doJob()` | 檢查是否要跑、標記狀態、呼叫 `execute()`、更新下次執行日 |
| ③ 通用流程 | `MsgBox.HR/Sys/bo/LeaveScheduledJob.cs` → `execute()` | 讀同工資料、呼叫 SKH 規則、`handleNewBalance()`、`saveChange()` |
| ④ SKH 規則 | `MsgBox.HR/Sys/bo/AlScheduledJobSkh.cs` | `filter()` 選同工、`grantLeave()` 派 accrual 和 forfeit |
| ⑤ 寫 DB | `MsgBox.HR/data/SqlDataProvider.cs:25352` → `saveLeaveUpdatingCollection()` | 一個 transaction 內 update balance、insert txn |

> [!note] 未查證
> 誰去呼叫 `executeScheduleJob.aspx`（例如 Windows Task Scheduler），repo 裡看不到。

---

## 2. 排程控制（`ScheduledJob.doJob()`）

排程狀態存在 `HRM_SC_SCHEDULE_CONTROL`，每個 job 一行（`SC_BATCH_JOB_ID = 'SCHEDULE_JOB_AL_SKH'`）：

| 欄位 | 意思 |
|---|---|
| `SC_DT_NEXT_EXEC` | 下次執行日（程式裡的 `NextExecDate`） |
| `SC_DT_LAST_EXEC` | 上次執行時間 |
| `SC_STATUS` | waiting / processing / failed |

步驟：

1. **`hasToRun()`**：狀態要是 waiting 或 failed，而且 `NextExecDate` 不遲於現在，否則不跑。
2. **`initProcessStatus()`**：狀態改成 processing。
3. **`execute()`**：見 <u>Section 3</u>。
4. **`endProcessStatus()`**：
   - 有錯 → 狀態改成 failed，`NextExecDate` 不變（下次會重跑同一個月）。
   - 成功 → 狀態改回 waiting，`NextExecDate` 推到下一期。

- AL job 只跑一次就停（`once = true`）；只有 Kong Yum 的 job 會連續補跑，最多 7 次。

---

## 3. 主流程（`LeaveScheduledJob.execute()`）

| 步驟 | 程式 | 做甚麼 |
|---|---|---|
| 1 | `isResetLeaveDaysTaken()` | `NextExecDate` 到了全域的 `nextInitDate` → 全域 init date 加 1 年，並重設「已用年假」（`acc_bal`） |
| 2 | `getStaffListFromLvBalance()` 等 | 讀在職、有 balance 的同工，以及他們的 balance、最後一筆 txn、rank、policy |
| 3 | `AlScheduledJobSkh.filter()` | 只留下這個月還沒派、而且上個月 15 號或之前入職的同工 |
| 4 | `AlScheduledJobSkh.grantLeave()` | 派 accrual（<u>Section 5</u>）；到了 `forfeit_dt` 的做 forfeit 和換年（<u>Section 4</u>） |
| 5 | `handleNewBalance()` | 新同工（`init_dt == next_init_dt`）計算四個日期（<u>Section 6</u>） |
| 6 | `adjust()` | 只在 leave type 的 adjust flag 是 `N` 時跑（rounding） |
| 7 | `saveChange()` | 寫 DB（<u>Section 7</u>） |

- 所有改動先放在記憶體的 `LeaveUpdatingCollection`，第 7 步才一次過寫入。
- 第 4 步先於第 5 步：新同工第一次派 accrual 時日期還未計算，會走「No Forfeit Period」分支直接加進 `bal`（推論，從程式碼讀出）。

---

## 4. forfeit（`AlScheduledJobSkh.grantLeave()`）

>- **forfeit (過期)**：到了 `forfeit_dt`，舊 `bal` 用不完的部分被清走，記一筆 `LBT_TXN_TYPE = 100000003`。
>   - 例子：2026-06-01 forfeit 1.75 天。
>- 另外有一種「超過上限」的 forfeit，見 <u>Section 4.3</u>。
>- accrual（每月派假）見 <u>Section 5</u>。

<br/>

---

### **怎樣判斷要 forfeit**：
- `grantLeave()` 要三個條件都成立（`AlScheduledJobSkh.cs:88-91`）。
- 1、2 決定**走不走「分兩份 + 到期 forfeit」的邏輯**，3 決定**這個月是否到期**。

| # | 條件 | Code |
|---|---|---|
| 1 | policy `LP_ACCUM_12_MONTHS = 'T'` | `:88` |
| 2 | `init_dt != next_init_dt`，即不是剛入職、日期還未計好的同工 | `:88` |
| 3 | 排程日 ≥ `forfeit_dt` | `:91` |

<br/>

> **1. policy `LP_ACCUM_12_MONTHS = 'T'`**

```csharp
if ((ss.AppliedLeavePolicy.accumulated12Months == "T") && ...)
```

- leave policy 的開關，表示年假有累積期，到期要 forfeit。
- `'T'`：分兩份（`bal` / `overflow_bal`），到 `forfeit_dt` 清走舊 `bal`。
- `'F'`：走 `else`（`:145` "No Forfeit Period"），不按日期 forfeit；但仍可能因超過上限 forfeit（<u>Section 4.3</u>）。

<br/>

> **2. `init_dt != next_init_dt`**

```csharp
&& (!ss.LeaveBalance.annualLeaveInitDate.Equals(ss.LeaveBalance.annualLeaveNextInitDate))
```

- 新同工剛建立時所有日期都 = 入職日（見 [../HRMIS2/create-staff-leave.md](../HRMIS2/create-staff-leave.md) <u>Section 3</u>），還沒有真正的 `forfeit_dt`。
- `execute()` 裏 `grantLeave()` 先跑（`LeaveScheduledJob.cs:137`），`handleNewBalance()` 後跑（`:143`）。新同工第一次跑 job：
  1. `grantLeave()` 見兩個日期相等，走 `else`，不會 forfeit。
  2. `handleNewBalance()` 再計好四個日期（見 <u>Section 6</u>）。
- 下一次跑 job 日期已不同，才開始判斷 forfeit。
- `updateStaffLeaveBalance` 重設了日期的同工也一樣（見 [../HRMIS2/create-staff-leave.md](../HRMIS2/create-staff-leave.md) <u>Section 4</u>）。

<br/>

> **3. 排程日 ≥ `forfeit_dt`**

```csharp
if (lastStatus.NextExecDate >= originalBalance.annualLeaveForfeitDate)
```

- `lastStatus.NextExecDate`：**這次處理的排程日**（`HRM_SC_SCHEDULE_CONTROL.SC_DT_NEXT_EXEC`，每月 1 號）。
- `originalBalance.annualLeaveForfeitDate`：跑 job 前的 `forfeit_dt`。
- 用 `>=`，排程日剛好 = `forfeit_dt` 那次就 forfeit。例子：`forfeit_dt` = 2026-06-01，2026-06-01 那次 job forfeit 了 1.75 天。

<br/>

> **合起來**

| 1 | 2 | 3 | 結果 |
|---|---|---|---|
| F | — | — | 不按日期 forfeit |
| T | 日期相等（新同工） | — | 不 forfeit，之後 `handleNewBalance()` 計日期 |
| T | 日期不同 | 未到 | 不 forfeit，只派 accrual（<u>Section 5</u>） |
| T | 日期不同 | 到了 | forfeit 舊 `bal`，`overflow_bal` 變新的 `bal`，四個日期各加 1 年 |

<br/>

---

### 4.1 規則

到了 `forfeit_dt`（`:91-134`）：

1. 寫一筆 forfeit txn（`LBT_TXN_TYPE = 100000003`），天數 = 舊 `bal`。
   - 舊 `bal` 少於 12 小時（0.5 天）：forfeit 記 0，舊 `bal` 留到新的 `bal`。
2. 新的 `bal` = `overflow_bal` + 這個月的 accrual（+ 上面留下的零頭）。
   - 舊 `bal` 是負數時，負數也會帶過去。
3. `overflow_bal` = 0。
4. 四個日期各加 1 年。

---

### 4.2 會改動哪些紀錄

- **更新** `HRM_LEAVE_BALANCE` 原有那一行的 `bal`、`overflow_bal` 和四個日期，規則見 <u>Section 4.1</u>
- **新增** `HRM_LBT_LEAVE_BAL_TXN` 的 forfeit 紀錄

兩者都要到 <u>Section 7</u> 才寫進 DB。

> **(a) 更新 `HRM_LEAVE_BALANCE`**：不會新增一行，每個同工的 AL 只有一行，只改它的數值。

| 情況 | `bal` | `overflow_bal` | 日期 |
|---|---|---|---|
| 到了 `forfeit_dt` | = `overflow_bal` + accrual **（取代舊 `bal`）** | = 0 | 四個日期加 1 年 |
| 超過上限（<u>Section 4.3</u>） | 減到 `maxLimit` | 不變 | 不變 |

<br/>

**例子（staff no. 004916，2026-06-01 換年）：**

| | 換年前 | 換年後 |
|---|---|---|
| `bal` | 1.75 天（2024 那份的剩餘） | 18.3337 + 1.6663 = **20 天** |
| `overflow_bal` | 18.3337 天 | 0 |
| `forfeit_dt` | 2026-06-01 | 2027-06-01 |

- 舊 `bal` 的 1.75 天沒有出現在換年後的任何一格，等於被減走了。

<br/>

---
> **(b) 四個日期甚麼時候更新**：只在到了 `forfeit_dt` 那個分支更新（`:130-133`），其他分支日期不變。

```csharp
init_dt         = next_init_dt;                // :130
next_init_dt    = next_init_dt.AddYears(1);    // :131
forfeit_dt      = next_forfeit_dt;             // :132
next_forfeit_dt = next_forfeit_dt.AddYears(1); // :133
```

**例子（staff no. 004916，2026-06-01 那次 run，forfeit period 12 個月）：**

| 欄位 | 換年前 | 換年後 |
|---|---|---|
| `init_dt` | 2024-06-01 | 2025-06-01 |
| `next_init_dt` | 2025-06-01 | 2026-06-01 |
| `forfeit_dt` | 2026-06-01 | 2027-06-01 |
| `next_forfeit_dt` | 2027-06-01 | 2028-06-01 |

- 換年前的日期由 `forfeit_dt` 和 forfeit period 推算，未查 DB。

**如果 run 之前 `init_dt` 已經是 2025-06-01**（`next_init_dt` 2026-06-01，`forfeit_dt` 2027-06-01）：

| 條件 | 結果 |
|---|---|
| `:91` 排程日 2026-06-01 ≥ `forfeit_dt` 2027-06-01 | 不成立，不 forfeit |
| `:136` 排程日 2026-06-01 > `next_init_dt` 2026-06-01 | 不成立，因為是 `>`，相等不算 |
| else | accrual 加進 `bal`，**四個日期不變** |

- 這張單 2026-06-01 有 Forfeit 1.75 的紀錄，所以 run 之前 `init_dt` 是 2024-06-01，不是這個情況。
- 現在 DB 見到 `init_dt` = 2025-06-01，是 2026-06-01 那次 run 更新後的結果。

**日期不會按 policy 重新計**

- `:132-133` 只是把舊的 `next_forfeit_dt` 移前一格，再加 1 年，沒有用 policy 的 `forfeitPeriod`。
- 所以之後在 policy 改 forfeit period，已經存在的日期不會跟著改。
- 會按 `next_init_dt + 12 + forfeitPeriod` 重新計的是 `forfeitAnnualLeave()`（`:249-252`），但它已被註解掉，不會執行。

<br/>

---
> **(c) 新增 `HRM_LBT_LEAVE_BAL_TXN`**：每次 forfeit 都另記一筆交易紀錄。

| 紀錄 | `LBT_TXN_TYPE` | 何時建立 | `LBT_DAY` |
|---|---|---|---|
| forfeit（到期） | `100000003` | 排程日到了 `forfeit_dt` | 舊 `bal`；少於 12 小時記 0 |
| forfeit（超過上限） | `100000003` | 見 <u>Section 4.3</u> | 超出的天數 |

- 到期 forfeit 即使是 0 也會寫一筆，所以 HR 截圖每年 6 月都有一筆 forfeit，很多年是 0。

**例子（staff no. 004916，2026-06-01，`txn` sheet）**：

| `LBT_SEQ_NUM` | `LBT_TXN_TYPE` | `LBT_TXN_DATE` | `LBT_DAY` | `lbt_hour` | `cre_by` | `cre_dt` |
|---|---|---|---|---|---|---|
| 5265451 | 100000003（forfeit） | 2026-06-01 | 1.75 | 42 | SCHEDULE_JOB_AL_SKH | 2026-06-01 04:30:01 |

- `LBT_TXN_DATE` 一律是當月 1 號（`expectedTxn`），`cre_dt` 才是排程實際跑的時間。
- 同一次 run 的 accrual 紀錄見 <u>Section 5.4</u>。

---

### 4.3 超過上限的 forfeit

派完 accrual 之後（`:175`），不論有沒有到 `forfeit_dt` 都會檢查：

```csharp
if ((noLimit == "T" && maxLimit > 0) && (bal / 24M > maxLimit))
{
    forfeitedDay = bal / 24M - maxLimit;   // 超出的天數
    bal = maxLimit * 24M;                  // bal 減到上限
    // 記一筆 100000003，LBT_DAY = forfeitedDay
}
```

- 只看 `bal`，不看 `overflow_bal`。
- 日期不變。

> [!note] 未查證
> 在這張單的資料裡沒有見過這種 forfeit。條件寫的是 `noLimit == "T"`，名字看來和意思相反，只照程式碼寫，未查 policy 設定。

---

## 5. accrual（`AlScheduledJobSkh.filter()`、`grantLeave()`）

>- **accrual (派假)**：每月 1 日派的年假（全年的 1/12），記一筆 `LBT_TXN_TYPE = 100000000`。
>   - 例子：2026-07-01 至 2026-11-01 每月各派 1.6667 天。

<br/>

---

### 5.1 誰會派（`filter()`，`:29-49`）

```csharp
DateTime expectedTxn   = 排程日那個月的 1 號;              // :31，例如 2026-06-01
DateTime minJoinedDate = 排程日上一個月的 15 號;            // :32，例如 2026-05-15

if (expectedTxn > lastTxn && ss.joinedDate <= minJoinedDate)   // :43
    newList.Add(ss);
```

| 條件 | 意思 | 例子（2026-06-01 那次 run） |
|---|---|---|
| `expectedTxn > lastTxn` | 這個月還沒派過 | 最後一筆 accrual 是 2026-05-01 → 派 |
| `joinedDate <= minJoinedDate` | 上個月 15 號或之前入職 | 2026-05-15 或之前入職 → 派；2026-05-20 入職 → 不派 |

- `lastTxn` 是這個同工**最後一筆 accrual** 的 `LBT_TXN_DATE`（`getLastLeaveBalanceTxnDate()`，`SqlDataProvider.cs:24565`，只取 `LBT_TXN_TYPE = 100000000`、在職同工）。
- 所以同一個月重跑，已派過的同工會被跳過，不會重複派。
- 沒有被選中的同工，這個月不會派 accrual，也不會進 `grantLeave()`，所以也不會 forfeit。

<br/>

---

### 5.2 派多少（`:81-84`）

```csharp
decimal entitledDay  = decimal.Round(initEntitleDays / 12M, 4, MidpointRounding.AwayFromZero);   // :81
decimal entitledHour = entitledDay * 24M;                                                          // :84
```

- `initEntitleDays`：policy 的全年年假天數。
- 四捨五入到小數 4 位，例如 20 / 12 = 1.6667 天。
- 1 天 = 24 小時，所以 1.6667 天 = 40.0008 小時。

> [!note] 未查證
> 2026-06-01 那筆 accrual 是 1.6663 天（39.9912 小時），不是 1.6667。原因未查，可能和 <u>Section 3</u> 第 6 步的 `adjust()` 有關。

<br/>

---

### 5.3 放進哪一格（`:88-147`）

```csharp
if (accumulated12Months == "T" && init_dt != next_init_dt)
{
    if (NextExecDate >= forfeit_dt)          // :91  到了 forfeit_dt
        bal = overflow_bal + entitledHour + remainEntitledHour;   // 見 Section 4.1
    else if (NextExecDate > next_init_dt)    // :136 過了 next_init_dt
        overflow_bal += entitledHour;
    else                                     // :140 未過 next_init_dt
        bal += entitledHour;
}
else                                         // :145 No Forfeit Period
    bal += entitledHour;
```

| 排程日 | accrual 放進 |
|---|---|
| 未過 `next_init_dt`（當日也算） | `bal` |
| 過了 `next_init_dt`，未到 `forfeit_dt` | `overflow_bal` |
| 到了 `forfeit_dt` | 新的 `bal`（見 <u>Section 4.1</u>） |
| policy 沒有 forfeit，或新同工日期未計好 | `bal` |

- 用 `>`，排程日 = `next_init_dt` 那次仍然放進 `bal`，所以 `next_init_dt` 當日那一筆是舊那份的最後一筆。

<br/>

---

### 5.4 會改動哪些紀錄

> **(a) 更新 `HRM_LEAVE_BALANCE`**

| 情況 | `bal` | `overflow_bal` | 日期 |
|---|---|---|---|
| 未過 `next_init_dt`（當日也算） | + accrual | 不變 | 不變 |
| 過了 `next_init_dt`，未到 `forfeit_dt` | 不變 | + accrual | 不變 |

<br/>

> **(b) 新增 `HRM_LBT_LEAVE_BAL_TXN`**：每個經 `filter()` 選出的同工，每月一筆。

| 紀錄 | `LBT_TXN_TYPE` | `LBT_DAY` |
|---|---|---|
| accrual | `100000000` | 1/12 年假，例如 1.6667 |

**例子（staff no. 004916，2026-06-01，`txn` sheet）**：

| `LBT_SEQ_NUM` | `LBT_TXN_TYPE` | `LBT_TXN_DATE` | `LBT_DAY` | `lbt_hour` | `cre_by` | `cre_dt` |
|---|---|---|---|---|---|---|
| 5265452 | 100000000（accrual） | 2026-06-01 | 1.6663 | 39.9912 | SCHEDULE_JOB_AL_SKH | 2026-06-01 04:30:01 |

- 和 forfeit 那筆（5265451，<u>Section 4.2</u>）同一次 run 寫入。

---


## 6. 新同工計算四個日期（`handleNewBalance()`）≈ init date

AL 排程的 `handleNewBalance()` 重新計算四個日期。

- **怎樣認出要計算**：`init_dt == next_init_dt`。
  - 新增同工時, **四個日期都是入職日**，所以兩者相等。
  - 代表這行 `HRM_LEAVE_BALANCE` 是新建、日期還沒計算過的。
- **只會計一次**：`handleNewBalance()` 每月都會被呼叫，但只有 `init_dt == next_init_dt` 時才會改日期。
  - 計算過後 `next_init_dt` = `init_dt` + 1 年，兩者不再相等，之後每月都會跳過。
  - 之後日期只會在 `forfeit_dt` 那天由 `grantLeave()` 各加 1 年。
  - 例外：修改入職日時 `updateStaffLeaveBalance()` 把日期設回入職日，下一次排程會重新計算。

<br/>

  > **甚麼時候 `init_dt == next_init_dt`**：
  >
  > | 情況 | `init_dt == next_init_dt`？ | 原因 |
  > |---|---|---|
  > | 新建紀錄（`createStaffLeaveBalance()`） | 是 | 四個日期都設成入職日 |
  > | 已計算過的正常紀錄 | 否 | `next_init_dt` = `init_dt` + 1 年，換年時兩者一起加 1 年，差距不變 |
  > | 例外 1：日期被重設（`updateStaffLeaveBalance()`） | 是 | 把四個日期設回入職日，下一次排程會重新計算 |
  > | 例外 2：policy 沒有 forfeit | 一直是 | `else` 分支把四個日期都設成入職日，所以永遠相等 |
  >
  > 例外 1 的觸發點：
  >
  > - 修改同工的入職日（`viewStaffProfile.aspx.cs:2479`）。
  > - 新增同工時已經有 balance（`createStaff.aspx.cs:2739`），即重用舊紀錄，例如再入職（推論，未查證）。
  >
  > 所以 `init_dt == next_init_dt` 只會在「日期剛被設成入職日」時出現：新建紀錄或被重設之後；policy 沒有 forfeit 時則一直相等。

- **以甚麼為基準**：`cal_start_dt`，即入職日。
- **條件**：只有 policy 有 forfeit（`foreit == "T"`）時才這樣計；沒有 forfeit 的情況見 <u>Section 6.4</u>。

---
### 6.1 逐行解釋

- 以下用例子逐行解釋（`HR_LV_NEWJOIN_SPLIT` 假設是 15）：

**(a) `init_dt`：這一份年假從哪天開始計** -> <u>改 `HRM_LEAVE_BALANCE` 的 `init_dt` 欄位 </u>

只看入職日的「日」，跟 15 比較：

| 入職日 | 「日」 | 跟 15 比 | `init_dt` |
|---|---|---|---|
| 2007-06-11（這個同工） | 11 | 小於或等於 15 | **2007-06-01**（當月 1 號） |
| 2026-03-20（示意） | 20 | 大於 15 | **2026-04-01**（下個月 1 號） |

<br/>

> **為甚麼這樣分**（推論）：
>
> - `月中前`入職：當月算做滿一個月，可以派 accrual。
> - `月中後`入職：當月不派，要從下個月才開始計。
> - 每月派 accrual 的 filter 也是同一個「15 號」規則（`AlScheduledJobSkh.cs:32`）。
>
> 所以年假年度要對齊派 accrual 的月份。

<br/>

`LeaveScheduledJob.cs`（`handleNewBalance()`）：

```csharp
DateTime annualStartDate = ss.LeaveBalance.BalanceCalcDate;   // cal_start_dt，即入職日，例如 2007-06-11

// initDate：local variable，只是計算用的候選值 = 入職月份的 1 號（2007-06-01）
DateTime initDate = new DateTime(annualStartDate.Year, annualStartDate.Month, 1);

// annualLeaveInitDate：LeaveBalance 的 property，之後寫回 HRM_LEAVE_BALANCE.init_dt
if (annualStartDate.Day > _leaveEnvironmentSetting.incrementDay)   // 11 > 15？（HR_LV_NEWJOIN_SPLIT）
{
    ss.LeaveBalance.annualLeaveInitDate = initDate.AddMonths(1);  // 是：下個月 1 號
}
else
{
    ss.LeaveBalance.annualLeaveInitDate = initDate;               // 否：入職月份 1 號 → 2007-06-01
}
```

| 名稱 | 是甚麼 | 值 |
|---|---|---|
| initDate | `new DateTime(annualStartDate.Year, annualStartDate.Month, 1)`，即入職月份的 1 號 | 2007-06-01 |
| ss.LeaveBalance.annualLeaveInitDate | `LeaveBalance` 物件的 property | 2007-06-01（= `initDate`，因為 11 不大於 15） |


<br/>

---
**(b) `next_init_dt`：下一份從哪天開始** -> <u>改 `HRM_LEAVE_BALANCE` 的 `next_init_dt` 欄位 </u>

`next_init_dt` = `init_dt` + 1 年 → 2007-06-01 + 1 年 = **2008-06-01**

- 2007-07-01 至 2008-06-01 派的 12 次 accrual（推論：每次是為上一個月工作派的，即 2007-06 至 2008-05），就是「第一份」年假。
- 2008-07-01 起派的，算「第二份」。

<br/>

`LeaveScheduledJob.cs`（`handleNewBalance()`）：

```csharp
// next_init_dt = init_dt + 1 年：2007-06-01 → 2008-06-01
ss.LeaveBalance.annualLeaveNextInitDate = ss.LeaveBalance.annualLeaveInitDate.AddYears(1);
```


<br/>

---
**(c) `forfeit_dt`：第一份年假用到哪天** -> <u>改 `HRM_LEAVE_BALANCE` 的 `forfeit_dt` 欄位 </u>

> `forfeitPeriod` 不是由派假那天起計，而是由那一份年假派齊之後（`next_init_dt`）起計。
>
> ```
> forfeit_dt = next_init_dt + forfeitPeriod
> ```
>
> - 一份年假要先用 12 個月派齊：由 `init_dt` 的下個月 1 號，派到 `next_init_dt` 當日。
> - 派齊之後，再有 `forfeitPeriod` 個月可以繼續用：由 `next_init_dt` 到 `forfeit_dt`。
>
> 所以最早派的那一次（`init_dt` 的下個月 1 號）最多可以用 11 + 12 = 23 個月；最後一次（`next_init_dt` 當日）只有 12 個月。


第一份年假要等到 2008-06-01 才派齊，`forfeitPeriod` 是派齊之後還可以用多少個月：

| `forfeitPeriod` | 計算 | `forfeit_dt` |
|---|---|---|
| 2 個月（這個同工早年） | 2008-06-01 + 2 個月 | 2008-08-01 |
| 12 個月 **（這個同工現在）** | 2008-06-01 + 12 個月 | 2009-06-01 |



<br/>

`LeaveScheduledJob.cs`（`handleNewBalance()`）：

```csharp
// forfeitPeriod 來自 policy：HRM_LP_LEAVE_POLICY.LP_FORFEIT_PERIOD（月數）
int forfeitPeriod = Convert.ToInt32(ss.AppliedLeavePolicy.forfeitPeriod);

// forfeit_dt = next_init_dt + forfeitPeriod 個月：2008-06-01 + 2 → 2008-08-01（12 → 2009-06-01）
ss.LeaveBalance.annualLeaveForfeitDate = ss.LeaveBalance.annualLeaveNextInitDate.AddMonths(forfeitPeriod);
```

<br/>

---
**(d) `next_forfeit_dt`：第二份年假用到哪天** -> <u>改 `HRM_LEAVE_BALANCE` 的 `next_forfeit_dt` 欄位 </u>

`next_forfeit_dt` = `forfeit_dt` + 1 年 → 第二份比第一份遲一年開始，所以也遲一年到期。

<br/>

>**`next_forfeit_dt` 的用途**
>
> 每一份年假用自己的到期日來識別：
>
> | 年假 | 用哪個日期識別 | 結餘記在 |
> |---|---|---|
> | 現時那一份 | `forfeit_dt` | `bal` |
> | 下一份 | `next_forfeit_dt` | `overflow_bal` |

<br/>

> **為甚麼叫「overflow」**
>
> - `forfeitPeriod` = 12 時，舊的那份在 `next_init_dt` 之後還有 12 個月寬限期，所以同一時間會有兩份年假。
> - `bal` 只能存一份，新派的 accrual 就「溢出」到另一格 `overflow_bal` 先存著。
> - 等舊的那份到 `forfeit_dt` 到期，`overflow_bal` 才轉進 `bal`。


<br/>

> 所以 `next_forfeit_dt` 主要用來代表「下一份年假」這個 bucket：
>
> | # | 用途 | 程式 |
> |---|---|---|
> | 1 | **breakdown 的標籤**：請假時扣下一份的那一段，`LDB_REF_INIT_DATE` 填 `next_forfeit_dt` | HRESS `GetBreakdownBalAL()`（`LeaveService.cs:2284`、`2313`、`2343`、`2390`、`2398`） |
> | 2 | **批核時決定扣哪一格**：breakdown 的 ref 等於 `next_forfeit_dt`，就從 `overflow_bal` 扣；取消時加回 `overflow_bal` | `DeductLeaveBalance()`（`LeaveService.cs:4113`）、`RestoreLeaveBalance()`（`:4244`） |
> | 3 | **檢查下一份夠不夠**：用 `next_forfeit_dt` 找出扣下一份、仍在 pending 的假，再和 `overflow_bal` 比較 | `LeaveService.cs:2163`、`3103` |
> | 4 | **換年**：到了 `forfeit_dt`，`forfeit_dt` 改成 `next_forfeit_dt`，`next_forfeit_dt` 再加 1 年 | `AlScheduledJobSkh.cs:132-133` |


<br/>

`LeaveScheduledJob.cs`（`handleNewBalance()`）：

```csharp
// next_forfeit_dt = forfeit_dt + 1 年：2008-08-01 → 2009-08-01（forfeitPeriod = 12 時 2009-06-01 → 2010-06-01）
ss.LeaveBalance.annualLeaveNextForfeitDate = ss.LeaveBalance.annualLeaveForfeitDate.AddYears(1);
```

<br/>

---
**時間線**
> 用這個同工現在的值（`Bal` sheet，`forfeitPeriod` = 12）：

```mermaid
gantt
    title staff no. 004916 現時的兩份年假（forfeitPeriod = 12）
    dateFormat YYYY-MM-DD
    axisFormat %Y-%m
    section 第一份
    每月派 accrual（2025-07-01 至 2026-06-01）    :a1, 2025-07-01, 2026-06-01
    可繼續用 12 個月                              :a2, 2026-06-01, 2027-06-01
    forfeit_dt 2027-06-01                         :milestone, m1, 2027-06-01, 0d
    section 第二份
    每月派 accrual（2026-07-01 至 2027-06-01）    :b1, 2026-07-01, 2027-06-01
    可繼續用 12 個月                              :b2, 2027-06-01, 2028-06-01
    next_forfeit_dt 2028-06-01                    :milestone, m2, 2028-06-01, 0d
```

- **第一份**：2025-07-01 至 2026-06-01 派的 12 次（20 天），最遲可以用到 2027-06-01，過了就 forfeit。
- **第二份**：2026-07-01 起派的，最遲可以用到 2028-06-01。
- 2026-07-01 至 2027-06-01 期間，兩份年假同時存在。所以請假時要做 breakdown，決定先扣哪一份。

---
### 6.2 程式碼

`LeaveScheduledJob.cs:189`（`handleNewBalance()`）：

```csharp
// init_dt 等於 next_init_dt：代表新 balance，未計算過
if (ss.LeaveBalance.annualLeaveInitDate.Equals(ss.LeaveBalance.annualLeaveNextInitDate))
{
    DateTime annualStartDate = ss.LeaveBalance.BalanceCalcDate;   // cal_start_dt，即入職日
    if (ss.AppliedLeavePolicy.foreit == "T")
    {
        DateTime initDate = new DateTime(annualStartDate.Year, annualStartDate.Month, 1);
        if (annualStartDate.Day > _leaveEnvironmentSetting.incrementDay)   // HR_LV_NEWJOIN_SPLIT
        {
            ss.LeaveBalance.annualLeaveInitDate = initDate.AddMonths(1);  // 下個月 1 號
        }
        else
        {
            ss.LeaveBalance.annualLeaveInitDate = initDate;               // 入職月份 1 號
        }
        ss.LeaveBalance.annualLeaveNextInitDate = ss.LeaveBalance.annualLeaveInitDate.AddYears(1);

        int forfeitPeriod = Convert.ToInt32(ss.AppliedLeavePolicy.forfeitPeriod);
        ss.LeaveBalance.annualLeaveForfeitDate = ss.LeaveBalance.annualLeaveNextInitDate.AddMonths(forfeitPeriod);
        ss.LeaveBalance.annualLeaveNextForfeitDate = ss.LeaveBalance.annualLeaveForfeitDate.AddYears(1);
    }
    else
    {
        // 沒有 forfeit：四個日期都 = 入職日（Section 6.4）
        ss.LeaveBalance.annualLeaveInitDate = annualStartDate;
        ss.LeaveBalance.annualLeaveNextInitDate = annualStartDate;
        ss.LeaveBalance.annualLeaveForfeitDate = annualStartDate;
        ss.LeaveBalance.annualLeaveNextForfeitDate = annualStartDate;
    }
}
```

---
### 6.3 之後每年

到了 `forfeit_dt`，`AlScheduledJobSkh.cs:130-133` 把四個日期全部加 1 年（見 <u>Section 4.2</u> (b)）。

```csharp
updatingBalance.annualLeaveInitDate = updatingBalance.annualLeaveNextInitDate;
updatingBalance.annualLeaveNextInitDate = updatingBalance.annualLeaveNextInitDate.AddYears(1);
updatingBalance.annualLeaveForfeitDate = updatingBalance.annualLeaveNextForfeitDate;
updatingBalance.annualLeaveNextForfeitDate = updatingBalance.annualLeaveNextForfeitDate.AddYears(1);
```

---
### 6.4 policy 沒有 forfeit 時

四個日期都等於入職日（見 <u>Section 6.2</u> code 的 `else`）。

> [!note] 推論，未查證
> `HR_LV_NEWJOIN_SPLIT` 是系統參數（`LeaveEnvSettingBO.cs:81`），實際值未查。每月派 accrual 的 filter 寫死了「上個月 15 號或之前入職」（`AlScheduledJobSkh.cs:32`），所以這個參數很可能也是 15，但這只是推論。

---

## 7. 寫 DB（`saveLeaveUpdatingCollection()`）

同一個 transaction 內：

1. **`HRM_LEAVE_BALANCE`**：每個同工 `updateLvBalance()`

   ```sql
   UPDATE HRM_LEAVE_BALANCE
   SET bal = @bal, mod_by = @mod_by, mod_dt = @mod_dt,
       init_dt = @init_dt, forfeit_dt = @forfeit_dt,
       next_init_dt = @next_init_dt, overflow_bal = @overflow_bal,
       next_forfeit_dt = @next_forfeit_dt, exemption_dt = @exemption_dt
   WHERE spi_seq_num = @spi_seq_num and lt_seq_num = @lt_seq_num   -- 100000000（AL）
   ```

   - <u>Section 3</u> 第 1 步重設已用年假時，另外 `UPDATE ... SET acc_bal = usedAnnualLeave`。
2. **`HRM_LBT_LEAVE_BAL_TXN`**：insert accrual（`100000000`）和 forfeit（`100000003`）紀錄，`cre_by = SCHEDULE_JOB_AL_SKH`。
3. **全域假期設定**：<u>Section 3</u> 第 1 步有換年時才更新。

- 任何一步出錯就 rollback，排程狀態改成 failed。
