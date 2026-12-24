---
title: claude-code/ 缺口盤點與補寫計畫
aliases: [claude-code 補寫計畫]
tags: [claude-code, plan]
created: 2026-09-29
related: ["[[claude-code/gap-analysis]]", "[[study-progress]]"]
---

# claude-code/ 缺口盤點與補寫計畫

> 目標：在軟體工程工作上精通 Claude Code。
> 盤點日期：2026-09-29；Claude Code 2.1.284。
> 方法：列出 `claude-code/` 全部 .md，逐一 grep 候選主題，區分「有專篇」與「只在表格或別篇帶過一行」。

---
## 已有專篇

CLAUDE.md 系列、tools、hooks、skills、plugins、permissions / sandbox、subagents、MCP（2 篇）、session branching / fork、context / cost（prompt cache、compaction）、prompt engineering / plan mode。

---
## P0 — 日常工程工作每天會用

1. **Headless / scripting**：`claude -p`、`--output-format json|stream-json`、`--allowedTools`、pipe 輸入、exit code。目前只有 `tools/02-ToolName-format.md:65` 一行範例。
2. **CI / PR 整合**：GitHub Actions（`/install-github-app`）、`/code-review --comment`、ultra review、`/security-review`。目前只出現在 `0_summary/slash-cmd.md:59-63` 表格。
3. **驗證驅動的工作流程**：TDD（先寫測試 → 確認失敗 → 實作）、explore → plan → code → commit、讓 Claude 能自我驗證（test、lint）、用 Claude debug。`workflows/` 只有 prompt 與 plan mode 兩篇。
4. **Checkpoint 與 `/rewind`**：能回溯什麼、不能回溯什麼（Bash 的副作用）。目前只有 `6_session-branching/01-branch-vs-fork-vs-subtask.md:200` 一個陷阱。
5. **Worktree 平行開發**：已完成，見 `7_worktree-with-claude/`（4 篇 + README）。
6. **Model、effort 與成本**：`/model`、effort level、fast mode、`/usage`，以及任務與 model 的搭配。

---
## P1 — 團隊協作與進階

7. **Settings 全貌**：user / project / local / managed 四層、常用 key、env var。`permissions/00-concept.md` 只涵蓋權限的優先序。
8. **MCP 實戰**：`claude mcp add`、scope、OAuth、常用 server（GitHub、DB）。現有 `mcp/` 2 篇只講 transport 與命名，`progress.md` 也標記此系列 [VERIFY] 密度最高。
9. **多 agent 協作**：agent teams、cross-session messaging、`/batch`。目前只在 `tools/01-all-tools.md` 帶過。
10. **自動化**：`/loop`、`/schedule`（routines）、background session。
11. **IDE 與 terminal**：VS Code extension、keybindings、statusline、output styles。

---
## P2 — 有餘力再補

12. Agent SDK
13. 疑難排解：`/doctor`、`--debug`、log 位置
14. 安全與治理：prompt injection、managed settings、OpenTelemetry

---
## 既有內容的問題

- ~~`README.md` index 過時~~：2026-09-29 已重寫，收錄全部資料夾。
- ~~`workflows/00-long-session-best-practices.md:8` 的 worktree 定義錯誤~~：已修正（見 `pitfalls/02-worktree-definition-corrected.md`）。

---
## 建議順序

1. ~~先完成第 5 項（worktree）~~ 已完成。
2. 依序補 P0：1 → 2 → 3 → 4 → 6。
3. 每個主題開編號資料夾（例如 `8_headless-and-ci/`），附 README index；demo 以實測輸出為準並標查證日期與版本。
4. 批量處理可用 `knowledge-gap-pipeline` skill：gap analysis → design spec → 分批生成。

---
## 狀態

| # | 主題 | 狀態 |
|---|---|---|
| 5 | Worktree | 完成 |
| 1–4, 6–14 | 其他 | 未開始 |
