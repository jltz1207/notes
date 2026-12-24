---
title: Claude Code session — transcript（.jsonl）
aliases: [transcript, jsonl, cliSessionId, session-owner]
tags: [claude-code, session, transcript]
created: 2026-11-30
related: ["[[00-cli-vs-desktop]]", "[[02-desktop-metadata]]", "[[claude-code/memory/00-concept]]"]
---

# Transcript（`.jsonl`）：CLI 和 desktop 共用的對話內容

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Claude Code CLI 2.1.332、Python 3.14.2
> - 路徑佔位同 [00-cli-vs-desktop.md](00-cli-vs-desktop.md)：`<home>`、`<acctA>`（舊帳號）、`<acctB>`（目前帳號）

> [!summary] TL;DR
> - 位置：`<home>\.claude\projects\<編碼後的 cwd>\<cliSessionId>.jsonl`，旁邊同名資料夾放 subagent transcript 和 `tool-results\`。
> - 每行一個 JSON event，`type` 不只 `user` / `assistant`，還有 `custom-title`、`permission-mode`、`file-history-snapshot` 等（實測）。
> - CLI 和 desktop 寫同一種格式，用 `entrypoint` 欄位區分（`cli` / `claude-desktop`）。
> - 實體檔案不分帳號；但 132 個裡有 95 個帶 `session-owner` 事件，記錄建立者的帳號 uuid（實測）。原文「transcript 沒有帳號」要收窄成「沒有依帳號分資料夾」。

---
## 1. 放在哪

### 1.1 路徑

```text
<home>\.claude\projects\
└── C--Users-jthlee-Documents-Jason-storage-notes--claude-worktrees-notes-refactor-claude\
    |
    ├── e027429f-….jsonl          ← 一個 session 一個檔
    ├── e027429f-…\               ← 同名資料夾：subagent、太長的 tool 輸出等
    |
    ├── b6aa9309-….jsonl
    └── b6aa9309-…\
