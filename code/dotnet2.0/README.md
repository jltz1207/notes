# ASP.NET Web Forms 筆記：索引

- [page_load.md](page_load.md) — `Page_Load` 什麼時候會跑、什麼時候不會，兩個容易踩的坑
- [ispostback.md](ispostback.md) — `Page.IsPostBack` 怎麼判斷、常見誤解

---
## viewstate/

依序閱讀：
1. [viewstate/01-background.md](viewstate/01-background.md) — 為什麼需要 ViewState：server 每次 request 都會忘記狀態
2. [viewstate/02-example.md](viewstate/02-example.md) — 用 Label + TextBox + Button 完整走一次 GET 和 postback

---
## Lifecycle/

- [Lifecycle/lifecycle.md](Lifecycle/lifecycle.md) — page lifecycle 與 ViewState 全流程圖
- [Lifecycle/button-click-flow.md](Lifecycle/button-click-flow.md) — 按下送出按鈕的 sequence diagram：首次 GET → 輸入 → postback
