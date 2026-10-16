---
title: Claude Code — Background session 與普通 session 的分別
aliases: [bg session vs interactive session, /bg, claude --bg]
tags: [claude-code, background-session]
created: 2026-10-16
related:
  - "[[0_resume-vs-agent-view]]"
  - "[[1_session-states]]"
  - "[[3_when-and-how]]"
  - "[[2_foreground-vs-background]]"
---

# Claude Code — Background session 與普通 session 的分別

> [!summary] TL;DR
> - 兩者是同一種 session：一樣的 model、工具、context。分別在於**掛在哪裏**（終端機 vs daemon），以及**預設你會不會一直看著**。
> - 把整個 session 丟到背景，**由使用者決定**：`←`、`/bg`、`/background`、`claude --bg`。Claude 沒有工具可以自己做。
> - Claude 能自己決定的，是 session **內部**的背景工作（`run_in_background` 的指令、subagent），它們不會在 agent view 佔一列，用 `/tasks` 看。

> [!info] 查證
> - 查證日期：2026-10-16；Claude Code 2.1.301。
> - `--bg`、`attach` 的描述來自本機 `claude --help` / `claude attach --help`。
> - 「bg session 收到的系統指示不同」來自來源 session 本身的 system prompt（Claude 自述），不是官方文件。
> - 「關掉終端機後 bg session 仍繼續跑」是**推論**：`attach --help` 寫明 `Ctrl+Z drops back to your shell. The session keeps running either way.`，但「直接關掉終端機視窗」沒有實測。

---

## 1. 結構上的分別

```mermaid
flowchart TB
    subgraph term["終端機"]
        N["普通 session<br/>（綁在這個終端機的 process）"]
        A["attach 中的 bg session<br/>（只是畫面）"]
    end
    subgraph d["daemon"]
        BG["bg session<br/>~/.claude/jobs/&lt;id&gt;/"]
    end
    A -.->|"顯示 / 輸入"| BG
    N -->|"← 或 /bg"| BG
```

| | 普通 session | bg session |
|---|---|---|
| 掛在哪裏 | 你開的那個終端機 | daemon（`backend: "daemon"`） |
| 切走 / 離開終端機 | 退出就結束，之後只能 `/resume` | 繼續跑；`claude attach` 隨時接回 |
| 狀態追蹤 | 沒有 | agent view 顯示狀態 + 一行 `detail` 摘要 |
| 同時開多個 | 要開多個終端機 | 一個 agent view 管理全部 |
| 檔案隔離 | 沒有 | 在 git repo 內寫檔前預設搬進 worktree（見 [../6_session-branching/2_isolation-guards.md](../6_session-branching/2_isolation-guards.md)） |
| 專用暫存目錄 | 沒有 | `$CLAUDE_JOB_DIR/tmp` |

## 2. 從 Claude 那邊看到的分別

來源 session 自述它收到的 bg 專屬系統指示，大意是：

- 使用者可能已經離開，結束時要留一份能直接照著做的報告（做了什麼、檔案在哪、下一步指令）。
- 暫存檔放 `$CLAUDE_JOB_DIR/tmp`，避免平行的 bg session 在 `/tmp` 互相覆蓋。
- 該 session 被設定成直接改工作目錄，除非使用者要求才開 worktree（對應 `state.json` 的 `bgIsolation: "none"`）。

> [!warning] 這段是 Claude 對自身 system prompt 的描述，不同版本可能不同，也不是官方文件。

## 3. 誰控制「進背景」

```mermaid
flowchart LR
    subgraph user["使用者控制（session 層級）"]
        U1["空白 prompt 按 ←"]
        U2["/bg、/background"]
        U3["claude --bg '...'"]
        U4["attach / stop / rm"]
    end
    subgraph claude["Claude 自行決定（session 內部）"]
        C1["Bash run_in_background"]
        C2["subagent（Agent tool）"]
    end
    user --> AV["agent view 中的一列"]
    claude --> TK["/tasks"]
```

- 關掉相關功能：`leftArrowOpensAgents: false`（`←` 不再打開 agent view；但在 attach 進去的 session 裏，`←` 仍然會 detach），`disableAgentView`（一併關掉 `claude agents`、`--bg`、`/background`）。這兩個 key 來自官方文件搜尋摘要，未實測。
- session 內部背景工作與 subagent 前景 / 背景的細節，見 [../subagents/2_foreground-vs-background.md](../subagents/2_foreground-vs-background.md)。

---

## Self-Test

1. Claude 能不能自己把目前的 session 丟到背景？

<details><summary>答案</summary>

不能。session 層級的進出背景都是使用者操作（`←`、`/bg`、`--bg`、attach / stop / rm）。Claude 只能把 session 內部的個別工作放到背景跑。

</details>

2. Claude 在 session 裏用 `run_in_background` 跑的長指令，會在 agent view 多一列嗎？

<details><summary>答案</summary>

不會。它屬於該 session 內部的背景工作，用 `/tasks` 看。

</details>

3. 為什麼 bg session 有自己的 `$CLAUDE_JOB_DIR/tmp`？

<details><summary>答案</summary>

多個 bg session 可能同時在跑，共用 `/tmp` 會互相覆蓋暫存檔。

</details>
