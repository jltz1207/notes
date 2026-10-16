---
title: Claude Code — 什麼時候用 bg session，以及如何 attach
aliases: [when to background, claude attach, detach]
tags: [claude-code, background-session, agent-view, workflow]
created: 2026-10-16
related:
  - "[[2_bg-vs-normal-session]]"
  - "[[0_resume-vs-agent-view]]"
  - "[[3_practical-usage]]"
---

# Claude Code — 什麼時候用 bg session，以及如何 attach

> [!summary] TL;DR
> - 判斷方法：預期「交代完之後至少十幾分鐘不用理它」，就丟到背景。
> - 需要頻繁來回討論、很短的問答、多個 session 同時改同一批檔案，都不適合。
> - attach：`claude agents` 選一列按 `Enter` / `→`，或直接 `claude attach <id|name>`。
> - detach：在空白 prompt 按 `←` 回到 agent view；`Ctrl+Z` 回到 shell。兩種情況 session 都繼續跑。

> [!info] 查證
> - 查證日期：2026-10-16；Claude Code 2.1.301。
> - `claude attach` 的行為來自本機 `claude attach --help`。
> - agent view 內的按鍵（`↑`/`↓`、`Enter`/`→`、`Alt+1..9`、`Ctrl+X`）來自官方文件搜尋摘要，未逐一實測。
> - §1 的使用情境是經驗建議，不是官方說法。

---

## 1. 什麼時候適合

```mermaid
flowchart TD
    Q{"交代完之後<br/>要不要一直盯著？"} -->|"不用，十幾分鐘以上"| BG["丟到背景"]
    Q -->|"要常常回答 / 做決定"| FG["留在前景"]
    BG --> P{"會不會跟別的 session<br/>改同一批檔案？"}
    P -->|"會"| WT["各自用 git worktree"]
    P -->|"不會"| OK["直接跑"]
```

適合：

- **耗時、少互動**：跑完整套測試並修到通過、大範圍 refactor、在整個 codebase 找某類 bug。
- **同時開幾條線**：例如一個修 grader node、一個寫 Alembic migration、一個查文件。每個 session context 互不污染。
- **主線做到一半冒出支線**：主線按 `←` 丟背景 → 開新 session 處理支線 → attach 回主線。
- **等外部東西**：等 CI、等 deploy、`/loop` 定時檢查。
- **晚點再看的結果**：code review、研究報告，跑完停在 Completed 等你看。

不適合：

- 需要頻繁來回討論的工作：放背景只會一直卡在 Needs input。
- 很短的問答：直接在前景問。
- 多個 session 同時改同一批檔案：容易互相覆蓋。真要平行改，讓每個 session 用自己的 worktree；repo 在 `/mnt/c` 時記得用 `--relative-paths`（見 [../7_worktree-with-claude/3_practical-usage.md](../7_worktree-with-claude/3_practical-usage.md)）。

## 2. 如何 attach / detach

```mermaid
sequenceDiagram
    participant Sh as shell
    participant AV as agent view
    participant S as bg session
    Sh->>AV: claude agents
    AV->>S: ↑/↓ 選列 → Enter 或 →（或 Alt+1..9）
    S-->>AV: 空白 prompt 按 ←（detach，session 繼續跑）
    Sh->>S: claude attach <id|name>
    S-->>Sh: Ctrl+Z（回 shell，session 繼續跑）
```

| 想做的事 | 指令 / 按鍵 |
|---|---|
| 打開列表 | `claude agents`（限縮目錄：`--cwd <path>`） |
| 從前景 session 切去列表 | 空白 prompt 按 `←`（目前 session 也會被丟到背景） |
| attach 列表中的一列 | `↑`/`↓` 選，`Enter` 或 `→` |
| 直接 attach | `claude attach <id\|name>`；名稱只要部分符合即可，有空格要加引號 |
| detach 回列表 | 空白 prompt 按 `←` |
| 回 shell | `Ctrl+Z` |
| 不 attach，只看最近輸出 | `claude logs <id\|name>` |
| 停止 / 刪除 | `claude stop <id>` / `claude rm <id>`；列表中 `Ctrl+X`（再按一次刪除） |

id 可以從 `claude agents --json` 的 `id` 欄位取得（8 碼，例如 `3c2af9fa`）。

---

## Self-Test

1. 想同時讓三個 session 各自改 AsistAi 的不同模組，最需要注意什麼？

<details><summary>答案</summary>

避免改到同一批檔案；要平行改同一個 repo，讓每個 session 用自己的 git worktree（`/mnt/c` 下記得 `--relative-paths`）。

</details>

2. attach 進一個 bg session 後，按 `←` 和按 `Ctrl+Z` 有什麼不同？

<details><summary>答案</summary>

`←`（空白 prompt）回到 agent view；`Ctrl+Z` 回到 shell。兩者 session 都繼續跑。

</details>

3. 不想 attach，只想看一眼某個 bg session 跑到哪，用什麼？

<details><summary>答案</summary>

`claude logs <id|name>`，印出該 session 最近的終端機輸出；或看 `claude agents` 每列的狀態與 `detail` 摘要。

</details>
