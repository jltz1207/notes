---
title: Leave 相關的表怎樣連接（hr2_prod）
aliases:
  - leave tables
  - leave 表關係
tags:
  - skh
  - hrmis2
  - hress
  - leave
  - db
created: 2026-11-12
related: ["[[01-hrm-leave-balance]]", "[[hrmis2-vs-hress]]", "[[create-staff-leave]]"]
source: "Ticket #LOG/IT/046787"
---

# Leave 相關的表怎樣連接（hr2_prod）

## TL;DR

- 中心是三組表：
  - **同工 → policy**：`HRM_SPI_STAFF_PERSONAL_INFO` → `HRM_SAC_STAFF_ACTION_CHANGE`（rank）→ `HRM_LR_LEAVE_RANK` → `HRM_LP_LEAVE_POLICY`
  - **結餘**：`HRM_LEAVE_BALANCE`（現在剩多少）+ `HRM_LBT_LEAVE_BAL_TXN`（每次變動）
  - **請假**：`HRM_LD_LEAVE_DETAIL` → `HRM_LDB_LEAVE_DETAIL_BREAKDOWN`、`HRM_LAF_LEAVE_APPR_FLOW`
- 大部分表用 `SPI_SEQ_NUM`（同工）+ `LT_SEQ_NUM`（leave type）連接。
- 請假和結餘之間沒有直接的 key：breakdown 的 `LDB_REF_INIT_DATE` 對應 `HRM_LEAVE_BALANCE` 的 `forfeit_dt` / `next_forfeit_dt`，決定扣 `bal` 還是 `overflow_bal`。

---
## 1. 表一覽

| 表 | 一行代表 | Primary key |
|---|---|---|
| `HRM_SPI_STAFF_PERSONAL_INFO` | 一個同工 | `SPI_SEQ_NUM` |
| `HRM_SAC_STAFF_ACTION_CHANGE` | 同工的一次異動（rank、post 等） | `SAC_SEQ_NUM` |
| `HRM_GRA_GRADE` | 一個 rank | `GRA_SEQ_NUM` |
| `HRM_LT_LEAVE_TYPE` | 一種 leave type | `LT_SEQ_NUM` |
| `HRM_HOLIDAY_CALENDAR` | 假期日曆的一天 | `sys_id` |
| `HRM_LR_LEAVE_RANK` | rank × leave type 用哪個 policy | `LR_SEQ_NUM` |
| `HRM_LP_LEAVE_POLICY` | 一個 policy 版本（例如 `LP_FORFEIT_PERIOD`） | `LP_SEQ_NUM` |
| `HRM_LV_SYSTEM_ENV` | 全域 leave 設定（`LV_CUR_INIT_DATE`、`LV_NEXT_INIT_DATE`） | `LV_SEQ_NUM` |
| `HRM_LEAVE_BALANCE` | 同工 × leave type 的結餘 | `seq_num` |
| `HRM_LBT_LEAVE_BAL_TXN` | 一次結餘變動 | `LBT_SEQ_NUM` |
| `HRM_LD_LEAVE_DETAIL` | 一張請假申請 | `LD_SEQ_NUM` |
| `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` | 請假申請的一段（按扣哪一份年假分段） | `LDB_SEQ_NUM` |
| `HRM_LAF_LEAVE_APPR_FLOW` | 請假申請的一個批核步驟 | `LAF_SEQ_NUM` |
| `HRM_LAT_LEAVE_APP_TXN` | 請假申請的交易紀錄 | `LAT_SEQ_NUM` |
| `HRM_LEAVE_ATTACHMENT` | 請假申請的附件 | `ID` |
| `HRM_LEAVE_APPROVER` | 同工的預設批核人 | `sys_id` |

- 表名和欄位來自 MVC-HR 的 entity（`HR.Core/Entity/*.cs` 的 `[Table]`、`[Column]`）和 mbx 的 SQL。

---
## 2. 怎樣連接

