---
title: Claude 2.0 — 這個說法指什麼、包含哪些功能
aliases: [Claude 2.0, Claude desktop 改版, Code tab 新功能]
concept: claude2.0
topic: overview
tags: [claude-code, desktop-app, claude2.0]
created: 2026-11-30
related:
  - "[[01-nested-sessions]]"
  - "[[02-side-chat-and-split-view]]"
  - "[[03-context-and-cost]]"
  - "[[04-slash-commands-and-mods]]"
  - "[[05-artifacts]]"
---

# 「Claude 2.0」指什麼：功能總表

> [!info] 查證
> - 查證日期：2026-11-30
> - 環境：Windows 11、Claude desktop app 6.28899.6、Claude Code CLI 2.1.332
> - 來源縮寫（全資料夾通用）：
>     - **影片 A**：李厂长来了〈全新 Claude 2.0：你需要了解的 10 個新功能〉，2026-11-20，13:50。**沒有字幕**，只用了說明欄和章節。
>     - **影片 B**：李哈利 | AI〈別再只會打字對話了！Claude 全新升級版實測〉，2026-11-01，17:28，有逐字稿。
>     - **官方文件**：`code.claude.com/docs/en/desktop`、`/artifacts`、`/plugins/mods/interface`（2026-11-30 讀取）。
> - 每個說法標來源：**實測**、引自影片 A / B、引自官方文件、**推論**。

> [!summary] TL;DR
> - 「Claude 2.0」不是官方名稱，是影片創作者對 desktop app 近期一連串改版的叫法；官方文件裡沒有這個詞。
> - 這組筆記只寫 **desktop 的 Code 分頁**：多 session、側邊對話與分割視窗、context 用量、slash command 與 mods、artifacts。
> - 遠端控制、雲端 Projects、Cowork 併入 Claude 只在本篇總表帶過，沒有另開一篇。

---
## 1. 為什麼叫「2.0」

### 1.1 是影片的說法，不是官方版本號

- 影片 A 的說明欄寫「Claude 2.0 迎來史上最大改版」，影片 B 開頭也說「變成了 2.0 的版本」。
- 本機的版本號是 desktop app 6.28899.6、CLI 2.1.332，都和「2.0」無關（實測）。
- 讀過的三頁官方文件都沒有出現「Claude 2.0」。

> 所以下面講的是「近期 desktop app 加了哪些功能」，不是某個特定版本。

---
### 1.2 兩支影片都在講同一件事

影片 A 說明欄的主軸是 Claude Code「不再只是寫程式」，從聊天助手變成能同時處理多個任務的工作平台。影片 B 的開場也一樣：現在有一個「主的對話」，其他都圍繞它運作。

```mermaid
flowchart LR
    OLD["以前：一個對話做一件事<br>要自己在對話之間切換"] -->|"改版後"| NEW["一個主對話"]
    NEW --> S1["派出子 session<br>（01-nested-sessions）"]
    NEW --> S2["旁邊開側邊對話、分割視窗<br>（02-side-chat-and-split-view）"]
    NEW --> S3["看 context 用量、省 token<br>（03-context-and-cost）"]
    NEW --> S4["slash command、mods 改造工作方式<br>（04-slash-commands-and-mods）"]
    NEW --> S5["產出 artifacts：文件、簡報、儀表板<br>（05-artifacts）"]
```

- 每個分支對應一篇筆記，括號裡是檔名。

---
## 2. 功能總表

