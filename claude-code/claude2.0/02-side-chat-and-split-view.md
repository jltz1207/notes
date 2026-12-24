---
title: Claude 2.0 — 側邊對話（/btw）與分割視窗
aliases: [side chat, btw, 側邊對話, split view, 分割視窗, 分屏]
concept: claude2.0
topic: side-chat-and-split-view
tags: [claude-code, desktop-app, claude2.0, session]
created: 2026-11-30
related: ["[[claude-code/claude2.0/00-overview]]", "[[01-nested-sessions]]", "[[03-context-and-cost]]"]
---

# 側邊對話與分割視窗：主對話在跑時，同時做別的事

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Claude Code CLI 2.1.332
> - 來源縮寫見 [00-overview.md](00-overview.md)：影片 A、影片 B、官方文件。

> [!summary] TL;DR
> - **側邊對話**：在主對話旁邊開一個小視窗問問題，回答**不會加進主對話的 context**。開法：`Ctrl+;`（macOS `Cmd+;`）或輸入 `/btw`。
> - 側邊對話讀得到主對話到當下為止的所有內容，所以適合問「它現在在做什麼」。
> - 實測：側邊對話在 desktop 裡是一個獨立的 session，metadata 記著 `btw: true`、`sideSession: true` 和它的主對話 id。
> - 實測（例子 `724f969e`）：開側邊對話時，主對話的 transcript 被複製到新的 `.jsonl` 開頭（522 行），之後的問答只寫進這個新檔案，主對話的 transcript 裡找不到；effort 也從 `medium` 降到 `low`。
> - **分割視窗**：在同一個視窗並排看多個 session。開法：`Alt` + 點側欄的 session，或右鍵 › **Open in** › **Split view**。

---
## 1. 為什麼需要

### 1.1 問題：在主對話裡插問，會弄亂它的 context

> 主對話正在跑一個長任務，我看不懂它在做什麼，想問一下。

直接在主對話裡問「你在做什麼」：
- 問題和回答都會寫進主對話的 context。
- 之後每一輪都要帶著這段閒聊，佔 token，也可能干擾它原本的工作（引自影片 B）。

另一個問題：同時進行好幾個對話時，要在側欄點來點去切換（引自影片 B）。

> 側邊對話解決第一個問題，分割視窗解決第二個。

---
## 2. 側邊對話（`/btw`）

### 2.1 圖解：同一個問題，問在哪裡差很多

```mermaid
flowchart LR
    subgraph BAD["直接在主對話問"]
        M1["主對話 context"] -->|"加入：你在做什麼？＋回答"| M1b["主對話 context 變長"]
    end
    subgraph GOOD["在側邊對話問"]
        M2["主對話 context"] -.->|"側邊對話讀得到"| S["側邊對話：你在做什麼？用簡單的話說"]
        S -->|"回答只留在側邊對話"| S
        M2 -->|"不變"| M2b["主對話 context"]
    end
```

- 左邊：問答寫回主對話。右邊：側邊對話單向讀取主對話，回答不寫回去（官方文件）。
- 例子是影片 B 的操作：主對話在工作時，在側邊對話請它「用簡單的話告訴我主對話在做什麼」。

---
### 2.2 怎麼開

| 方式 | 來源 |
|---|---|
| `Ctrl+;`（Windows）、`Cmd+;`（macOS） | 官方文件 |
| 輸入 `/btw` | 官方文件 |
| session 右上角 `⋯` › 側邊對話 | 影片 B |

官方文件的重點：
- 側邊對話讀得到主對話**到開啟當下為止**的所有內容（實測確認，見 <u>Section 2.4</u>）。
- 回答不會自動加進主對話（實測確認，見 <u>Section 2.4</u>）。
- 在 local、SSH、WSL、cloud session 都能用；沒有寫版本或方案限制。

> 影片 B 也用它問和主對話無關的事，例如主對話在做工作時，順便問自己忘了的東西。

---
### 2.3 實測：本機有幾個側邊對話

目前帳號有 47 個 `local_*.json`，其中 5 個帶 `spawnedFrom`，5 個都是側邊對話（`btw: true`）：

