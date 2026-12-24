---
title: Remote Control
aliases: [Claude Code Remote Control]
tags: [claude-code, remote-control]
created: 2026-11-30
related: ["[[network-and-offline]]", "[[claude-code/10_environment/concept]]", "[[claude-code/11_remote-control/usecases]]", "[[claude-code/12_cloud/concept]]"]
---

# Remote Control

**Remote Control** 讓你用 claude.ai/code 或 Claude 手機 app，操作**在你自己電腦上跑**的 Claude Code session。

- Claude 和它跑的指令都在你的電腦上（Local、SSH 或 WSL environment）。
- 網頁和手機只是**連回這個 session 的視窗**。

> [!note] 查證
> CLI help 內容是實測（Claude Code 2.1.332，Windows 11，2026-11-28）。其他標「引自官方文件，未實測」的部分沒有實際連手機測過。

---
## 1. 為什麼要注意

在 claude.ai/code 和手機 app 上，Remote Control session 和 Cloud session **看起來一樣**。差別在 session 實際跑在哪裡：

| | Remote Control | Cloud |
| :-- | :-- | :-- |
| 在哪裡跑 | 你的電腦 | Anthropic 的雲端機器 |
| 電腦關機或關掉 `claude` | session **離線** | 照樣繼續跑 |

> 用 Remote Control 時，電腦不能關。

---
## 2. 圖解

```mermaid
flowchart LR
    P["手機 / 另一台電腦<br>claude.ai/code"] -->|"只顯示 session"| PC
    subgraph PC["你的電腦：claude process 一直在跑"]
        F["本機檔案"]
        M["本機 MCP server / hooks / 工具"]
    end
```

- 所有東西都在你的電腦上，手機只是遙控器。所以本機有的東西（檔案、MCP、hooks、私有網路、本機 DB）全部都能用。
- 網路流量怎麼走、關掉 app 後會怎樣，見 [network-and-offline.md](network-and-offline.md)。

---
## 3. 怎麼開

### 3.1 三種開法

- **Desktop app**：session details panel 的 **Environment** 卡片裡有 **Remote Control** 開關（見 [10_environment/concept.md](../10_environment/concept.md) <u>Section 3</u>）。
- **在 session 裡**：輸入 `/remote-control`（引自官方文件，未實測）。
- **CLI**（實測 `claude --help`）：
  - `claude --remote-control [name]`：開一個**一般的互動 session**，同時打開 Remote Control，可以順便取名。
  - `claude remote-control`：開一個**常駐 server**，下一節說明。

---
### 3.2 `claude remote-control` server 模式

以下都出自實測的 `claude remote-control --help`。

在要工作的資料夾執行這個指令，它會：
- 一開始就**先建好一個 session**，讓你可以馬上打字。
- 之後可以從手機或網頁**再開新的 session**，同時最多 32 個（`--capacity`）。

`--spawn` 決定新 session 開在哪：

| `--spawn` | 新 session 開在哪 |
| :-- | :-- |
| `same-dir`（預設） | 同一個資料夾 |
| `worktree` | 每個 session 各自一個 git worktree，需要是 git repo |
| `session` | 只跑一個 session，那個 session 結束時指令就結束 |

- 執行中按 `w` 可以在 `same-dir` 和 `worktree` 之間切換。

其他常用 flag：
- `--name <name>`：session 在 claude.ai/code 上顯示的名字。
- `-c, --continue`：接回這個資料夾上次的 session。超過大約 4 小時就找不到，會報錯。
- `--session-id <id>`：接回指定 ID 的 session。
- `--permission-mode <mode>`：新 session 的 permission mode。

> [!warning]
> 用 `--settings <file>` 時，從專案開的 session **不會**有 auto-compact，auto mode 也不會優先於這台電腦自己的設定。沒有 `--settings` 時，這兩項 Remote Control 會幫你打開。

---
## 4. 限制

- 電腦要保持開機（不能睡眠），`claude` process 也要一直跑。
- 帳號要有 Claude **subscription**。
- 第一次在某個資料夾用時，會問你要不要 trust 這個資料夾。
  - 沒有 terminal 可以回答時，要先在那個資料夾跑一次 `claude`。

---
## 5. 什麼時候用

- 本機做到一半，離開座位後想用手機或另一台電腦**繼續操作**。
- 任務需要本機的 build 環境、私有網路、本機 DB 或你自己的工具。

具體例子見 [usecases.md](usecases.md)。

> 如果任務只需要 repo 本身，而且希望電腦關了也繼續跑，改用 Cloud session，見 [12_cloud/concept.md](../12_cloud/concept.md)。

有些 tool 要 Remote Control 連線才有用，例如 `PushNotification` 的手機推播和 `SendUserFile`，見 [01-all-tools.md](../1_basic/tools/01-all-tools.md)。
