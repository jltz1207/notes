---
title: Claude Code session — desktop 側欄 metadata（local_*.json）
aliases: [local_*.json, claude-code-sessions, desktop sidebar metadata]
tags: [claude-code, session, desktop-app]
created: 2026-11-30
related:
  - "[[00-cli-vs-desktop]]"
  - "[[01-transcript]]"
  - "[[03-account-switching]]"
---

# Desktop 側欄 metadata（`local_*.json`）

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Python 3.14.2
> - 路徑佔位同 [00-cli-vs-desktop.md](00-cli-vs-desktop.md)：`<app>`、`<acctA>`（舊帳號）、`<acctB>`（目前帳號）、`<org>`
> - 欄位意義多半依名稱推論；desktop 沒有公開這個格式。

> [!summary] TL;DR
> - 位置：`<app>\claude-code-sessions\<accountUuid>\<orgUuid>\local_<id>.json`，一個 session 一個檔。
> - 用途是側欄顯示：標題、cwd、model、permission mode、封存狀態等；對話內容不在這裡。
> - 靠 `cliSessionId` + `cwd` 找到對應的 `.jsonl`。
> - 檔案裡沒有帳號 id 或 token；屬於哪個帳號，**只由它放在哪個資料夾決定**（實測）。

---
## 1. 放在哪、在決定什麼

### 1.1 檔案位置

> [!important] `local_*.json` 的完整路徑
> ```text
> C:\Users\jthlee\AppData\Local\Claude-Data\claude_<id>\claude-code-sessions\<accountUuid>\<orgUuid>\local_<sessionId>.json
> ```
> - 環境變數寫法：`%LOCALAPPDATA%\Claude-Data\claude_*\claude-code-sessions\...`
> - **不在** `~/.claude\` 底下：transcript 在 `~/.claude\projects\`，metadata 在 `AppData\Local\Claude-Data\`，兩者是不同的資料夾。

逐層看路徑（**實測**，本機的資料夾）：

```text
C:\Users\jthlee\AppData\Local\Claude-Data\
└── claude_<id>\                              ← <app>：這個 Windows 使用者的 desktop app 資料（本機只有 1 個）
    ├── config.json                           ← lastKnownAccountUuid（目前帳號，見 Section 3）
    ├── scratch-workspaces\                   ← 「No folder」session 的暫存 cwd
    ├── …                                     ← Cache、IndexedDB 等其他 app 資料，和 session 無關
    └── claude-code-sessions\                 ← session metadata 都在這裡
        ├── <acctA>\                          ← 第 1 層：Claude 帳號 uuid（舊帳號）
        │   └── <org>\                        ← 第 2 層：organization uuid
        │       ├── local_<sessionId>.json    ← 一個 session 一個檔（44 個）
        │       ├── deleted_<sessionId>       ← 已刪除的 session（9 個）
        │       ├── archived-sessions.idx
        │       ├── scheduled-tasks.json
        │       └── waiting-input
        └── <acctB>\                          ← 目前帳號
            └── <org>\
                ├── local_<sessionId>.json    ← 44 個
                ├── deleted_<sessionId>       ← 5 個
                └── …                         ← 同上
```

- 帳號是**資料夾的第 1 層**：換帳號，側欄就換讀另一個資料夾。
- 檔名的 `<sessionId>` 多半等於 transcript 的 `cliSessionId`，但不一定（[01-transcript.md](01-transcript.md) <u>Section 2.1</u>）。
- 同資料夾的其他檔案各是什麼，見 <u>Section 4</u>。

<br/>

> **`claude_<id>` 的 id 是什麼**：
>
> 這一層對應 **Windows 帳號**，不是 Claude 帳號；Claude 帳號是底下 `<accountUuid>` 那一層。
> - `Claude-Data\README.txt` 說這個資料夾放的是這個 Windows 帳號的設定、登入和 Cowork 資料；解除安裝不會刪，重裝會沿用。
> - **實測**：本機只有一個 `claude_pzs8sxrjxfjjc`，兩個 Claude 帳號都在它底下；`ant-device-registry.json`、`ccd-ids.json`、`ant-did` 都沒有這個字串。
> - id 怎麼產生的未查證。

<br/>

> **`<acctA>` / `<acctB>` 是什麼**：
>
> 本機登入過的兩個 Claude 帳號的 uuid，也就是 `claude-code-sessions\` 底下第 1 層資料夾的名稱。
> - `<acctA>` = `b6876a08…`，舊帳號：95 個 transcript 的 `session-owner` 都記著它。
> - `<acctB>` = `2a64d26e…`，目前帳號：`CLAUDE_CODE_ACCOUNT_UUID` 和 `config.json` 的 `lastKnownAccountUuid` 都是它（<u>Section 3</u>）。

---
### 1.2 它在決定什麼

Desktop 側欄列出哪些 session、每個顯示什麼標題、哪些已封存，都讀這些檔案。

> 側欄只讀**目前帳號**資料夾裡的 `local_*.json`。換帳號後側欄變空，就是這個原因（見 [03-account-switching.md](03-account-switching.md)）。

---
## 2. 檔案內容

### 2.1 範例（節錄）

```json
{
  "sessionId": "local_00eae296-…",
  "cliSessionId": "00eae296-…",
  "cwd": "C:\\Users\\jthlee\\Documents\\Jason-storage\\notes",
  "title": "Add a notes for postgre memory store …",
  "model": "claude-opus-5-5",
  "permissionMode": "auto",
  "isArchived": false,
  "adoptedFromOtherSurface": true,
  "fromCliTranscript": true
}
```

- `sessionId`：desktop 自己的 id，前面加 `local_`，檔名就是它。
- `cliSessionId`：對應的 transcript 檔名（`<cliSessionId>.jsonl`）。
- `cwd`：用來算出 transcript 在 `projects\` 底下的哪個資料夾。

---
### 2.2 和 transcript 怎麼接上

```mermaid
flowchart LR
    L["local_00eae296-….json"] -->|"cwd：C:\Users\jthlee\Documents\Jason-storage\notes"| P["projects/c--Users-jthlee-Documents-Jason-storage-notes/"]
    L -->|"cliSessionId：00eae296-…"| F["00eae296-….jsonl"]
    P --> F