| 側邊對話 | 開啟時間 | 標題 | 對話輪數 |
|---|---|---|---|
| `20baf5a5` | 09:38 | Side chat | 沒有記錄 |
| `5ac68d82` | 09:43 | Side chat | 沒有記錄 |
| `724f969e` | 10:30 | btw: what is the best way to sync memory and claude.md among dev... | 5 |
| `997ddcde` | 16:33 | Side chat | 沒有記錄 |
| `2a1164b4` | 16:33 | Side chat | 沒有記錄 |

- 5 個都從同一個主對話 `local_d6817b23`（「Syncing Claude Desktop sessions across accounts」）開出來。
- 只有 `724f969e` 真的問過問題；其他 4 個標題停在預設的「Side chat」，而且都已封存（`isArchived: true`）。推論是開了沒問就關掉。
- 5 個都有 `btwLoweredFrom: "medium"`、`effort: "low"`，主對話是 `effort: "medium"`。所以側邊對話會把 effort 從主對話的 `medium` 降到 `low`。

> 下一節用唯一有內容的 `724f969e` 當例子。

---
### 2.4 例子：側邊對話 `724f969e` 存了什麼

這個側邊對話問的是「what is the best way to sync memory and claude.md among devices」。

**① 時間線**（時間是 UTC+8，取自 transcript 的 `timestamp`）：

```mermaid
sequenceDiagram
    participant M as 主對話 local_d6817b23（當時寫入 7f8faa8d.jsonl）
    participant S as 側邊對話 local_724f969e（寫入 724f969e.jsonl）
    M->>M: 10:25:41 最後一則回答：commit 了合併後的 README
    M->>S: 10:30:30 開側邊對話：複製 7f8faa8d.jsonl 的前 522 行
    S->>S: 10:30:48 問：best way to sync memory and claude.md
    S->>S: 10:32–10:33 再問 3 題：看得到主對話嗎？能用 tool 嗎？有存起來嗎？
    M->>M: 10:34:46 主對話繼續工作，只寫進 7f8faa8d.jsonl
    S->>S: 16:33:19 問：give me the session id of this
```

- 側邊對話開啟時，把主對話到當下為止的 transcript 複製一份，所以「讀得到開啟當下為止的內容」（<u>Section 2.2</u>）就是這份複本。
- 10:34:46 之後主對話的內容，側邊對話看不到；側邊對話的問答也沒有寫回主對話（見 ④）。

---

**② 檔案位置**：

#### Transcript Location
```text
~\.claude\projects\C--Users-jthlee-Documents-Jason-codespace-dev-jason-plugins\
|
├── 7f8faa8d-….jsonl          ← 開側邊對話時主對話正在寫的 transcript（現在 796 行；開啟前的內容是第 1–519 行）
├── f476d7b8-….jsonl          ← 主對話目前（cliSessionId）指向的 transcript，10:49 重新啟動 CLI 時建立
|
├── 724f969e-….jsonl          ← 側邊對話的 transcript（652 行）
└── 724f969e-…\
    └── custom-title.json     ← {"customTitle":"btw: what is the best way to sync memory and claude.md among dev..."}
```

#### Metadata Location
```text
%LOCALAPPDATA%\Claude-Data\claude_<id>\claude-code-sessions\<acctB>\<orgUuid>\
├── local_d6817b23-….json     ← 主對話的 metadata
└── local_724f969e-….json     ← 側邊對話的 metadata
```

- 兩個 transcript 在同一個資料夾，因為 `cwd` 相同（`sharedFolder: true`）。
- 側邊對話的檔案結構和一般 session 一樣：一個 `.jsonl`、一個同名資料夾、一個 `local_*.json`。

<br/>

> **主對話為什麼有兩個 transcript**：
>
> - 主對話的 `local_d6817b23-….json` 裡，`cliSessionId` 現在是 `f476d7b8`。
> - `7f8faa8d` 列在它的 `priorCliSessionIds` 裡，是主對話較早使用的 transcript。
> - 一個 desktop session 可以先後用好幾個 CLI session id，見 [../session/01-transcript.md](../session/01-transcript.md) <u>Section 2.1</u>。

