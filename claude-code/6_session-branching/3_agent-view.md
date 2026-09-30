---
title: Claude Code agent view 與 fork
aliases: [claude agents, agent view, background session, /fork, /subtask]
tags: [claude-code, agent-view, background-session]
created: 2026-09-29
related: ["[[01-session-and-worktree]]"]
---

# Claude Code agent view 與 fork

> 查證日期：2026-09-29
> 來源：官方文件 [Manage multiple agents with agent view](https://code.claude.com/docs/en/agent-view)（文件記載至 v2.1.281）。
> 本篇內容皆來自文件，未在本機執行 `claude` 驗證；agent view 仍為 research preview，行為可能變動。

## TL;DR

- Agent view（`claude agents`，或空白 prompt 按 `←`）列的是**所有背景 session**，跨專案、跨目錄，不是「目前 session 的 agent」。
- 看到其他 session 是正常設計；要限縮用 `claude agents --cwd <path>`。
- Subagent 不會出現在 agent view。
- `/fork`（v2.1.212+）＝複製成新的背景 session；舊版的 forked subagent 改名 `/subtask`。

## 1. 三種「agent」的區別

```mermaid
flowchart TB
    AV["agent view<br/>（claude agents）"] --> S1["背景 session A"]
    AV --> S2["背景 session B（另一個 repo）"]
    AV --> S3["背景 session C（/fork 的複製品）"]
    S1 --> SA1["subagent（不列入 agent view）"]
    S1 --> SA2["/subtask（不列入 agent view）"]
```

| | subagent / `/subtask` | `/fork` | `claude --resume <id> --fork-session` |
|---|---|---|---|
| 是否為獨立 session | 否 | 是（新 ID） | 是（新 ID） |
| 起始 context | subagent：空白 + prompt；`/subtask`：複製母 session | 複製母 session | 複製母 session |
| 結果去向 | 回傳母 session | 不回傳（可用 cross-session messaging） | 不回傳 |
| 出現在 agent view | 否 | 是 | 看是否背景執行 |

## 2. Agent view 會列出什麼

- 預設：你啟動過的`所有背景 session`，不論從哪個目錄開啟 agent view。
- `--cwd <path>`：只列在該目錄下啟動的 session，包含移進 `<path>/.claude/worktrees/` 的。
- 其他 terminal 開著的互動式 session，要先 background 才出現。
- 不列：subagent、agent teams 的 teammate。

```bash
claude agents
claude agents --cwd /mnt/c/Users/jthlee/Documents/Jason-storage/notes
claude agents --json          # 給 script 讀
```

## 3. Session 怎麼變成背景 session

```mermaid
flowchart LR
    I["互動式 session"] -->|"空白 prompt 按 ←"| B["背景 session"]
    I -->|"/bg 或 /background"| B
    I -->|"退出時有背景工作 → Move to background and exit"| B
    I -->|"/fork"| C["新的背景 session（複製）"]
    SH["shell"] -->|"claude --bg '...'"| B
```

容易誤觸的是 `←`：在空白 prompt 按一下就會把目前 session 丟到背景。可用 `/config` 的 `leftArrowOpensAgents` 關閉。

## 4. 刪除 session

| 方式 | 效果 |
|---|---|
| agent view `Ctrl+X` 兩次 | 停止並刪除；Claude 建的 worktree 一併移除，**含未 commit 的變更** |
| `claude rm <id>` | 移除；worktree 有未 commit 變更時保留 |
| `claude stop <id>` | 只停止，不刪 |

- 對話 transcript 不會被刪，仍可 `claude --resume`。
- 以下情況 worktree 會被保留：另一個 session 正在使用或持有 lock、有未 push 的 commit。
- 背景 session 執行期間會持有 worktree 的 `git worktree lock`，這是 [01 提到的 locked worktree](01-session-and-worktree.md#33-locked-worktree) 的可能來源（推論）。

## 5. 背景 session 的檔案隔離

背景 session 編輯檔案前會自動移進 `.claude/worktrees/` 下的 worktree，平行 session 不會互相覆蓋。以下情況跳過：

- 已經在 linked worktree 內
- 不是 git repo 且沒有 `WorktreeCreate` hook
- 寫入的檔案在工作目錄之外

關閉隔離：專案 `.claude/settings.json` 設 `"worktree": { "bgIsolation": "none" }`。

## 6. 狀態存放位置

| 路徑 | 內容 |
|---|---|
| `~/.claude/daemon.log` | supervisor log |
| `~/.claude/daemon/roster.json` | 執行中的背景 session 清單 |
| `~/.claude/jobs/<id>/` | 每個背景 session 的狀態（非穩定介面，用 `claude agents --json` 讀） |

`claude daemon status` 可檢查 supervisor 狀態。

## Self-Test

1. 在 repo A 的 session 裡開 agent view，看到 repo B 的 session，是 bug 嗎？

<details><summary>答案</summary>

不是。agent view 預設列出所有背景 session，跨專案。用 `claude agents --cwd <path>` 限縮。

</details>

2. 在 session 裡派出的 subagent 會出現在 agent view 嗎？

<details><summary>答案</summary>

不會。只有 session 本身會列成一列。

</details>

3. v2.1.212 之後，`/fork` 和 `/subtask` 差在哪？

<details><summary>答案</summary>

`/fork` 複製成新的獨立背景 session（agent view 中一列）；`/subtask` 是 forked subagent，繼承 context、結果回傳母 session。

</details>

4. 在 agent view 按 `Ctrl+X` 兩次刪 session，未 commit 的變更會怎樣？

<details><summary>答案</summary>

Claude 為它建立的 worktree 會連同未 commit 的變更一起被移除。要保留先 commit。transcript 仍保留。

</details>