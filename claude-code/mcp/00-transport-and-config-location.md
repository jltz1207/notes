---
title: Claude Code — MCP 的 Transport 類型與設定位置
aliases: [MCP, .mcp.json, claude mcp add, MCP scope]
tags: [claude-code, mcp, settings]
created: 2026-08-07
type: mechanism
status: draft
prerequisites: []
related:
  - "[[01-permission-namespacing]]"
  - "[[00-mcp-trust-boundary]]"
last_reviewed: 2026-09-29
checked_against_version: 2.1.285
---

# MCP：Transport 類型與設定位置

> [!summary] TL;DR
> - `claude mcp add --scope <project|local|user> [--transport <stdio|http|sse>]` 新增 server；transport 由 server 決定（本機用 `stdio`，遠端用 `http` / `sse`）。
> - 寫入位置（實測，2.1.285）：`project` → repo 的 `.mcp.json`（會進 git）；`local` → `~/.claude.json` 的 `projects["<repo>"]`；`user` → `~/.claude.json` 頂層。三者都**不在** `settings.json`。
> - 從 repo 帶進來的 project scope server 不會自動啟用，第一次開 `claude` 要核准。
> - `claude mcp list` 逐一 health check 並印出失敗原因；中途斷線用 `/mcp reconnect <server>`。

---
## 是什麼

MCP(Model Context Protocol)是 Claude Code 動態擴充工具集的機制——透過連接一個 MCP server,Claude 可以取得原本不存在的工具(例如連接資料庫、GitHub API、Google Drive),見 `tools/00-concept.md` 的 tool 分類表(「外部」一列)。本篇要補的是這句話背後的實際組態機制。

**設定共用範圍**:vault 既有 `workflows/3_study-plan.md:65` 記載「MCP settings apply uniformly across CLI, IDE, and Desktop via the same settings tree」——意即同一份 MCP server 設定,不論你在終端機、IDE 擴充套件、還是桌面版用 Claude Code,吃的是同一套設定,不需要分別配置三次。

**斷線重連**:vault 既有 `0_summary/slash-cmd.md` 記載 `/mcp reconnect <server>` 指令,可在某個已連線的 server 中途斷線時單獨重連它,不需要重開整個對話框。

---
### 實測:transport 與三種 scope 各寫到哪裡

> 查證日期:2026-09-29;Claude Code 2.1.285;WSL2 Linux。
> 在 throwaway git repo(`<lab>`)裡執行,用 `CLAUDE_CONFIG_DIR=<cfg>` 把 user 設定導到暫存目錄,不動真正的 `~/.claude.json`。

```bash
claude mcp add --scope project p-stdio -- echo hi
claude mcp add --scope local --transport http l-http https://example.com/mcp
claude mcp add --scope user  --transport sse  u-sse  https://example.com/sse
```

- `--scope`:寫到哪一層(`project` / `local` / `user`)。
- `--transport`:`stdio`(預設,本機子行程)、`http`、`sse`。`--` 之後是 stdio server 要執行的指令與參數。

指令輸出(節錄):

```text
Added stdio MCP server p-stdio with command: echo hi to project config
File modified: <lab>/.mcp.json
Added HTTP MCP server l-http with URL: https://example.com/mcp to local config
File modified: <cfg>/.claude.json [project: <lab>]
Added SSE MCP server u-sse with URL: https://example.com/sse to user config
File modified: <cfg>/.claude.json
```

| scope | 寫入檔案 | JSON 位置 | 會不會進 git |
|---|---|---|---|
| `project` | `<lab>/.mcp.json` | `mcpServers.p-stdio`(`"type": "stdio"`) | 會(檔案在 repo 內) |
| `local` | `<cfg>/.claude.json` | `projects["<lab>"].mcpServers.l-http` | 不會 |
| `user` | `<cfg>/.claude.json` | 頂層 `mcpServers.u-sse` | 不會 |

- **不在 `settings.json`**:三種 scope 都沒有寫進任何 `settings.json`。
- **project scope 要先核准**:`claude mcp list` 對 `p-stdio` 顯示 `⏸ Pending approval (run \`claude\` to approve)`——從 repo 帶進來的 `.mcp.json` server 不會自動啟用。local / user scope 的兩個 server 直接嘗試連線(因為 URL 是假的,分別回 HTTP 405 / 404)。
- 正常情況 `<cfg>` 就是 `~`,也就是 user / local 都寫在 `~/.claude.json`。**推論**:依 `CLAUDE_CONFIG_DIR` 的作用推得,本次沒有直接寫入真實 `~/.claude.json` 驗證。
- **未實測**:`sse` 是否已被官方標為不建議使用、`managed` scope 的位置。

---
## 選用判準

這篇談的是「MCP server 定義在哪、怎麼連」的機制本身,不是「該不該裝這個 server」——後者是 `decisions/00-mcp-trust-boundary.md` 的範圍。本篇內部的選用判準是 scope:要跟團隊共用、隨 repo 走 → `project`(`.mcp.json`,對方第一次開 `claude` 要核准);只有自己在這個 repo 用 → `local`;自己所有專案都要 → `user`。transport 則由 server 本身決定(本機程式用 `stdio`,遠端服務用 `http` / `sse`),不是讀者可以自由選的。

---
## Context 成本

> [VERIFY]: 一個 MCP server 提供的工具定義,是否會像內建工具一樣佔用 system prompt 的固定前綴(進而影響 `2_context-and-cost/00-prompt-cache-invalidation.md` 提到的 cache 失效風險)——這是本篇與該篇共同留下、尚未驗證的交集問題,不在此重複展開。連線的 server 數量與工具數量是否有上限或建議值,同樣未查證。

---
## 失效模式

**症狀**:`/mcp reconnect` 需要用到——即某個 server 連線中途斷掉。

**根本原因**:未知,vault 目前沒有記載常見的斷線原因(網路問題?server process 本身崩潰?權限被收回?)。

**Debug 路徑**:`/mcp reconnect <server>` 是已知的復原手段。診斷用 `claude mcp list`:它會逐一做 health check,並直接印出失敗原因(**實測**,見上方:`✘ Failed to connect — HTTP 404: SSE error: Non-200 status code (404)`、HTTP 405;project scope 未核准則顯示 `⏸ Pending approval`)。

> [VERIFY]: 斷線的常見成因與更完整的診斷路徑待查證。

---
## References
- MCP 官方文件(URL 待查證)
- 既有筆記:`tools/00-concept.md`、`workflows/3_study-plan.md:65`、`0_summary/slash-cmd.md`(`/mcp reconnect`)

> [VERIFY]: References 裡官方文件確切 URL 未查證,不可捏造連結。本篇是目前 vault 對 MCP 覆蓋最單薄的一個主題,建議實際連一次真實 MCP server 後大幅補寫。