<br/>

> **每次重新啟動 CLI，就換一個新的 transcript**：
>
> 主對話 `local_d6817b23` 從頭到尾只有這一個 desktop id，但先後寫過 6 個 transcript：
>
> ```text
> f1e48978 → 86c486dc → 786d1b8c → 7f8faa8d → 6616c7e2 → f476d7b8
>  09:15      10:01      10:12      10:15      10:45      10:49（UTC+8，各檔建立時間）
> ```
>
> - 每換一個，新檔案的 `derived-from` 記一筆 `via: "launch"`：desktop 重新啟動了 CLI process，新 process 拿到新的 CLI id（實測）。
> - 新 transcript 會先複製之前的整段歷史：例如 `7f8faa8d` 的第 18 行就是 09:15 的第一則訊息（實測）；其他幾個檔案推論也一樣，沒有逐一核對。
> - Desktop 只更新 metadata：`cliSessionId` 換成新的 id，舊的移進 `priorCliSessionIds`。
> - 什麼會觸發重新啟動（重開 app、切 model 等），未查證。

<br/>

---

**③ Metadata：`local_724f969e-….json`**（節錄）：

```json
{
  "sessionId": "local_724f969e-…",
  "cliSessionId": "724f969e-…",
  "title": "btw: what is the best way to sync memory and claude.md among dev...",
  "titleSource": "auto",
  "previousTitles": ["btw: what is the best way to sync memory and claude.md among dev…", "Side chat"],
  "effort": "low",
  "btwLoweredFrom": "medium",
  "completedTurns": 5,
  "forkedFromSessionId": "local_d6817b23-…",
  "spawnedFrom": {
    "sessionId": "local_d6817b23-…",
    "taskId": "task_239dbec4",
    "sideSession": true,
    "userFork": true,
    "btw": true,
    "sharedFolder": true,
    "name": "syncing-claude-deskto-3"
  }
}
```

- **從哪裡來**記了兩次：`forkedFromSessionId` 和 `spawnedFrom.sessionId` 都是主對話。
- **是側邊對話**：`btw: true`、`sideSession: true`。一般的 fork 只有 `forkedFromSessionId`，沒有 `spawnedFrom`。
- **標題**：一開始是「Side chat」，問了第一題後自動改成 `btw: ` 加上問題的開頭（`previousTitles` 留著舊標題）。
- **`name`**：主對話標題縮寫加流水號；5 個側邊對話是 `syncing-claude-desktop-s`、`syncing-claude-deskto-2` 到 `syncing-claude-deskto-5`（推論是流水號，依名稱判斷）。

---

**④ Transcript：`724f969e-….jsonl` 的 652 行**：

```mermaid
flowchart TD
    A["第 1–522 行：從 7f8faa8d.jsonl 複製<br>505 行的 sessionId 是 7f8faa8d<br>17 行是沒有 sessionId 的 file-history"] --> B["第 523–527 行：側邊對話自己的開頭<br>custom-title、mode、atis-latch、tools-used、derived-from"]
    B --> C["第 550 行：第一個問題<br>system-reminder：你是從主對話 fork 出來的<br>＋ what is the best way to sync memory..."]
    C --> D["第 551–652 行：後面 4 題的問答<br>sessionId 都是 724f969e"]
```

- **複製的部分**：第 1–519 行和 `7f8faa8d.jsonl` 的第 1–519 行逐字相同；第 520–522 行（`bridge-session`、`custom-title`、`agent-name`）和主對話的不同，但 `sessionId` 仍是 `7f8faa8d`。
- **接得上**：第 550 行的 `parentUuid` 往回追，接到第 513 行（第 512 行是 `7f8faa8d` 最後一則回答，第 513 行是緊接著的 `stop_hook_summary`），所以模型看到的是一條連續的對話。
- **`derived-from`**（第 527 行）：記下來源鏈，共 20 筆，列出主對話先前用過的 CLI session（例如 `f1e48978`、`86c486dc`、`786d1b8c`）。

