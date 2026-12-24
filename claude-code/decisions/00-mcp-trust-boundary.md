---
title: Claude Code — MCP 信任邊界：裝一個新 Server 前該問什麼
aliases: [MCP trust boundary]
tags: [claude-code, mcp, security, decision]
created: 2026-08-07
type: decision
status: draft
prerequisites: [mcp/00-transport-and-config-location]
related:
  - "[[01-permission-namespacing]]"
  - "[[00-transport-and-config-location]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# MCP 信任邊界：裝一個新 Server 前該問什麼

> [!summary] TL;DR
> - 設定一個 MCP server 看起來只是填一段 JSON，實際上是授權一段第三方程式碼取得 tool-call 能力；性質跟裝 npm 套件一樣是信任決策。
> - 裝之前問三件事：程式碼看得到嗎？預設拿到多寬的 tool 權限（以最壞情況評估）？連的是本機資源還是遠端服務？
> - 即使是官方或自己寫的 server，也建議用 tool 級允許縮小範圍；來路不明的 server 不要在主要工作環境試。

---
## 兩者各自解決什麼問題

這篇不是在比較兩個機制,而是在回答一個判斷題:**裝上一個 MCP server,本質上是什麼決策?**

`claude-code-progress.md` 的審計已經點出核心:「an MCP server is arbitrary code you're granting tool-call access to, which is a real trust/security boundary decision, not just a config step.」——換句話說,設定一個 MCP server,表面上長得像填一段 JSON 設定(見 `mcp/00-transport-and-config-location.md`),實際上是在授權一段你不一定寫過、不一定讀過原始碼的第三方程式碼,取得可以呼叫工具、進而影響你的檔案系統或外部服務的能力。這跟裝一個 npm 套件的信任決策性質相同,只是介面是「工具呼叫」而非「import 一個函式庫」。

---
## 決策測試

裝一個新 MCP server 前,至少問過以下三個問題再決定,而不是看到功能吸引人就直接連:

1. **這個 server 的程式碼你看得到嗎?** 官方/知名開源 server 風險低於來路不明的第三方 server。
2. **它預設會拿到多寬的工具權限?** 若不能用 `mcp/01-permission-namespacing.md` 的 tool 級允許縮小範圍,只能整包信任,風險評估要以「最壞情況它能做什麼」為準,而非「它宣稱自己會做什麼」。
3. **它連的是本機資源還是遠端服務?** 遠端服務額外多一層「你的資料/指令會被傳到第三方伺服器」的考量,不只是本機程式碼執行的風險。

---
## 邊界案例

**官方/自己寫的 server**:風險模型跟裝一般套件相同,不需要特別提高警覺,但仍建議用 tool 級允許限制範圍,而非圖方便直接開放整個 server——這是「信任這個作者」跟「信任這個作者不會犯錯」是兩件不同的事。

**一次性測試用的來路不明 server**:即使只是想試用,也不該用主要工作環境直接連——這已經超出本篇「怎麼判斷」的範圍,屬於沙盒隔離的問題,可能需要另外查證 sandbox 相關機制。

> [VERIFY]: 是否有官方建議的「先在隔離環境試裝 MCP server」流程,本 session 未查證。

---
## References
- `claude-code-progress.md`(信任邊界論述的原始出處)
- `mcp/00-transport-and-config-location.md`、`mcp/01-permission-namespacing.md`