| 功能 | 影片 A | 影片 B | 官方文件 | 本機實測 | 寫在哪 |
|---|---|---|---|---|---|
| 主對話派出子 session、session 互相讀取 | 升級一（嵌套對話） | ✅ 東京 5 日遊示範 | ✅ | 工具存在；本機沒有用過 | [01-nested-sessions.md](01-nested-sessions.md) |
| 側欄釘選、重新命名、分組 | — | ✅ | 部分 | ✅ | [01-nested-sessions.md](01-nested-sessions.md) |
| 側邊對話（`/btw`） | ✅ | ✅ | ✅ | ✅ 5 個 | [02-side-chat-and-split-view.md](02-side-chat-and-split-view.md) |
| 分割視窗 | ✅ | ✅ | ✅ | 只讀了版面狀態 | [02-side-chat-and-split-view.md](02-side-chat-and-split-view.md) |
| Context 用量面板 | — | ✅ 100 萬 token | ✅ | `/context` 用過 17 次 | [03-context-and-cost.md](03-context-and-cost.md) |
| `/advisor`、`/insights` | — | ✅ | ❌ 沒寫 | 欄位存在，沒用過指令 | [03-context-and-cost.md](03-context-and-cost.md) |
| output style、`/doctor`、`/skill-doctor` | `/doctor`（hashtag） | ✅ | ❌ 沒寫 | `claude doctor` 存在 | [04-slash-commands-and-mods.md](04-slash-commands-and-mods.md) |
| Mods | ✅ | ✅ handoff mod | ✅ | 本機沒裝 | [04-slash-commands-and-mods.md](04-slash-commands-and-mods.md) |
| Artifacts | ✅ | ✅ | ✅ | ✅ 7 種類型 | [05-artifacts.md](05-artifacts.md) |
| 遠端控制 | ✅ | — | ✅ | ✅ 1 個 session 開著 | 本篇 <u>Section 3.1</u> |
| 雲端 Projects | ✅ | ✅ | 只帶過 | 未實測 | 本篇 <u>Section 3.2</u> |
| Cowork 併入 Claude | hashtag | ✅ | — | 未實測 | 本篇 <u>Section 3.3</u> |

- 影片 A 只有章節名稱（升級一到升級十），哪一章對應哪個功能，是依說明欄的列舉順序推論的。
- 官方文件那一欄只代表讀過的三頁；`/advisor` 等指令「沒寫」不代表不存在。

---
## 3. 沒有另開一篇的功能

### 3.1 遠端控制

用手機或另一台裝置，查看和操作電腦上正在跑的 session。

- 官方文件：
    - local session 透過 Remote Control 連上後，會出現在 `claude.ai/code` 和 Claude 的其他 app 裡。
    - 每個 session 用 **Remote Control** 開關或 `/remote-control` 開啟；Settings › Code 可以設定新 session 自動連線，需要 desktop v4.4212.0 以上。
    - 從手機直接開 Code session 的 Dispatch 需要 Pro、Max 或 Ultra 方案，Team / Enterprise 不提供。
- **實測**：列出本機的 Code session，40 個裡有 1 個 `remoteControlActive: true`。

---
### 3.2 雲端 Projects

- 影片 B：Projects 主要在雲端執行，同一個 project 裡有多個討論串，可以分享給同事，對方從上次結束的地方接著做。
- 官方文件只說：一批工作需要很多個 cloud session 時，用 project；細節在另一頁，本篇未讀。
- 和本機 session 的差別（引自影片 B）：本機 session 之間可以互相讀取，但都在本機；Projects 在雲端，可以多人共用。

---
### 3.3 Cowork 併入 Claude

- 影片 B：改版前 desktop 有 Claude、Claude Code、Cowork 三個入口；改版後只剩 Claude 和 Claude Code，Claude 會自己判斷問題該交給一般對話還是 Cowork。
- 未實測，官方文件也沒有讀到相關說明。

---
## 4. 限制

- **影片 A 沒有逐字稿**：只能引用說明欄和章節標題，細節都來自影片 B。
- **方案差異**：影片 B 說部分功能依方案而不同（例如 artifacts 的 motion），本機只看得到目前帳號的狀態。
- **版本會變**：desktop 每次更新都可能改介面位置或名稱，本資料夾只代表 2026-11-30 的狀態。