> **怎樣看這些連接（foreign key）**
>
> 一個表裏有些欄位不存資料本身，只存另一個表某一行的「號碼」；要知道詳情，就拿這個號碼去另一個表找。下面的連接表格每一行只記一條「號碼 → 哪個表」，所以同一個表可以出現幾次（例如 <u>Section 2.4</u> 的 `HRM_LD_LEAVE_DETAIL`）。
>
> 例子：`HRM_LD_LEAVE_DETAIL` 裏 LD 2189669 那一行（示意）：
>
> | `LD_SEQ_NUM` | `LD_SPI_SEQ_NUM` | `LD_LT_SEQ_NUM` | 開始 | 結束 |
> |---|---|---|---|---|
> | 2189669 | **100003335** | **100000000** | 2026-05-28 | 2026-06-01 |
>
> 這一行沒有同工名字，也沒有「Annual Leave」，只有兩個號碼：
>
> | 號碼 | 去哪個表找 | 找到 | 回答 |
> |---|---|---|---|
> | `LD_SPI_SEQ_NUM = 100003335` | `HRM_SPI_STAFF_PERSONAL_INFO` 的 `SPI_SEQ_NUM` | staff no. 004916，入職 2007-06-11 | **誰**申請的 |
> | `LD_LT_SEQ_NUM = 100000000` | `HRM_LT_LEAVE_TYPE` 的 `LT_SEQ_NUM` | Annual Leave | 申請**甚麼假** |
>
> 用 SQL 寫：
>
> ```sql
> select ld.LD_SEQ_NUM, spi.SPI_SEQ_NUM, lt.LT_SEQ_NUM
> from HRM_LD_LEAVE_DETAIL ld
> join HRM_SPI_STAFF_PERSONAL_INFO spi on ld.LD_SPI_SEQ_NUM = spi.SPI_SEQ_NUM   -- 誰
> join HRM_LT_LEAVE_TYPE lt            on ld.LD_LT_SEQ_NUM  = lt.LT_SEQ_NUM     -- 甚麼假
> where ld.LD_SEQ_NUM = 2189669
> ```
>
> - **為甚麼只存號碼**：同工資料只在 `HRM_SPI` 存一次，幾百張申請都只存號碼，改同工資料只改一處；號碼也比名字穩定。
> - **看欄位名就知道指向哪裏**：`LD_SPI_SEQ_NUM` = `LD` 表裏指向 `SPI` 表 `SEQ_NUM` 的欄位；`LD_LT_SEQ_NUM` = 指向 `LT` 表。

