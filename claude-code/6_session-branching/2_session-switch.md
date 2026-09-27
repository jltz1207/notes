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
> - **只想看一眼 fork**：在主線 panel 選中 fork，按 `Enter` 打開，再按 `Esc` 回去。
> - **真正切換到另一個 session**：`/resume`，選擇後按 `Enter`。
> - **從外部查看或 attach 仍在運行的 fork**：`claude agents`。
> - **千萬別按 `x`**：那會停止 fork，而不是返回。

---

## 1. 方法總覽

```mermaid
flowchart TD
    Q{"目的？"}
    Q -->|"看 fork 進度 / transcript<br/>（不離開主線）"| P["Panel：Enter 打開<br/>Esc / ← 返回"]
    Q -->|"切換到另一個 session"| R["/resume → 選 session"]
    Q -->|"/branch 開的分支<br/>要切回原對話"| RB["/resume → 選原 session"]
    Q -->|"在 terminal 外部查看<br/>running 的 fork"| A["claude agents<br/>claude agents --json"]
    Q -->|"已退出 Claude Code"| CLI["claude --resume<br/>claude --continue"]
```

| 方法 | 在哪裏用 | 是否真正切換 session | 適合 |
|---|---|---|---|
| Panel `Enter` / `Esc` | 主線內 | 否，只是打開 transcript | 查看進度、給 fork 發訊息 |
| `/resume` | session 內 | 是 | 在主線、fork、branch 之間切換 |
| `claude agents` | 另一個 terminal | attach 到運行中的 session | 管理 background session |
| `claude --resume` | terminal | 是，會啟動 Claude Code | 已退出後重新進入 |

---

## 2. 方法一：Panel（`/fork` 專用）

```mermaid
sequenceDiagram
    participant U as You
    participant M as Main session
    participant F as Fork panel
    U->>M: select fork row
    U->>F: Enter → open transcript / Shell details
    Note over F: view progress<br/>or send messages
    U->>M: Esc / ← → back to main
    Note over F: fork keeps running in background
```

| 按鍵 | 作用 |
|---|---|
| 方向鍵 | 選中 fork 那一列 |
| `Enter` | 打開 fork 的 transcript |
| `←` | 返回上一層（例如從 Shell details 返回） |
| `Esc` / `Enter` / `Space` | 關閉面板（Shell details 畫面） |
| `x` | ⚠️ **停止**該 fork 或指令 |

- 返回主線後，fork **繼續在背景運行**。
- 畫面底部通常有按鍵提示，以提示為準。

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
| `main` | git branch 名稱，不是指主線 session `[VERIFY]` |
| `122MB` | session transcript 大小 |

### 3.2 用法

```
/resume        # open picker → select → Enter
```

- 從 fork 回主線：選沒有 `⑂` 的那一個。
- 從主線去某個 fork：選對應 directive 的那一個。

### 3.3 限制

> [!warning] 運行中的 `bg` session 可能無法 resume
> 已知問題：session 仍作為 background agent 運行時，`claude --resume <id>` 會被拒絕，並提示改用 `claude agents` 或加上 `--fork-session`。
> → 運行中的 fork 用 **panel** 或 **`claude agents`** 查看；`/resume` 較適合已停止的 session。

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
- ⚠️ 已知 bug：fork 與 parent **同名**時，互動介面只顯示一行，attach 只會進入 parent。`--json` 則會正確列出兩者。
  - 預防方法：fork 後立即 `/rename`。

---

## 6. 方法五：CLI（已退出 Claude Code）

```bash
claude --continue              # resume most recent session
claude --resume                # open picker
claude --resume <session-id>   # resume specific session
```

> [!warning] 必須在同一個專案目錄執行
> 查找範圍只限當前目錄對應的 `~/.claude/projects/<encoded-$PWD>/`。在其他目錄執行會出現 `No conversation found with session ID`。

---

## 7. 常見誤操作

| 誤操作 | 後果 | 正確做法 |
|---|---|---|
| 在 panel 按 `x` 想返回 | fork 被停止 | 按 `Esc` 或 `←` |
| 用 `/rewind` 想「複製」對話 | 會直接修改原 session | 用 `/branch` 或 `--fork-session` |
| fork 未完成就在主線 `/clear` | 結果無法回到主線 context | 等 fork 全部完成再 `/clear` |
| `/resume` 一個仍在運行的 `bg` session | 可能被拒絕 | 用 panel 或 `claude agents` |
| 在錯誤目錄執行 `claude --resume` | 找不到 session | `cd` 到專案目錄 |

---

## Self-Test

1. 在 `/resume` 列表中，怎樣分辨主線和 fork？
2. 從 fork 的 transcript 返回主線要按哪個鍵？按錯哪個鍵有甚麼後果？
3. 為甚麼運行中的 fork 不適合用 `/resume` 切換？應該改用甚麼？
4. `/branch` 開的分支為甚麼只能用 `/resume` 切回？
5. `claude agents` 在甚麼情況下會 attach 錯 session？怎樣預防？