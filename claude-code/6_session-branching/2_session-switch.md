---
title: Claude Code — 在主線與 Fork 之間切換
tags: [claude-code, session, fork, resume, dev-tools]
created: 2026-09-22
related:
  - "[[claude-code-fork-vs-branch]]"
  - "[[claude-code-fork-in-practice]]"
---

# Claude Code — 在主線與 Fork 之間切換

> [!summary] TL;DR
> - **只想看一眼 fork**：選中那一列按 `Space` 開 **peek panel**，再按 `Esc` 關。peek panel 顯示的是最近輸出或它正在等的問題，**不是完整 transcript**。
> - **真正切換到另一個 session**：按 `Enter`（attach），或用 `/resume`。
> - **從外部查看或 attach 仍在運行的 fork**：`claude agents`。
> - **返回用 `Esc`／`←`，不是 `Ctrl+X`**：`Ctrl+X` 會停止該 session，兩秒內再按一次還會**刪除**它。

---

## 1. 方法總覽

```mermaid
flowchart TD
    Q{"目的？"}
    Q -->|"看一眼進度<br/>（不離開這裡）"| P["peek panel：Space 開<br/>Esc 關"]
    Q -->|"切換到另一個 session"| R["/resume → 選 session"]
    Q -->|"/branch 開的分支<br/>要切回原對話"| RB["/resume → 選原 session"]
    Q -->|"在 terminal 外部查看<br/>running 的 fork"| A["claude agents<br/>claude agents --json"]
    Q -->|"已退出 Claude Code"| CLI["claude --resume<br/>claude --continue"]
```

| 方法 | 在哪裏用 | 是否真正切換 session | 適合 |
|---|---|---|---|
| Peek panel `Space` / `Esc` | 主線內、agent view | 否，只是看最近輸出 | 查看進度、直接在下方回覆 |
| `/resume` | session 內 | 是 | 在主線、fork、branch 之間切換 |
| `claude agents` | 另一個 terminal | attach 到運行中的 session | 管理 background session |
| `claude --resume` | terminal | 是，會啟動 Claude Code | 已退出後重新進入 |

---

## 2. 方法一：peek panel（`/fork` 專用）

`/fork` 之後，原 session 只多一行 confirmation（`session running` + 副本的 row 名 + session ID）。要查看副本，在 agent view 裡操作。

```mermaid
sequenceDiagram
    participant U as You
    participant M as Main session
    participant F as Fork row
    U->>M: select fork row
    U->>F: Space → peek panel（最近輸出或它正在等的問題）
    Note over F: 可直接輸入回覆<br/>不需離開
    U->>F: Enter / → → attach（進入完整對話）
    U->>M: Esc / ← → back to main
    Note over F: fork keeps running in background
```

| 按鍵 | 作用 |
|---|---|
| `↑` `↓` | 選中那一列 |
| `Space` | 開／關 **peek panel**：顯示最近輸出，或它正在等的問題（**不是**完整 transcript）。在下方輸入並按 `Enter` 可直接回覆，不用離開 |
| `Enter` | **attach**：真正切換進去，進入完整對話（輸入框有字時則是 dispatch 新 session） |
| `→` | attach（同上） |
| `←` | 返回；用 `←` 進 agent view 時，最後按 `Esc` 會回到原本那個對話 |
| `Ctrl+X` | ⚠️ **停止**該 session；兩秒內再按一次會**刪除**它 |
| `Ctrl+R` | 重新命名選中的 session |
| `Esc` | 關閉 peek panel／清空輸入／離開 |

- 返回後，fork **繼續在背景運行**。
- 官方快捷鍵表列的是 `Ctrl+X`，**沒有 plain `x`**；畫面底部通常有按鍵提示，以提示為準。

---

## 3. 方法二：`/resume`

### 3.1 辨認列表中的 session

```
❯ video-to-notes-v2 ⑂ 請 /video-to-transcript day11, day12 的video
  11 hours ago · bg · main · 122MB

  video-to-notes-v2 ⑂ 同時請 /video-to-transcript day7, day8 的video
  14 hours ago · bg · main · 121.9MB

  video-to-notes-v2
  15 hours ago · main · 122MB
```

