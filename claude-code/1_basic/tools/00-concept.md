---
title: Claude Code — Tools 概念與內建 tool 分類
aliases: [tools, 內建 tool]
tags: [claude-code, tools]
created: 2026-08-04
related:
  - "[[01-all-tools]]"
  - "[[02-ToolName-format]]"
---

# Tools（工具）

> [!summary] TL;DR
> - Tools 是 Claude Code 作為 agent 的核心：每一輪「接收輸入 → 推理 → 選擇 tool → 執行 → 觀察結果」。
> - 內建 tool 依能力分成六類：檔案、執行、委派、任務、外部、會話控制。

---
## 1. Tool 在 agent 架構中的位置

Claude Code 的 tools 是它作為「Agent」架構的核心組件。

不同於傳統的 AI 對話，Claude Code 透過一個**推理循環（Reasoning Loop）**運作：
1. 接收輸入
2. 進行推理
3. **選擇 tool**
4. 執行 tool 並觀察結果

---
## 2. Claude Code 內建 tool 分類

| 能力域 | Tools |
|---|---|
| 檔案 | `Read` `Write` `Edit` `NotebookEdit` `Glob` `Grep` `LSP` |
| 執行 | `Bash` `PowerShell` `Monitor` |
| 委派 | `Agent` `Skill` `Workflow` `SendMessage` `ListAgents` |
| 任務 | `TaskCreate` `TaskGet` `TaskList` `TaskUpdate` `TaskStop` `TodoWrite` `CronCreate` `CronList` |
| 外部 | `WebSearch` `WebFetch` `ToolSearch` MCP resources |
| 會話控制 | `Enter/ExitPlanMode` `Enter/ExitWorktree` `AskUserQuestion` `EndConversation` |

> 每個 tool 的詳細說明見 [01-all-tools.md](01-all-tools.md)。
