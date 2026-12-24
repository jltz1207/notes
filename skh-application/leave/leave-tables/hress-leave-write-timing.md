---
title: HRESS 甚麼時候寫 breakdown、bal_txn、balance
aliases:
  - HRESS leave write timing
  - DeductLeaveBalance
  - RestoreLeaveBalance
tags:
  - skh
  - hress
  - leave
  - db
created: 2026-11-25
related:
  - "[[leave-application-tables]]"
  - "[[hrm-leave-balance]]"
  - "[[apply-leave]]"
  - "Ticket #LOG/IT/046787"
---

# HRESS 甚麼時候寫 breakdown、bal_txn、balance

## TL;DR

- **Breakdown**（`HRM_LDB_LEAVE_DETAIL_BREAKDOWN`）：**申請時新增**，分段即時固定。之後批核、拒絕、取消都只改 `LeaveDetailStatus`，不會重算。
- **Balance**（`HRM_LEAVE_BALANCE`）：只在**最終批核**時扣（`DeductLeaveBalance()`），以及**已批核後取消**時加回（`RestoreLeaveBalance()`）。
- **Bal txn**（`HRM_LBT_LEAVE_BAL_TXN`）：和 balance 一起產生，每次一筆，記的是申請**總數**，不分段。
- 例外：
  - 沒有批核人（`Level1ApprSeqNum == -1`）時，提交即批，當場扣 balance、寫 txn。
  - 特別假期（婚假、產假等）提交時由 `grantDaysAuto()` 先 grant。
- 例子：LD 2189669 的分段錯誤在 2026-05-13 提交時已經寫入 LDB，批核時只是照 LDB 扣。
- 程式碼：`MVC-HR`（branch `master_net66`，`24875ca2`），`HR.Service/LeaveService.cs`。查證日期：2026-11-25（只讀 code，未實測）。

---

## 1. 各動作寫甚麼

```mermaid
flowchart TD
    A["提交 LD 2189669（2026-05-13）"] --> B{"Level1ApprSeqNum == -1？"}
    B -- "否（本案）" --> C["新增 LD、LDB 兩段（pending）、LAF；balance 不變、沒有 txn"]
    B -- "是：提交即批" --> D["新增 LD、LDB（approved）；扣 balance、一筆 Apply txn"]
    C --> E{"批核"}
    E -- "第 1 層，未到最終" --> F["只改 LAF，新增第 2 層 LAF"]
    F --> E
    E -- "最終批核" --> G["照 LDB 逐段扣 bal / overflow_bal；一筆 Apply txn（120 小時）"]
    E -- "拒絕" --> H["只改 LD / LDB / LAF 的 status"]
    C -- "pending 時取消" --> H
    G -- "已批核後取消" --> I["照 LDB 逐段加回；一筆 Cancel txn，超上限時多一筆 Forfeit"]
```

- 只有 `G`、`D`、`I` 三個節點會改 balance 和寫 txn，其他只改 status。
- 本案 `C` 寫入的 LDB 是 48 / 72 小時（v1 修正後會是 90 / 30），之後 `G` 只是照這兩段扣，見 [apply-leave.md](../HRESS/apply-leave.md) <u>Section 3.1</u>。

| 動作 | Breakdown（LDB） | Balance | Bal txn（LBT） | 位置 |
|---|---|---|---|---|
| 提交 | **新增**（pending） | 不變 | 不寫 | `SaveLeaveAppInfo()` `:3754`、`:3768` |
| 提交（沒有批核人） | **新增**（approved） | **扣** | `Apply` | `CreateDatabaseRecord()` `:3484` |
| 第 1 層批核（未到最終） | 不改 | 不變 | 不寫 | `:1372` |
| 最終批核 | 改 status | **扣** | `Apply` | `ApproveLeaveApp()` `:1285` |
| 拒絕 | 改 status | 不變 | 不寫 | `SaveLeaveRejectInfo()` `:4062` |
| pending 時取消 | 改 status | 不變 | 不寫 | `CancelLeaveApplication()` `:1803` |
| 已批核後取消，需要批核 | 改 status（cancel pending） | 不變 | 不寫 | `:1859` |
| 取消的最終批核 | 改 status（cancel） | **加回** | `Cancel`（可能多一筆 `Forfeit`） | `:1461`、`:1495` |
| 已批核後取消，沒有批核人 | 改 status（cancel） | **加回** | `Cancel`（可能多一筆 `Forfeit`） | `:1815`、`:1834` |