```mermaid
erDiagram
    HRM_SPI_STAFF_PERSONAL_INFO {
        int SPI_SEQ_NUM PK
    }
    HRM_SAC_STAFF_ACTION_CHANGE {
        int SAC_SEQ_NUM PK
        int SAC_SPI_SEQ_NUM FK
        int SAC_DEST_OBJ_ID FK "rank，即 GRA_SEQ_NUM"
        string sac_action_type "G = rank"
        string SAC_CUR_RECORD "T = 現時"
    }
    HRM_GRA_GRADE {
        int GRA_SEQ_NUM PK
    }
    HRM_LR_LEAVE_RANK {
        int LR_SEQ_NUM PK
        int LR_GRA_SEQ_NUM FK
        int LR_LT_SEQ_NUM FK
        int LR_LP_POLICY_NUM FK
    }
    HRM_LP_LEAVE_POLICY {
        int LP_SEQ_NUM PK
        int LP_POLICY_NUM "同一 policy 可有多個版本"
        int LP_FORFEIT_PERIOD
    }
    HRM_LT_LEAVE_TYPE {
        int LT_SEQ_NUM PK
        int LT_CAL_ID FK
    }
    HRM_HOLIDAY_CALENDAR {
        int sys_id PK
        int CAL_ID
        date cal_date
    }
    HRM_LEAVE_BALANCE {
        int seq_num PK
        int spi_seq_num FK
        int lt_seq_num FK
        date forfeit_dt
        date next_forfeit_dt
        decimal bal
        decimal overflow_bal
    }
    HRM_LBT_LEAVE_BAL_TXN {
        int LBT_SEQ_NUM PK
        int LBT_SPI_SEQ_NUM FK
        int LBT_LT_SEQ_NUM FK
        int LBT_TXN_TYPE
        date LBT_TXN_DATE
    }
    HRM_LD_LEAVE_DETAIL {
        int LD_SEQ_NUM PK
        int LD_SPI_SEQ_NUM FK
        int LD_LT_SEQ_NUM FK
    }
    HRM_LDB_LEAVE_DETAIL_BREAKDOWN {
        int LDB_SEQ_NUM PK
        int LDB_LD_SEQ_NUM FK
        int LDB_SPI_SEQ_NUM FK
        int LDB_LT_SEQ_NUM FK
        date LDB_REF_INIT_DATE "= forfeit_dt 或 next_forfeit_dt"
        decimal LDB_LEAVE_DAY
    }
    HRM_LAF_LEAVE_APPR_FLOW {
        int LAF_SEQ_NUM PK
        int LAF_LD_SEQ_NUM FK
        int FROM_SPI_SEQ_NUM FK
        int TO_SPI_SEQ_NUM FK
    }
    HRM_LAT_LEAVE_APP_TXN {
        int LAT_SEQ_NUM PK
        int LAT_LD_SEQ_NUM FK
    }
    HRM_LEAVE_ATTACHMENT {
        int ID PK
        int LD_SEQ_NUM FK
    }
    HRM_LEAVE_APPROVER {
        int sys_id PK
        int spi_seq_num FK
        int appr_spi_seq_num FK
    }

    HRM_SPI_STAFF_PERSONAL_INFO ||--o{ HRM_SAC_STAFF_ACTION_CHANGE : "SAC_SPI_SEQ_NUM"
    HRM_GRA_GRADE ||--o{ HRM_SAC_STAFF_ACTION_CHANGE : "SAC_DEST_OBJ_ID"
    HRM_GRA_GRADE ||--o{ HRM_LR_LEAVE_RANK : "LR_GRA_SEQ_NUM"
    HRM_LT_LEAVE_TYPE ||--o{ HRM_LR_LEAVE_RANK : "LR_LT_SEQ_NUM"
    HRM_LR_LEAVE_RANK }o--|{ HRM_LP_LEAVE_POLICY : "LR_LP_POLICY_NUM = LP_POLICY_NUM"
    HRM_LT_LEAVE_TYPE }o--o{ HRM_HOLIDAY_CALENDAR : "LT_CAL_ID = CAL_ID"

    HRM_SPI_STAFF_PERSONAL_INFO ||--o{ HRM_LEAVE_BALANCE : "spi_seq_num"
    HRM_LT_LEAVE_TYPE ||--o{ HRM_LEAVE_BALANCE : "lt_seq_num"
    HRM_LEAVE_BALANCE ||..o{ HRM_LBT_LEAVE_BAL_TXN : "spi + lt（沒有 key）"

    HRM_SPI_STAFF_PERSONAL_INFO ||--o{ HRM_LD_LEAVE_DETAIL : "LD_SPI_SEQ_NUM"
    HRM_LT_LEAVE_TYPE ||--o{ HRM_LD_LEAVE_DETAIL : "LD_LT_SEQ_NUM"
    HRM_LD_LEAVE_DETAIL ||--|{ HRM_LDB_LEAVE_DETAIL_BREAKDOWN : "LDB_LD_SEQ_NUM"
    HRM_LD_LEAVE_DETAIL ||--o{ HRM_LAF_LEAVE_APPR_FLOW : "LAF_LD_SEQ_NUM"
    HRM_LD_LEAVE_DETAIL ||--o{ HRM_LAT_LEAVE_APP_TXN : "LAT_LD_SEQ_NUM"
    HRM_LD_LEAVE_DETAIL ||--o{ HRM_LEAVE_ATTACHMENT : "LD_SEQ_NUM"
    HRM_LEAVE_BALANCE ||..o{ HRM_LDB_LEAVE_DETAIL_BREAKDOWN : "REF_INIT_DATE = forfeit_dt / next_forfeit_dt"

    HRM_SPI_STAFF_PERSONAL_INFO ||--o{ HRM_LAF_LEAVE_APPR_FLOW : "FROM / TO_SPI_SEQ_NUM"
    HRM_SPI_STAFF_PERSONAL_INFO ||--o{ HRM_LEAVE_APPROVER : "spi / appr_spi_seq_num"
```

- 實線（`--`）是用 seq num 直接連接；虛線（`..`）沒有 key：`LBT` 靠同工 + leave type 對上，`LDB` 靠 `LDB_REF_INIT_DATE` 對上 `forfeit_dt` / `next_forfeit_dt`。
- 欄位只列連接用的和這張單用到的；欄位型別（`int`、`date`、`decimal`、`string`）是示意，未查 DB。
- `HRM_LV_SYSTEM_ENV` 是全域設定，不和其他表連接，所以沒有畫。


---
### 2.1 同工 → policy