第 550 行的第一個 user 訊息前面，desktop 自動加了一段 system-reminder，重點：
- 使用者從這裡 fork 出來，要在旁邊問問題。
- 這裡說的話**不會自動回報**給主對話 `local_d6817b23`。
- 需要時可以用 `SendMessage` 傳訊息給主對話。
- 和其他 session 共用資料夾：只 commit 自己改的檔案，不要 stash、reset 或切 branch。

<br/>
> **側邊對話的問答有沒有寫回主對話**：
>
> 在 3 個檔案裡搜尋問題原文「best way to sync memory」：
>
> | 檔案 | 出現次數 |
> |---|---|
> | `724f969e-….jsonl`（側邊對話） | 19 |
> | `7f8faa8d-….jsonl`（主對話，開側邊對話時） | 0 |
> | `f476d7b8-….jsonl`（主對話，現在） | 0 |
>
> 主對話的 transcript 完全沒有這個問題，所以側邊對話不佔主對話的 context。

---
## 3. 分割視窗

### 3.1 怎麼開

| 動作 | 方式 | 來源 |
|---|---|---|
| 並排打開一個 session | `Alt` + 點側欄的 session（macOS `Option`） | 官方文件 |
| 同上 | 右鍵 session › **Open in** › **Split view** | 官方文件 |
| 同上 | session 的 `⋯` › 開啟 › 分割視窗 | 影片 B |
| 在獨立視窗打開 | `Ctrl` + 點 session（macOS `Cmd`） | 官方文件 |
| 從分割畫面移除目前的 session | `Ctrl+Alt+W`（macOS `Cmd+Ctrl+W`） | 官方文件 |

- 分割畫面中，沒有焦點的那一格會變暗（官方文件）。
- 影片 B：同一個畫面可以開 3 到 5 個 session 同時進行，「只要你看得過來」。

---
### 3.2 實測：讀目前的視窗版面

用 `get_window_layout` 讀這個 session 所在的視窗（只讀，沒有改版面）：

```json
{
  "main_window": {
    "tab": "code",
    "sidebar_collapsed": false,
    "panes": [{ "index": 0, "col": 0, "row": 0, "kind": "session", "focused": true, "is_this_session": true }]
  },
  "popout_windows": { "sessions": [], "other_windows": 0 }
}
```

- 目前只有 1 格，沒有分割，也沒有獨立視窗。
- 每一格有 `col` / `row`，所以版面是格狀排列（推論）。
- 沒有實際開分割畫面測試。

---
## 4. 該用哪一個

```mermaid
flowchart TD
    Q["主對話正在跑，我想..."] --> A{"要不要影響主對話？"}
    A -->|"不要：它在做什麼？用簡單的話說"| BTW["側邊對話 /btw"]
    A -->|"要：改方向、補需求"| MAIN["直接在主對話說"]
    Q --> B{"要同時盯好幾個 session？"}
    B -->|"是：主對話＋兩個子 session"| SPLIT["分割視窗"]
    B -->|"⚠️ 要交給另一個 Claude 去做事"| NEST["派子 session，見 01-nested-sessions"]
```

- 側邊對話是「問」，不是「派工」：要另一個 Claude 去做事，用 [01-nested-sessions.md](01-nested-sessions.md)。
- 分割視窗只是顯示方式，不改變任何 session 的 context。

---
## 5. 限制

- **側邊對話的回答不會回到主對話**：實測主對話的 transcript 裡沒有側邊對話的問題（<u>Section 2.4</u>）；要主對話知道，得自己在主對話說一次，或請側邊對話用 `SendMessage` 傳過去。
- **側邊對話會留下 session**：實測它有自己的 `local_*.json` 和 `.jsonl`，而且開頭複製了主對話的整段歷史（`724f969e` 的 652 行裡有 522 行是複本）；側欄會不會列出它、會不會被自動清掉，未實測。
- 分割視窗的格數上限，官方文件沒有寫；影片 B 的「3 到 5 個」是使用建議，不是限制。