| 標記 | 意思 |
|---|---|
| `⑂` + directive | 這是 fork，標題為 parent 名稱加上 directive |
| `bg` | 以 background agent 身份運行（或曾經運行） |
| 無 `⑂`、無 `bg` | **主線** |
| `main` | **git branch 名稱**，不是指主線 session |
| `122MB` | session transcript 大小 |

### 3.2 用法

```
/resume        # open picker → select → Enter
```

- 從 fork 回主線：選沒有 `⑂` 的那一個。
- 從主線去某個 fork：選對應 directive 的那一個。

### 3.3 限制

> [!warning] 一個對話同時只能有一個 process 在寫
> 兩個 process 不能寫同一份 transcript。當一個已停止 session 的對話已經開在另一個 live process 時，Claude Code 會拒絕啟動它自己的 process，症狀看你從哪裡開：
> - 對話開在另一個 terminal（`claude --resume` / `/resume`）：該列顯示 `Open in a terminal`，開啟時顯示 `Can't open — this session is running in another terminal`
> - 對話開在另一個非互動 process（例如還沒結束的背景 session）：開啟時顯示 `This conversation is already open in another running Claude session`
>
> v2.1.257 起，`claude --resume <id> --bg` 會在同一個 ID 續跑，或開一個**新 ID 的副本**並印一行 `note:` 說明為何無法原地續跑；要刻意開副本就加 `--fork-session`（加了就不印 note）。
> → 運行中的 fork 用 **peek panel** 或 **`claude agents`** 查看；`/resume` 較適合已停止的 session。

- 列表未必顯示全部 session，找不到時先向下捲動，或到 `transcripts/` 等輸出資料夾確認 fork 是否已完成。

---

## 4. 方法三：`/branch` 的分支

```mermaid
flowchart LR
    O[Original session] -->|"/branch name"| B[Branch]
    B -->|"/resume → 選 Original"| O
```

- `/branch` 會把你切換到分支，**沒有 panel**，所以只能用 `/resume` 切回原對話。
- 開分支時先命名，在 `/resume` 列表中較易辨認：`/branch my-experiment`。

---

## 5. 方法四：`claude agents`（外部 terminal）

```bash
claude agents          # interactive view: list + attach
claude agents --json   # plain list (name, sessionId, ...)
```

- 列出運行中的 session，可選擇 attach。
- 同名碰撞有兩套：agent view 的 background row 撞名時會被**編號**（例如 `my-session (2)`），原有名稱不動；互動 session 的名稱撞名則走另一套（v2.1.232 起改成加兩字後綴的變體，見 `0_branch-vs-fork.md` §5.1）。
  - 要改名：在 agent view（或 session picker）選中該列按 `Ctrl+R`。
  - session picker 會把同一個 session 的多筆記錄**收合成一列**，按 `→` 展開、`←` 收合該群組。

---

## 6. 方法五：CLI（已退出 Claude Code）

```bash
claude --continue              # resume most recent session
claude --resume                # open picker
claude --resume <session-id>   # resume specific session
```

> [!warning] 目錄查找範圍（v2.1.223 起放寬）
> `claude --resume <session-id>` 現在可在**任何目錄**執行：先在當前專案目錄及其 git worktree 找，再找這台機器上其他專案。只有完全找不到時才會出現 `No conversation found with session ID`。
> v2.1.223 之前查找只停在當前專案目錄及其 git worktree，所以在另一個目錄（例如另一個 git worktree）執行會找不到。

---

## 7. 常見誤操作

| 誤操作 | 後果 | 正確做法 |
|---|---|---|
| **期待 fork 完成後結果自動回到主線** | **永遠不會發生**——兩邊獨立 | 要結果回來請用 `/subtask` |
| 按 `Ctrl+X` 想返回 | fork 被停止；兩秒內再按一次會**刪除** | 按 `Esc` 或 `←` |
| 用 `/rewind` 想「複製」對話 | 會直接修改原 session | 用 `/branch` 或 `--fork-session` |
| fork 未完成就在主線 `/clear` | fork **不受影響**（它是獨立 session），結果本來也不會回來；但主線會失去追蹤各 fork 交代內容的脈絡 | 等 fork 完成、輸出確認齊全再 `/clear` |
| `/resume` 一個仍在運行的 `bg` session | 兩個 process 不能寫同一份 transcript，可能被拒 | 用 peek panel 或 `claude agents` |