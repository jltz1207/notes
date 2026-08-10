# Tools (工具)

Claude Code 的工具（Tools）是其作為「Agent」架構的核心組件。不同於傳統的 AI 對話，Claude Code 透過一個**推理循環（Reasoning Loop）**運作：接收輸入、進行推理、**選擇工具**、執行工具並觀察結果。

## Claude Code 內建 tool 分類
| 能力域 | Tools |
|---|---|
| 檔案 | `Read` `Write` `Edit` `NotebookEdit` `Glob` `Grep` `LSP` |
| 執行 | `Bash` `PowerShell` `Monitor` |
| 委派 | `Agent` `Skill` `Workflow` `SendMessage` `ListAgents` |
| 任務 | `TaskCreate` `TaskGet` `TaskList` `TaskUpdate` `TaskStop` `TodoWrite` `CronCreate` `CronList` |
| 外部 | `WebSearch` `WebFetch` `ToolSearch` MCP resources |
| 會話控制 | `Enter/ExitPlanMode` `Enter/ExitWorktree` `AskUserQuestion` `EndConversation` |


---

