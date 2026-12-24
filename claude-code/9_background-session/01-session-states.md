---
title: Claude Code — Background session 的狀態與 Completed
aliases: [bg session state, Completed group, ~/.claude/jobs]
tags: [claude-code, background-session, agent-view]
created: 2026-10-16
related:
  - "[[00-resume-vs-agent-view]]"
  - "[[02-bg-vs-normal-session]]"
---

# Claude Code — Background session 的狀態與 Completed

> [!summary] TL;DR
> - agent view 的狀態描述的是**這一輪工作的進度**，不是 session 有沒有關閉。
> - Claude 回覆完、沒有工具在跑、也沒有在等你回答，這一輪就算結束，`state` 變成 `done`，歸到 Completed。
> - 歸在 Completed 的 session 沒有被關掉：attach 回去傳一則訊息，它就從原本的 context 繼續。
> - 每個 bg session 的狀態存在 `~/.claude/jobs/<id>/state.json`，非穩定介面；寫 script 要用 `claude agents --json`。

> [!info] 查證
> - 查證日期：2026-10-16；Claude Code 2.1.301（該 session 建立時為 2.1.300）。
> - `state.json`、`timeline.jsonl` 內容與 `--json --all` 的狀態值來自本機實際檔案。
> - 狀態值與 UI 分組的對應（例如 `blocked` → Needs input）是**推論**，沒有找到官方對照表。
> - 「Completed 與 Ready for review 怎麼區分」**未查證**。

---
## 1. 狀態值與 UI 分組

官方文件（搜尋摘要）列出的預設分組：Needs input / Ready for review / Working / Completed，其中 Completed 收錄 finished、failed、stopped。`Ctrl+S` 可改成依目錄分組。

`claude agents --json --all` 實測看到的 `state` 值：

| `state` 值 | 推論對應的分組 | 實測例子 |
|---|---|---|
| `blocked` | Needs input | 停在等使用者回應的 session |
| `done` | Completed | 回覆完、閒置中的 session |
| `failed` | Completed | 執行失敗的 session |
| （執行中） | Working | 本次實測沒有遇到正在執行中的 bg session |

`--json`（不加 `--all`）不會列出 `done` / `failed`，加上 `--all` 才會。

---
## 2. 為什麼「目前這個 session」會在 Completed

案例：本筆記的來源 session（`3c2af9fa`）在對話途中出現在 Completed 組。它的 `~/.claude/jobs/3c2af9fa/state.json`（節錄）：

```json
{
  "state": "done",
  "detail": "列出 attach 回 agent view 的按键（claude agents / ←）",
  "tempo": "idle",
  "inFlight": { "tasks": 0, "queued": 0 },
  "template": "bg",
  "backend": "daemon",
  "interactiveLineage": true,
  "bgIsolation": "none",
  "createdAt": "2026-10-15T09:45:04.590Z"
}
```

可以看出：

- `template: "bg"`、`backend: "daemon"`：它是 background session，由 daemon 管理。
- `interactiveLineage: true`：推論是「先以 interactive 開始，再被 `←` 丟到背景」。
- `state: "done"` + `inFlight.tasks: 0`：上一輪回覆完、沒有背景工作 → Completed。
- `detail`：agent view 每一列顯示的那句摘要（由 classifier 寫的 headline），會隨每一輪更新。

```mermaid
stateDiagram-v2
    [*] --> Working: 收到訊息
    Working --> done: 回覆完、沒有 in-flight 工作
    Working --> blocked: 等使用者回答 / 核准
    blocked --> Working: 使用者回應
    done --> Working: attach 後再傳訊息
    Working --> failed: 出錯
    done --> [*]: claude rm / Ctrl+X 兩次
```

attach 期間，`claude agents --json` 會同時列出兩筆同一個 `sessionId` 的項目：一筆 `kind: "background"`（`state: "done"`），一筆 `kind: "interactive"`（`status: "busy"`，帶 `pid`）。

---
## 3. `~/.claude/jobs/<id>/` 的內容

| 檔案 | 內容（實測） |
|---|---|
| `state.json` | 目前狀態、`detail`、`sessionId`、`cwd`、`cliVersion`、`respawnFlags`（例如 `--permission-mode auto`） |
| `timeline.jsonl` | 每一輪一行：`at`、`state`、`detail`、`text`（該輪回覆全文） |
| `tmp/` | 該 session 專用的暫存目錄，即 `$CLAUDE_JOB_DIR/tmp` |

這些是內部格式，版本更新可能改變。