```

每個檔案各存什麼，見 <u>Section 2</u>。

- 資料夾名稱是 cwd 把所有非英數字元換成 `-`，規則和實測見 [../memory/00-concept.md](../memory/00-concept.md) <u>Section 1.2</u>。
- 和 memory 不同：transcript 依 **cwd** 分，memory 依 **git repo 根目錄**分。所以上面這個 worktree 資料夾裡沒有 `memory\`（[../memory/00-concept.md](../memory/00-concept.md) <u>Section 2.2</u>）。
- 檔名就是 `cliSessionId`，desktop 的 `local_*.json` 用這個 id 找到它（[02-desktop-metadata.md](02-desktop-metadata.md)）。

---
### 1.2 誰會寫入

CLI 和 desktop 都寫到這裡，每則 `user` / `assistant` 事件帶 `entrypoint` 欄位。**實測**，統計本機全部 132 個 `.jsonl`：

| `entrypoint` | 數量 |
|---|---|
| `cli` | 107 |
| `claude-desktop` | 24 |
| `sdk-cli` | 1 |

> 沒有一個 transcript 同時出現兩種 `entrypoint`，所以 desktop 收進側欄的 CLI session（`fromCliTranscript`）在本機還沒被 desktop 接續寫入過（推論）。

---
## 2. 每個檔案存什麼

### 2.1 總覽

一個 session 在 project 資料夾裡最多有這些檔案（**實測**，掃過本機全部 project 資料夾）：

```text
<project 資料夾>\
├── <id>.jsonl                      ← ① 主 transcript：對話本身 + session 狀態
├── <id>\
│   ├── subagents\
│   │   ├── agent-<agentId>.jsonl   ← ② subagent 自己的對話
│   │   └── agent-<agentId>.meta.json ← ③ 這個 subagent 的設定
│   ├── tool-results\
│   │   └── <隨機名>.txt            ← ④ 太長、沒直接放進 transcript 的 tool 輸出
│   └── custom-title.json           ← ⑤ 手動改過的標題
└── <id>.desktop-released.json      ← ⑥ desktop 刪除 session 時留下的紀錄
```

- 只有 ① 一定存在，② 到 ⑥ 有用到才會出現。
- 對話內容只在 ① 和 ②；其餘檔案都很小，或只是 ① 的附件。

<br/>

> **`<id>` 是什麼**：
>
> 就是 session id（UUID），每個 session 一個；事件裡的 `sessionId`、desktop 的 `cliSessionId` 都是這個值（實測：132 個裡 128 個檔名和內容的 `sessionId` 完全一致）。
> - **例外 1：fork**：新 session 拿到新 id，但開頭複製過來的歷史仍是來源的 id（例：`724f969e….jsonl` 前 505 行是 `7f8faa8d…`），並用 `derived-from` 事件記下來源。
> - **例外 2：desktop**：側欄的 `local_<id>` 可能先後對應好幾個 transcript，舊的記在 `priorCliSessionIds`（88 個裡 12 個不一致）；什麼操作會換新 transcript 未實測。

<br/>

| 檔案 | 本機數量 | 實測時看到的欄位 |
|---|---|---|
| ① `<id>.jsonl` | 132 | 見 <u>Section 2.2</u> |
| ② `subagents\agent-<agentId>.jsonl` | 6 | `agentId`、`isSidechain`、`message`、`parentUuid`、`sessionId`… |
| ③ `subagents\agent-<agentId>.meta.json` | 6 | `agentType`、`description`、`model`、`spawnDepth`、`toolUseId`、`finished`… |
| ④ `tool-results\*.txt` | 11 | 純文字，最大的一個 247,453 bytes |
| ⑤ `custom-title.json` | 28 | 只有 `customTitle` |
| ⑥ `<id>.desktop-released.json` | 9 | `v`、`releasedAt`、`reason`（實測值是 `"delete"`） |

---
### 2.2 ① `<id>.jsonl`：每行一個 event

每行是一個 JSON 物件，用 `type` 區分。以本 worktree 裡最大的 session（`e027429f`，2157 行）為例，依用途分成四類：

**對話本身**：送給模型、模型回覆的內容。

| `type` | 行數 | 存什麼（實測） |
|---|---|---|
| `assistant` | 425 | 模型的一個 content block：`tool_use` 254、`thinking` 121、`text` 50 |
| `user` | 270 | `tool_result` 254（tool 跑完的輸出）、使用者打的文字 16 |
| `attachment` | 149 | 附加進 context 的內容（`attachment`、`rendered` 欄位） |
| `system` | 19 | 系統事件（`durationMs`、`messageCount` 等欄位） |

- 每行 `assistant` 只放一個 content block，所以一則模型回覆會拆成好幾行（thinking、每個 tool call、文字各一行），`assistant` 因此比 `user` 多（依統計推論）。
- `tool_use` 和 `tool_result` 都是 254，一個 tool call 對應一個結果。

<br/>

**Session 狀態**：標題、模式這類描述 session 本身的資訊，不是對話內容。

| `type` | 行數 | 存什麼（欄位，實測） |
|---|---|---|
| `ai-title` | 107 | 自動產生的標題（`aiTitle`） |
| `agent-name` | 107 | session 名稱（`agentName`） |
| `permission-mode` | 107 | 當下的 permission mode（`permissionMode`） |
| `mode` | 107 | 模式（`mode`） |
| `session-owner` | 107 | 建立者帳號（`accountUuid`、`organizationUuid`，見 <u>Section 3.2</u>） |
| `worktree-state` | 107 | 是否在 worktree（`worktreeSession`） |
| `last-prompt` | 106 | 最後一則使用者 prompt（`lastPrompt`、`leafUuid`） |

- 這些行數都在 106–107，推論是每輪對話寫一次，讀取時以最後一筆為準。
- 標題、permission mode 在 transcript 裡就有，所以 CLI 不靠 desktop 的 metadata 也能列出 `/resume`（推論）。

<br/>

**Rewind 用**：

| `type` | 行數 | 存什麼（欄位，實測） |
|---|---|---|
| `file-history-snapshot` | 22 | 檔案快照（`snapshot`、`messageId`） |
| `file-history-delta` | 73 | 單一檔案的修改（`trackingPath`、`backup`、`snapshotMessageId`） |

<br/>

**API 請求紀錄**：

| `type` | 行數 | 存什麼（欄位，實測） |
|---|---|---|
| `api-request` | 122 | 每次呼叫 API 的參數（`params`、`cacheControl`、`requestDigest`） |
| `api-request-blob` | 83 | 請求內容（`hash`、`message`） |
| `api-request-shape` | 2 | 請求結構（`shape`、`shapeHash`） |
| `data-flow-records` | 129 | `records`、`snapshot` |

- 用途是從欄位名推論的，未查證。
- 其他行數很少的 `type`：`tools-used`（5）、`queue-operation`（2）、`derived-from`（1）、`atis-latch`（107）。

<br/>

> **`user` / `assistant` 事件的共通欄位**：
>
> `cwd`、`gitBranch`、`sessionId`、`parentUuid`、`uuid`、`timestamp`、`version`、`entrypoint`、`isSidechain`（實測）。
> - `parentUuid` 指向上一個事件，把整個 session 串成一條鏈。
> - 原文說格式是 append-only（只往後追加）；本篇沒有實測驗證。

---
### 2.3 ② ③ `subagents\`：subagent 的對話另外存

- 主 session 呼叫 subagent 時，subagent 的對話寫到 `subagents\agent-<agentId>.jsonl`（實測，本機 6 個）。主 `.jsonl` 裡是否也有一份完整內容，未逐一比對。
- 每行格式和主 transcript 相同，多了 `agentId`；`isSidechain` 用來標示這是支線對話。
- 旁邊的 `.meta.json` 記錄 subagent 的類型（`agentType`）、任務描述（`description`）、model、是哪個 tool call 叫出來的（`toolUseId`）、是否已結束（`finished`）。

> 這也是為什麼 subagent 看不到主對話：它有自己的 transcript，見 [../subagents/00-context-isolation.md](../subagents/00-context-isolation.md)。

---
### 2.4 ④ `tool-results\`：太長的 tool 輸出

Tool 輸出太長時，完整內容寫到 `tool-results\<隨機名>.txt`，主 `.jsonl` 的 `tool_result` 只放檔案路徑和前 2KB 預覽。**實測**，某個 session 的 `tool_result` 內容（節錄，路徑已縮寫）：

```text
…\f1e48978-…\tool-results\b3ywvbm82.txt

