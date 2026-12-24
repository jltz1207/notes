---
title: Claude 2.0 — 嵌套對話：主對話派出子 session
aliases: [nested sessions, 嵌套對話, 主對話, sub-session, 側欄整理]
concept: claude2.0
topic: nested-sessions
tags: [claude-code, desktop-app, claude2.0, session]
created: 2026-11-30
related: ["[[claude-code/claude2.0/00-overview]]", "[[02-side-chat-and-split-view]]", "[[00-context-isolation]]", "[[00-cli-vs-desktop]]"]
---

# 嵌套對話：一個主對話管理多個 session

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Claude Code CLI 2.1.332
> - 來源縮寫見 [00-overview.md](00-overview.md)：影片 A、影片 B、官方文件。

> [!summary] TL;DR
> - 主對話可以把工作拆給**別的 session** 去做，再把結果收回來；子 session 會出現在側欄，可以單獨打開。
> - 主對話也能讀其他 session 在做什麼，所以可以把一個 session 當「管家」，不用自己翻舊對話。
> - 官方文件的說法是：Claude 可以列出你的其他 Code session、讀它們在做什麼、在它們之間傳訊息。
> - 本機有這些工具，但目前帳號的 47 個 session 裡，沒有一個是主對話派出來的（實測）；示範例子來自影片 B。
> - 側欄可以釘選、重新命名、分組，本機實測目前沒有自訂分組、沒有釘選。

---
## 1. 為什麼需要

### 1.1 問題：舊對話一長串，要自己找

> 我上次那個東京行程，是在哪個對話裡做的？

改版前（引自影片 B）：
- 一個對話做一件事。
- 要接續某個專案，得先在側欄一長串的舊對話裡找到它，再點進去。
- 一件事拆成幾部分，只能在同一個對話裡依序做。

---
## 2. 主對話派出子 session

### 2.1 圖解：影片 B 的東京 5 日遊

```mermaid
flowchart TD
    M["主對話：幫我規劃東京 5 日遊"] -->|"① 拆成三部分"| T["子 session：交通"]
    M -->|"①"| H["子 session：住宿"]
    M -->|"①"| F["子 session：美食"]
    T -->|"② 同時進行，各自回報"| R["主對話彙總：交通、住宿、美食"]
    H -->|"②"| R
    F -->|"②"| R
```

- 例子引自影片 B，本機未重現（示意）。
- ① 三個子 session 同時跑，側欄看得到三個。
- 影片 B 強調的差別：以前看不到每個子 agent 做了什麼，現在每個子 session 都列出來，可以點進去看。

---
### 2.2 和 subagent 有什麼不同

兩者都是「把工作交給另一個 Claude」，差在結果回到哪裡、使用者看不看得到。

| | Subagent | 子 session |
|---|---|---|
| 在哪裡看得到 | 主對話裡的 tool 結果、tasks 面板 | 側欄的獨立 session，可以打開、對話、停止 |
| 結果什麼時候回來 | 同一輪就回到主對話 | 子 session 結束一輪後才通知主對話 |
| transcript | 主 session 底下的 `subagents\agent-<id>.jsonl` | 自己的 `<id>.jsonl` |

- subagent 的 transcript 位置是實測（[../session/01-transcript.md](../session/01-transcript.md) <u>Section 2.3</u>）。
- 子 session 那一欄依本 session 可用工具的說明整理（`start_session`、`list_sessions` 的 `linked`、`startedBy` 欄位），推論，未實際派出子 session 驗證。
- Subagent 本身怎麼隔離 context，見 [../subagents/00-context-isolation.md](../subagents/00-context-isolation.md)。

---
### 2.3 實測：本機有這些工具，但沒用過

這個 session 本身就跑在 desktop Code 分頁裡，可用的工具中有這幾個（實測，本 session 的工具清單）：

| 工具 | 作用（依工具說明） |
|---|---|
| `start_session` | 開一個新 session，可以是主動提議、問使用者、或直接開始 |
| `list_sessions` | 列出其他 session；`linked: true` 只列這個 session 派出的「家族」 |
| `send_message` | 傳訊息給另一個 session |
| `search_session_transcripts` | 搜尋其他 session 的 transcript |