- 最終批核 = `(ApprovalLevel == 1 && IsDirectApproval) || ApprovalLevel == 2`（`:1269`）。

---

## 2. 扣 balance：`DeductLeaveBalance()`（`:4099`）

AL 逐段比對 LDB 的 `RefInitDate`：

```csharp
// LeaveService.cs:4108-4135（節錄）
foreach (var bd in balBreakdowns)
{
    if (leaveBal.ForfeitDate == bd.RefInitDate)
        leaveBal.Balance -= bd.LeaveHour;              // 舊年假（bal）
    else if (leaveBal.NextForfeitDate == bd.RefInitDate)
    {
        if (leaveBal.CalculationStartDate == leaveBal.ForfeitDate)
            leaveBal.Balance -= bd.LeaveHour;          // 沒有 forfeit date 的情況
        else
            leaveBal.OverflowBalance -= bd.LeaveHour;  // 新年假（overflow_bal）
    }
    else
    {
        // 兩個都對不上：不扣，只寫 log
    }
}
```

- 扣哪一格完全由 LDB 決定，批核時不會重新分段。所以 LDB 分錯，balance 就扣錯。
- 對不上的段不扣。例如批核晚過 forfeit 換年，`ForfeitDate` 已經變了，第 1 段就會漏扣（推論，未測試）。
- SL Cat I 用 `InitDate` 比對，Cat II 的段扣 `OverflowBalance`；其他假期直接 `Balance -= LeaveHour`。

---

## 3. 加回 balance：`RestoreLeaveBalance()`（`:4218`）

- 比對方法和 `DeductLeaveBalance()` 一樣，但每段經 `balanceBound()` 加回。
- `balanceBound()`：加回後超過 policy 的 `MaxLimitDay` 時，結餘只到上限，超出的天數放入 `cacheModel["forfeitDays"]`。
- 呼叫的地方見到 `forfeitDays > 0`，會把同一個 txn 物件改成 `Forfeit` 再存一次（`:1495`、`:1834`）。

---

## 4. Bal txn 的內容

| TxnType | 產生的地方 | `Day` / `Hour` |
|---|---|---|
| `Apply` | `DeductLeaveBalance()` `:4165` | `leaveApp.LeaveDay` / `LeaveHour`（總數） |
| `Cancel` | `RestoreLeaveBalance()` `:4319` | 同上 |
| `Forfeit` | 取消後超上限 `:1495`、`:1834` | `Day = forfeitDays` |
| grant / forfeit（特別假期） | `grantDaysAuto()`：提交時 grant（`:1183`），pending 時取消會 forfeit（`:1806`） | 按 policy |

- txn 不記扣了 `bal` 還是 `overflow_bal`；要知道每段扣去哪一格，只能看 LDB 的 `RefInitDate` 和 `LeaveHour`。
- `TxnDate = DateTime.Now`，所以 `Apply` 的日期是批核時間，不是放假日期（和 [hrm-leave-balance.md](hrm-leave-balance.md) <u>Section 5.3</u> 的例子一致）。

---

## 5. `HRM_LAT_LEAVE_APP_TXN`

- 只有 SL Cat I 在最終批核時寫，每段 LDB 一行（`:1295`，註解 "create leaveAppTxn only after approval"）。
- 取消的最終批核經 `SaveLeaveApproveInfo()` 刪除（`:1490` 註解 "remove: all app txn"，`:1491`）。AL 不寫。

---

## Self-Test

1. LD 2189669 的分段是在甚麼時候寫入 DB 的？批核時會重新分段嗎？
2. 第 1 層批核人按批核（不是 direct approval），balance 會變嗎？
3. 一張已批核的 AL 被取消，會寫哪些 txn？
4. 只看 `HRM_LBT_LEAVE_BAL_TXN`，能否知道一張跨 forfeit date 的 AL 扣了多少舊年假？

<details>
<summary>答案</summary>

1. 2026-05-13 提交時由 `SaveLeaveAppInfo()` 寫入。批核時不會重新分段，`DeductLeaveBalance()` 只照 LDB 的 `RefInitDate` 和 `LeaveHour` 扣。
2. 不會。只有最終批核（level 2，或 level 1 加上 direct approval）才呼叫 `DeductLeaveBalance()`。
3. 要等取消的最終批核（或者沒有批核人時即時）：一筆 `Cancel`；如果加回後超過 `MaxLimitDay`，多一筆 `Forfeit`。
4. 不能。txn 只記總數，要看 LDB 每段的 `RefInitDate` 和 `LeaveHour`。

</details>