| 從 | 欄位 | 到 | 欄位 | 條件 |
|---|---|---|---|---|
| `HRM_SAC_STAFF_ACTION_CHANGE` | `SAC_SPI_SEQ_NUM` | `HRM_SPI_STAFF_PERSONAL_INFO` | `SPI_SEQ_NUM` | `sac_action_type = 'G'`、`SAC_CUR_RECORD = 'T'`、`SAC_DEST_DATE is null`（現時的 rank） |
| `HRM_SAC_STAFF_ACTION_CHANGE` | `SAC_DEST_OBJ_ID` | `HRM_LR_LEAVE_RANK` | `LR_GRA_SEQ_NUM` | 加 `LR_LT_SEQ_NUM` = leave type；按年資揀 `LR_START_YEAR` / `LR_END_YEAR` |
| `HRM_LR_LEAVE_RANK` | `LR_GRA_SEQ_NUM` | `HRM_GRA_GRADE` | `GRA_SEQ_NUM` | |
| `HRM_LR_LEAVE_RANK` | `LR_LP_POLICY_NUM` | `HRM_LP_LEAVE_POLICY` | `LP_POLICY_NUM` | 同一個 `LP_POLICY_NUM` 可以有多個版本（`LP_DT_EFFECT`、`LP_DT_EXPY`、`LP_CURRENT_FLAG`） |

**關係**：

- **同工 → rank**：一個同工有很多筆 `HRM_SAC_STAFF_ACTION_CHANGE`（每次升職、調職各一筆），但只有一筆是現時的 rank：`sac_action_type = 'G'`、`SAC_CUR_RECORD = 'T'`、`SAC_DEST_DATE is null`。這筆的 `SAC_DEST_OBJ_ID` 就是 rank 的 `GRA_SEQ_NUM`。
- **rank → leave rank**：同一個 rank、同一種 leave type，在 `HRM_LR_LEAVE_RANK` 可以有多行，按年資分（`LR_HAS_SERVICE = 'T'` 時，用 `LR_START_YEAR` / `LR_END_YEAR` 和 `LR_START_SYMBOL` / `LR_END_SYMBOL` 比較年資）。所以找 policy 要同時有 rank、leave type 和年資。
- **leave rank → policy**：`LR_LP_POLICY_NUM` 對的是 `LP_POLICY_NUM`，不是 `LP_SEQ_NUM`。同一個 `LP_POLICY_NUM` 可以有多個版本（`LP_DT_EFFECT`、`LP_DT_EXPY`、`LP_CURRENT_FLAG`），要再揀一個版本。
- **用途**：policy 決定 `LP_FORFEIT_PERIOD` 等規則，AL job 用它計 `forfeit_dt`。

- 來源：mbx `SqlDataProvider.cs` 的 leave balance 查詢（`left join HRM_SAC_STAFF_ACTION_CHANGE sac ...`、`left join HRM_LR_LEAVE_RANK lr on sac.SAC_DEST_OBJ_ID = lr.LR_GRA_SEQ_NUM ...`、`left join HRM_LP_LEAVE_POLICY lp on lr.LR_LP_POLICY_NUM = lp.LP_POLICY_NUM`）。

---
### 2.2 leave type 和日曆

| 從 | 欄位 | 到 | 欄位 |
|---|---|---|---|
| `HRM_LT_LEAVE_TYPE` | `LT_CAL_ID` | `HRM_HOLIDAY_CALENDAR` | `CAL_ID` |

**關係**：

- 每種 leave type 用一套日曆（`LT_CAL_ID`）；不同 leave type 可以共用同一套。
- `HRM_HOLIDAY_CALENDAR` 沒有另外的「日曆表頭」表：同一個 `CAL_ID` 的所有行（每行一個 `cal_date`，另有 `cal_code`、`cal_year`）就是一套日曆。所以一種 leave type 對多行 holiday。
- 和這張單的關係：如果 AL 的日曆在 2026-05-28 至 06-01 之間有一天，HRESS 計 06-01 之前的時數就少 24 小時，breakdown 第一段只得 2 天（未查證）。

- `HRM_HOLIDAY_CALENDAR` 一個 `CAL_ID` 有很多行，每行一個 `cal_date`。HRESS 計請假時數（`CalcLeaveHour()`）時會扣走這些日子。
- 來源：`SqlDataProvider.cs:4125`（`HRM_LT_LEAVE_TYPE type LEFT OUTER JOIN HRM_HOLIDAY_CALENDAR cal ON type.LT_CAL_ID = cal.CAL_ID`）。

---
### 2.3 結餘