```

- 兩個欄位缺一個就找不到 transcript。
- **實測**：兩個帳號資料夾各 44 個 `local_*.json`，全部都找得到對應的 `.jsonl`（44 / 44）。

---
### 2.3 實測：欄位統計

統計兩個帳號資料夾裡全部的 `local_*.json`：

| 欄位 | `<acctA>`（44 個） | `<acctB>`（44 個） |
|---|---|---|
| `fromCliTranscript: true` | 39 | 34 |
| `adoptedFromOtherSurface: true` | 39 | 34 |
| 有 `remoteMcpServersConfig` | 8 | 16 |
| `isArchived: true` | 1 | 4 |
| 有 `accountUuid` / `orgUuid` / `token` 之類的欄位 | 0 | 0 |

- 最後一行是重點：檔案本身不綁帳號，把它複製到另一個帳號的資料夾，就成了那個帳號的 session。`sync-all-desk-session` 就是靠這點運作（[04-sync-scenarios.md](04-sync-scenarios.md)）。
- 全部檔案出現過約 60 個 top-level 欄位，例如 `createdAt`、`lastActivityAt`、`effort`、`forkedFromSessionId`、`previousTitles`、`rewindEdges`。

<br/>

> **`fromCliTranscript` 是什麼**：
>
> 依名稱，是 desktop 把 CLI 建立的 transcript 收進側欄的標記；`adoptedFromOtherSurface` 數量完全相同，應該是同一件事（推論）。
> - 什麼時候、什麼條件下會收，**未實測**。
> - 但 transcript 端沒有任何一個檔案同時有 `cli` 和 `claude-desktop` 兩種 `entrypoint`（[01-transcript.md](01-transcript.md) <u>Section 1.2</u>），所以收進來不代表已經在 desktop 接續過。

<br/>

> **`remoteMcpServersConfig`**：
>
> 記錄這個 session 用到的 remote MCP connector（例如 Claude Docs）。
> - Connector 屬於當初的帳號。Session 換到另一個帳號後，這些 connector 可能無法使用（推論，未實測）。

---
## 3. 怎麼判斷目前是哪個帳號

| 來源 | 欄位 | 實測值 |
|---|---|---|
| Desktop 內 session 的環境變數 | `CLAUDE_CODE_ACCOUNT_UUID`、`CLAUDE_CODE_ORGANIZATION_UUID` | `<acctB>`、`<acctB 的 org>` |
| `<app>\config.json` | `lastKnownAccountUuid` | `<acctB>` |

- 兩個來源一致，都指向 `<acctB>`。
- `config.json` 裡還有 `oauth:tokenCache` 等登入資料，查看時只讀需要的欄位，不要整份貼出。

---
## 4. 同一個資料夾裡的其他檔案

| 檔案 | 用途（推論） | 會被 `sync-all-desk-session` 複製嗎 |
|---|---|---|
| `deleted_<id>` | 已刪除的 session 標記（`<acctA>` 9 個、`<acctB>` 5 個） | 不會 |
| `archived-sessions.idx` | 封存索引 | 不會 |
| `scheduled-tasks.json` | 排程任務 | 不會 |
| `waiting-input` | 等待使用者回應的狀態 | 不會 |

- 「不會複製」依 `sync-all-desk-session` 的 `SKILL.md` 和 README，引自該 skill 文件，未逐一實測。

---
## 5. 限制

- **改完要重新啟動 desktop app**：側欄才會出現新加入的 `local_*.json`（推論：app 啟動時掃描資料夾）。
- **格式沒有公開文件**：欄位和資料夾層級可能隨 app 更新改變，本篇只代表 6.28899.6。