統計目前帳號的 47 個 `local_*.json`（實測）：

| 欄位 | 有值的數量 | 說明 |
|---|---|---|
| `spawnedFrom` | 5 | 5 個都是側邊對話（`btw: true`），見 [02-side-chat-and-split-view.md](02-side-chat-and-split-view.md) <u>Section 2.3</u>、<u>Section 2.4</u> |
| `forkedFromSessionId` | 6 | 從另一個 session fork 出來（含 5 個側邊對話） |

> 本機沒有任何一個 session 是主對話用 `start_session` 派出來的，所以 <u>Section 2.1</u> 的流程只能引用影片。

---
### 2.4 官方文件怎麼說（未實測）

- 「Start a task that Claude suggests」：Claude 提議一個任務時，按 **Start** 會在另一個 session 開始。
- 跨 session：Claude 可以列出你的其他 Code session、讀每個在做什麼、在它們之間傳訊息。
- 文件裡沒有「sub-session」或「嵌套對話」這個詞。

---
## 3. 主對話當「管家」：讀其他 session

### 3.1 圖解：影片 B 問「東京行程在哪」

```mermaid
flowchart TD
    Q["在主對話問：東京 5 日遊的彙總報告是什麼？"] --> A["Google Drive：沒找到"]
    A --> B["Gmail：沒找到"]
    B --> C["本機檔案、artifacts：沒找到"]
    C --> D["最近的其他對話：找到東京 5 日遊"]
    D --> OK["回答"]
```

- 主對話從來沒做過東京行程，是去讀了另一個 session 才答出來（引自影片 B，示意）。
- 影片 B 的用法：把一個 session 釘選在上面當主對話，之後只跟它對話，不用自己在 50 個、100 個舊對話裡找。

> 讀其他 session 要花 token；影片沒有說明搜尋範圍和成本。

---
## 4. 側欄怎麼整理

### 4.1 影片 B 的操作

每個 session 右邊的 `⋯` 選單可以：
- **釘選**：放到最上面。
- **重新命名**。
- **加入專案**：依「內部工作」「客戶總結」這類資料夾分類，不再是一長串。

---
### 4.2 官方文件

- 重新命名：打開 session，點標題列上的標題。
- 分組與排序：滑鼠移到 session 清單的標題上，出現 **Group and sort** 圖示。
- 封存的 session：**View all** › **Archived** 分頁。
- 釘選、sections 在讀過的頁面裡沒有寫。

---
### 4.3 實測：本機側欄目前的狀態

| section | 顯示 | 分組方式 | 排序 | session 數 |
|---|---|---|---|---|
| `pinned`（已釘選） | 是 | 不分組 | 最近活動 | 0 |
| `routines`（排程任務） | 否 | 不分組 | 最近活動 | 0 |
| `sessions` | 是 | 依 project | 最近活動 | — |

- 自訂分組：沒有（`list_groups` 回傳「No custom sidebar groups」）。
- 標題來源：目前帳號 47 個 session 裡，`titleSource` 是 `user`（手動改名）3 個、`auto` 9 個、沒有記錄 35 個；4 個有 `previousTitles`（改過名）。
- 這些設定存在 desktop 的 metadata，不在 transcript 裡，見 [../session/02-desktop-metadata.md](../session/02-desktop-metadata.md)。

---
## 5. 限制

- **派子 session 沒有實測**：<u>Section 2</u>、<u>Section 3</u> 的流程都引自影片 B；要驗證得實際開一個主對話派工。
- **子 session 不共用 context**：每個 session 有自己的 transcript；主對話知道的事，子 session 要靠任務說明才知道（推論，依 [../session/01-transcript.md](../session/01-transcript.md) 的檔案結構）。
- 同一個 session 不要從兩個地方同時接續，見 [../session/03-account-switching.md](../session/03-account-switching.md) <u>Section 3.1</u>。