| 從 | 欄位 | 到 | 欄位 |
|---|---|---|---|
| `HRM_LEAVE_BALANCE` | `spi_seq_num` | `HRM_SPI_STAFF_PERSONAL_INFO` | `SPI_SEQ_NUM` |
| `HRM_LEAVE_BALANCE` | `lt_seq_num` | `HRM_LT_LEAVE_TYPE` | `LT_SEQ_NUM` |
| `HRM_LBT_LEAVE_BAL_TXN` | `LBT_SPI_SEQ_NUM` + `LBT_LT_SEQ_NUM` | `HRM_LEAVE_BALANCE` | `spi_seq_num` + `lt_seq_num` |

**關係**：

- **一個同工 × 一種 leave type = 一行 `HRM_LEAVE_BALANCE`**：由 createStaff 為每種 leave type 各建一行（見 [create-staff-leave.md](../HRMIS2/create-staff-leave.md)）。
- **一行 balance 對多行 txn**：每次結餘變動（派假、請假、取消、forfeit）在 `HRM_LBT_LEAVE_BAL_TXN` 記一行，`HRM_LEAVE_BALANCE` 只存最後的結果。
- `HRM_LBT_LEAVE_BAL_TXN` 另有 `ref_init_dt` 欄位，可能是記錄這次變動屬於哪一份年假（未查證）。

- `HRM_LBT_LEAVE_BAL_TXN` 沒有 `HRM_LEAVE_BALANCE` 的 `seq_num`，也沒有 `LD_SEQ_NUM`，只能用同工 + leave type（加 `LBT_TXN_DATE`）對上。
- 所以找某張請假申請的 txn，只能用同工 + leave type，再用日期和天數推斷。例如 txn `5364283`（2026-11-02，3 天）對 LD 2291775（2026-11-25 至 11-27），是這樣對出來的。

---
### 2.4 請假

各表的欄位和狀態值見 [02-leave-application-tables.md](02-leave-application-tables.md)。

| 從 | 欄位 | 到 | 欄位 |
|---|---|---|---|
| `HRM_LD_LEAVE_DETAIL` | `LD_SPI_SEQ_NUM` | `HRM_SPI_STAFF_PERSONAL_INFO` | `SPI_SEQ_NUM` |
| `HRM_LD_LEAVE_DETAIL` | `LD_LT_SEQ_NUM` | `HRM_LT_LEAVE_TYPE` | `LT_SEQ_NUM` |
| `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` | `LDB_LD_SEQ_NUM` | `HRM_LD_LEAVE_DETAIL` | `LD_SEQ_NUM` |
| `HRM_LAF_LEAVE_APPR_FLOW` | `LAF_LD_SEQ_NUM` | `HRM_LD_LEAVE_DETAIL` | `LD_SEQ_NUM` |
| `HRM_LAF_LEAVE_APPR_FLOW` | `FROM_SPI_SEQ_NUM` / `TO_SPI_SEQ_NUM` | `HRM_SPI_STAFF_PERSONAL_INFO` | `SPI_SEQ_NUM` |
| `HRM_LAT_LEAVE_APP_TXN` | `LAT_LD_SEQ_NUM` | `HRM_LD_LEAVE_DETAIL` | `LD_SEQ_NUM` |
| `HRM_LEAVE_ATTACHMENT` | `LD_SEQ_NUM` | `HRM_LD_LEAVE_DETAIL` | `LD_SEQ_NUM` |
| `HRM_LEAVE_APPROVER` | `spi_seq_num` / `appr_spi_seq_num` | `HRM_SPI_STAFF_PERSONAL_INFO` | `SPI_SEQ_NUM` |

**關係**：

- **`HRM_LD_LEAVE_DETAIL` 是中心**：一行 = 一張請假申請。breakdown、批核、交易紀錄、附件都用 `LD_SEQ_NUM` 掛在它下面。
- **LD → LDB（一對多，至少一段）**：一張申請按扣哪一份年假分段，每段有自己的 `LDB_REF_INIT_DATE` 和 `LDB_LEAVE_DAY`。不跨兩份年假時只有一段；跨的話就分兩段，例如 LD 2189669。`LDB` 自己也存了 `LDB_SPI_SEQ_NUM`、`LDB_LT_SEQ_NUM`，不用 join `LD` 也知道是誰、甚麼假。
- **LD → LAF（一對多）**：每個批核層級一行，`FROM_SPI_SEQ_NUM` / `TO_SPI_SEQ_NUM` 是由誰交給誰批。
- **LD → LAT、attachment（一對多）**：申請的交易紀錄和附件。
- **`HRM_LEAVE_APPROVER` 不掛在申請上**：它記的是同工的預設批核人（`spi_seq_num` → `appr_spi_seq_num`）。申請時可能用它來產生 `LAF`（推論，未查證）。

