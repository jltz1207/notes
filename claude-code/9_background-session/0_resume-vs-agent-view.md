---
title: Claude Code — /resume 與 agent view（←）的分別
aliases: [resume vs agent view, claude attach, claude --resume]
tags: [claude-code, background-session, agent-view, resume]
created: 2026-10-16
related:
  - "[[1_session-states]]"
  - "[[2_bg-vs-normal-session]]"
  - "[[3_agent-view]]"
---

# Claude Code — /resume 與 agent view（←）的分別

> [!summary] TL;DR
> - `/resume`（`claude --resume`）：把**已存檔的 transcript** 載入目前的終端機，從存檔繼續。
> - `←` / `claude agents` / `claude attach`：在**由 daemon 管理的 background session** 之間切換。不會重新載入，只是 attach 到那個 session。
> - agent view 只列 background session。一直在前景、然後直接退出的 session 不會出現在列表，只能用 `/resume` 找。
> - 已結束的 background session 仍留在列表（Completed 組）；`claude rm` 刪掉後也還能用 `--resume` 找回 transcript。

> [!info] 查證
> - 查證日期：2026-10-16；Claude Code 2.1.301（WSL2）。
> - CLI 行為來自本機 `claude --help`、`claude attach|stop|rm --help`、`claude agents --json [--all]` 的實際輸出。
> - 按鍵（`Enter`/`→`/`Alt+1..9`）來自官方 [agent view 文件](https://code.claude.com/docs/en/agent-view)的搜尋摘要，未逐一實測。
> - agent view 基本概念另見 [../6_session-branching/3_agent-view.md](../6_session-branching/3_agent-view.md)，本篇不重複。

---

## 1. 兩條路各自在做什麼

```mermaid
flowchart LR
    subgraph disk["~/.claude/projects/&lt;slug&gt;/"]
        T["&lt;session-id&gt;.jsonl<br/>（transcript）"]
    end
    subgraph daemon["daemon（~/.claude/jobs/&lt;id&gt;/）"]
        B1["bg session A<br/>（running / done）"]
        B2["bg session B"]
    end
    R["/resume<br/>claude --resume"] -->|"讀 transcript，<br/>在目前終端機繼續"| T
    AV["← / claude agents<br/>claude attach &lt;id&gt;"] -->|"attach，<br/>不重新載入"| B1
    AV --> B2
```

| | `/resume` | agent view（`←`）/ `claude attach` |
|---|---|---|
| 對象 | 本機所有存檔的 transcript | daemon 管理的 background session |
| 動作 | 載入舊對話，在目前終端機繼續 | attach 到那個 session；切走後它繼續跑 |
| 已結束的 session | 一直找得到 | 留在 Completed，`rm` 後才從列表消失 |
| 被 `claude rm` 刪掉的 | 仍找得到 | 不再列出 |
| 從未進背景的普通 session | 找得到 | 不會出現 |

## 2. 列表裏到底有哪些 session

實測 `claude agents --json` 與 `--json --all` 的差別：

- `--json`（help：`Print active sessions (interactive and background)`）只列活著的：`state: "blocked"` 的 background session，以及**目前開著**的 interactive session（`kind: "interactive"`，帶 `pid`、`status: idle|busy`）。
- `--json --all`（help：`also include completed background sessions`）額外列出 `state: "done"` 和 `state: "failed"` 的 background session。

所以：

- 「在列表裏」≠「session 未關閉」。已經 `done` / `failed` 的 background session 也在列表。
- 判斷標準是**有沒有進過背景**（有沒有 `~/.claude/jobs/<id>/`），不是有沒有結束。

## 3. stop / rm 之後怎麼找回來

來自 `claude stop --help` 與 `claude rm --help`：

```mermaid
flowchart TD
    S["bg session"] -->|"claude stop &lt;id&gt;"| ST["已停止<br/>對話保留"]
    ST -->|"claude attach &lt;id&gt;"| S
    S -->|"claude rm &lt;id&gt;"| RM["從列表刪除<br/>（連同 worktree）"]
    ST -->|"claude rm &lt;id&gt;"| RM
    RM -->|"claude --resume"| NEW["載入 transcript<br/>（不再是原本的 bg session）"]
```

- `stop`：`Its conversation is kept; resume it later with claude attach <id>.`
- `rm`：`Delete a background session and its worktree. Unlike stop, works on already-exited sessions.`
- `--bg` 搭配 `--resume <session-id>`：可以把一段舊對話**以背景方式**繼續（help：`continues that session in the background under the same ID, or starts a copy and says so`）。本篇沒有實測這條。

---

## Self-Test

1. 我昨天開了一個普通 session，做完直接 `/exit`。今天在 agent view 找不到它，為什麼？要怎麼找？

<details><summary>答案</summary>

agent view 只列 background session，那個 session 從來沒進過背景。用 `/resume` 或 `claude --resume` 從 transcript 找回。

</details>

2. agent view 裏看到的 session，都是還沒關閉的嗎？

<details><summary>答案</summary>

不是。`done` / `failed` 的 background session 也會留在 Completed 組。要用 `claude rm` 或 `Ctrl+X` 兩次才會從列表消失。

</details>

3. `claude attach <id>` 和 `claude --resume <id>` 的分別？

<details><summary>答案</summary>

`attach` 連到 daemon 管理中的那個 background session，切走後它繼續跑。`--resume` 讀 transcript，在目前終端機開一段前景對話繼續。

</details>

4. 用 `claude rm` 刪掉一個 background session 之後，對話內容還在嗎？

<details><summary>答案</summary>

在。transcript 不會被刪，`claude --resume` 仍然找得到。被刪掉的是列表項目，以及 Claude 為它建立的 worktree。

</details>