Preview (first 2KB):
ConvertFrom-Json : Invalid object passed in, ':' or '}…
```

- 那個 `.txt` 是 247,453 bytes，全部放進 transcript 會讓 context 暴增。
- 多長才會另存，門檻未查證。

---
### 2.5 ⑤ ⑥ 兩個小檔案

- **`custom-title.json`**：只有 `{"customTitle": "..."}` 一個欄位。依名稱推論是手動改名後的標題；自動產生的標題在 `.jsonl` 的 `ai-title`。
- **`<id>.desktop-released.json`**：放在 project 資料夾根目錄，不在 `<id>\` 裡。實測內容是 `{"v": 1, "releasedAt": "2026-11-27T07:37:02.561Z", "reason": "delete"}`，推論是 desktop 刪除 session 時留下的紀錄；對應的 `.jsonl` 會不會一起刪掉未實測。

---
## 3. 帳號

### 3.1 不依帳號分資料夾

- 路徑裡沒有帳號這一層，同一個 Windows 使用者底下的所有 Claude 帳號都寫到同一個 `projects\`。
- **實測**：舊帳號 `<acctA>` 在 desktop 有 44 個 `local_*.json`，每個的 `cliSessionId` 都能在 `projects\` 找到對應的 `.jsonl`（44 / 44）。目前帳號 `<acctB>` 也是 44 / 44。

---
### 3.2 但 transcript 裡可能記著帳號

**實測**，`session-owner` 事件的欄位：

```json
{ "type": "session-owner", "accountUuid": "<acctA>", "organizationUuid": "<org>", "sessionId": "1e54a4ec-…" }
```

統計 132 個 `.jsonl`：

| 情況 | 數量 |
|---|---|
| 有 `session-owner`，帳號是 `<acctA>` | 95 |
| 有 `session-owner`，帳號是 `<acctB>` | 0 |
| 沒有 `session-owner` | 37 |

> [!note] 和原文說法的差異
> 原文：「Transcript 沒有分帳號」。
> - 成立的部分：**存放位置**不分帳號，任何帳號都讀得到、寫得到同一個檔（<u>Section 3.1</u>）。
> - 不成立的部分：95 個 transcript 的**內容**記著建立者的帳號 uuid。
> - 目前帳號 `<acctB>` 開的 session（包括這次）沒有 `session-owner`，所以哪些情況會寫入它未查證。
> - `claude --resume` 會不會依 `session-owner` 過濾，本篇未實測；原文觀察是 CLI 列得出所有帳號的 transcript。

---
## 4. 限制與細節

- **Transcript 不會自動跨環境**：WSL 的 `~/.claude` 是另一個資料夾，cwd 編碼也不同（`-mnt-c-...`），要用 `sync-wsl` 複製並改寫 `cwd`，見 [04-sync-scenarios.md](04-sync-scenarios.md)。
- **兩邊同時接續同一個 session 會寫同一個檔**：可能發生 race condition，見 [03-account-switching.md](03-account-switching.md) <u>Section 3.1</u>。
- 檔案裡含完整對話與 tool 輸出，可能有敏感資料，不適合放進 git 同步。