---
### 2.5 請假 ↔ 結餘（沒有 key，靠日期）

| 從 | 欄位 | 到 | 欄位 | 意思 |
|---|---|---|---|---|
| `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` | `LDB_SPI_SEQ_NUM` + `LDB_LT_SEQ_NUM` | `HRM_LEAVE_BALANCE` | `spi_seq_num` + `lt_seq_num` | 同一個同工、同一種假 |
| `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` | `LDB_REF_INIT_DATE` | `HRM_LEAVE_BALANCE` | `forfeit_dt` / `next_forfeit_dt` | 等於 `forfeit_dt` → 扣 `bal`；等於 `next_forfeit_dt` → 扣 `overflow_bal`（`DeductLeaveBalance()`，`LeaveService.cs:4113`） |

**關係**：

- **沒有 foreign key，只靠「日期相等」**。這是最容易出錯的一條連接。
- **申請時**：HRESS `GetBreakdownBalAL()` 用當時 balance 的 `forfeit_dt` / `next_forfeit_dt`，填進每一段的 `LDB_REF_INIT_DATE`。
- **批核 / 取消時**：`DeductLeaveBalance()` / `RestoreLeaveBalance()` 拿 `LDB_REF_INIT_DATE` 和 balance 的兩個日期比較，決定扣 / 加回 `bal` 還是 `overflow_bal`。
- **換年後 ref 不會變**：balance 的日期每年加 1 年，舊 breakdown 的 `LDB_REF_INIT_DATE` 不會跟著改。
  - 例如 LD 2189669 第 2 段 ref 2027-06-01：申請時它是 `next_forfeit_dt`（扣 `overflow_bal`）；2026-06-01 換年後，它變成現時的 `forfeit_dt`（對應 `bal`）。
  - 所以看舊紀錄，要用當時 balance 的日期來理解。

---
## 3. 用例子串起來

staff no. 004916（`SPI_SEQ_NUM = 100003335`）的 LD 2189669（2026-05-28 至 06-01，AL 5 天）：

| 表 | 用甚麼找 | 找到甚麼 |
|---|---|---|
| `HRM_LD_LEAVE_DETAIL` | `LD_SEQ_NUM = 2189669` | 請假申請本身 |
| `HRM_LDB_LEAVE_DETAIL_BREAKDOWN` | `LDB_LD_SEQ_NUM = 2189669` | 兩段：ref 2026-06-01 2 天、ref 2027-06-01 3 天 |
| `HRM_LAF_LEAVE_APPR_FLOW` | `LAF_LD_SEQ_NUM = 2189669` | 批核步驟 |
| `HRM_LEAVE_BALANCE` | `spi_seq_num = 100003335 and lt_seq_num = 100000000` | AL 那行：現時 `forfeit_dt` 2027-06-01、`bal` 216 |
| `HRM_LBT_LEAVE_BAL_TXN` | `LBT_SPI_SEQ_NUM = 100003335 and LBT_LT_SEQ_NUM = 100000000` | 2026-06-01 forfeit 1.75 天（`5265451`）等 |
| `HRM_SAC_STAFF_ACTION_CHANGE` → `HRM_LR_LEAVE_RANK` → `HRM_LP_LEAVE_POLICY` | 現時 rank + `LR_LT_SEQ_NUM = 100000000` | AL policy，`LP_FORFEIT_PERIOD` = 12 |

> [!note] 推論，未查證
> - 表之間的連接是從程式碼的 SQL 和 entity 得出的，沒有查 DB 有沒有真正的 foreign key constraint。
> - DB 名稱 `hr2_prod` 未在程式碼中查證。
> - `HRM_LB_LEAVE_BAL`、`HRM_LBH_LEAVE_BAL_HIST`、`HRM_LC_LEAVE_CALENDAR`、`HRM_LC_HOLIDAY_CALENDAR` 也出現在 mbx 的 SQL 中，可能是 v1.0 的舊表，未查。
> - 這個同工的 `LP_FORFEIT_PERIOD` = 12 是從 `forfeit_dt` − `next_init_dt` 推算的，沒有直接查 policy。
