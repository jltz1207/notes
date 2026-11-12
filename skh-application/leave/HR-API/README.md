# HR-API（grant AL）

MVC-HR 新增的 `HR.API` project："HR: grant AL" V1–V67，把 mbx 的 AL 排程搬到 MVC-HR，並加上 projected AL。行號以 `dev_net6_grantAL` `c04af466` 為準。

- [01-overview.md](01-overview.md) — `HR.API` 架構：project 結構、DI 與設定、三個 API（`grantLeave`、`leaveCalculation`、`checkScheduleJobStatus`）、呼叫鏈、安全相關
- [02-grant-al-job.md](02-grant-al-job.md) — AL 排程：逐日 loop、按 `cal_start_dt` 派假、新同工開帳、pro-rata、forfeit、max limit、TVP 寫 DB
- [03-projected-al.md](03-projected-al.md) — Projected AL：HRESS `ShowLeave` / `GetProjectedAL()`、HR.API 的模擬方式、最後工作日的特殊情況
- [04-vs-mbx.md](04-vs-mbx.md) — 和 mbx `AlScheduledJobSkh` 的差異對照
- [05-version-history.md](05-version-history.md) — V1–V67 按主題分組，附兩條 branch 的 commit hash
