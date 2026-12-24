---
title: Claude Code — 自訂 Subagent 的 Frontmatter 定義
aliases: [custom agent, .claude/agents]
tags: [claude-code, subagents]
created: 2026-08-07
type: mechanism
status: draft
prerequisites: [subagents/00-context-isolation]
related:
  - "[[00-context-isolation]]"
  - "[[02-auto-invocation]]"
  - "[[02-skill-vs-claude-md]]"
last_reviewed: 2026-09-29
checked_against_version: null
---

# 自訂 Subagent 的 Frontmatter 定義

> [!summary] TL;DR
> - 定義在 `.claude/agents/*.md`（專案層）或 `~/.claude/agents/*.md`（個人層），一個檔案一個 agent：YAML frontmatter + 內文 system prompt。
> - 已知欄位：`name`、`description`（Claude 判斷要不要自動委派的依據）、`tools`、`model`、`memory`；確切語法待查證。
> - context 成本：每個 agent 的 name、description、Tools 清單常駐主 session（實測可見）；system prompt 本文只在 spawn 時進它自己的 context（推論）。
> - 會被重複使用的委派模式才值得寫成自訂 agent。

---
## 是什麼

自訂 subagent 定義在 `.claude/agents/*.md`(專案層)或 `~/.claude/agents/*.md`(個人層),一個檔案一個 agent,用 YAML frontmatter + 內文 system prompt 的雙層結構,與 skill 的 `SKILL.md`(見 `4_skills/01-skill-md-frontmatter.md`)在組織方式上相似。

已知會出現在 frontmatter 的欄位(整理自 `claude-code-progress.md` 審計紀錄,並對照本 session 系統提示裡實際列出的內建 agent 清單):

```yaml
---
name: retrieval-pipeline-reviewer
description: Reviews changes to the ChromaDB retrieval pipeline for embedding-dimension and multi-tenant isolation regressions. Use proactively after edits under src/retrieval/.
tools: Read, Grep, Glob, Bash
model: sonnet
---
你是 AsistAi retrieval pipeline 的專職審查者……(system prompt 本文)
```

- `name`:subagent 的識別名稱。
- `description`:不只是文件說明——這段文字是 Claude 判斷「這個任務該不該自動委派給這個 subagent」的依據之一,寫法邏輯類似 skill 的 auto-invocation(見 `4_skills/02-auto-invocation.md`)。本 session 系統提示裡列出的內建 agent(如 `claude-code-guide`、`Explore`)的 description 都寫得像「什麼情況該用它」的判準說明,而非單純介紹,可作為寫法參考。
- `tools`:限制這個 subagent 能用哪些工具。本 session 系統提示裡每個內建 agent 後面都附一個 `(Tools: ...)` 清單(例如 `Explore` 是 `All tools except Agent, Artifact, ExitPlanMode, Edit, Write, NotebookEdit`),證實工具限制確實是 agent 定義的一部分。
- `model`:可能可以覆寫這個 subagent 使用的模型,不同於主 session 的模型。
- `memory`:`2_context-and-cost/claude-md/05-auto-memory.md:185` 提到 subagent 可透過 `memory` 欄位維護自己獨立的 auto memory 目錄,但該篇未附實際 frontmatter 語法範例。

> [VERIFY]: 上面整組 frontmatter 欄位名稱(`tools` 是否為正確欄位名而非 `allowed-tools`、`model` 覆寫的確切語法、`memory` 欄位的實際寫法)**未在本 session 對照官方文件或建立真實 agent 檔案實測**,是本篇目前最大的不確定性,也是 status 停在 draft 而非更高的直接原因。寫任何真實 subagent 前,務必先跑一次最小範例並實際呼叫觀察行為。

---
## 選用判準

與 `subagents/00-context-isolation.md` 銜接:一旦確定要委派、且這個委派模式會被重複使用(不是一次性任務)→ 值得寫成自訂 agent 而非每次現場寫 prompt。與內建的泛用 agent(如 `general-purpose`)的差異在於:自訂 agent 可以把「這個角色該知道什麼背景、該用哪些工具、不該碰哪些工具」焊死在定義裡,不用每次呼叫都重複交代。

---
## Context 成本

成本分兩段,跟 skill 的 progressive disclosure 同一個模式:

- **常駐主對話**:每個可用 agent 的 `name`、`description` 與 `(Tools: ...)` 清單,會以「Available agent types」列表的形式出現在主 session 的 context 裡,供 Claude 判斷要不要委派。所以 agent 定義**不是**零成本——`description` 越長,每個 session 常駐的 token 越多。
- **按需才載入**:frontmatter 以下的 system prompt 本文,只在 spawn 那個 subagent 時才進到**它自己的** context,不佔主對話。

> 查證日期:2026-09-29;Claude Code 2.1.285。**實測**依據:本次 session 的 system prompt 裡可直接看到 `claude`、`claude-code-guide`、`Explore`、`general-purpose`、`Plan`、`statusline-setup` 各自的一段 description 與 Tools 清單(本篇上方 `tools` 一節引用的就是這份清單)。**未實測**:自訂 agent 的 system prompt 本文確實不出現在主 context——這部分是推論,依據是列表裡只看得到 description。

---
## 失效模式

**症狀**:自訂 subagent 被呼叫後,行為跟泛用 agent 沒有差異,或完全沒被自動選中。

**根本原因(推論,未實測確認)**:`description` 寫得太籠統,Claude 判斷不出「這個任務該交給這個特化 agent」;或 `tools` 限制寫錯,導致 agent 缺乏完成任務必要的工具而中途卡住。

**Debug 路徑**:先確認 agent 檔案位置正確(專案層 vs 個人層)、frontmatter 語法無誤,再拿一個明確落在它 `description` 描述範圍內的任務手動指名呼叫,觀察行為是否符合預期,再測試不指名、單靠 description 是否會被自動選中。

---
## References
- Subagents 官方文件(URL 待查證,見下方 VERIFY)
- 對照:`subagents/00-context-isolation.md`、`2_context-and-cost/claude-md/05-auto-memory.md`(Subagents 小節)

> [VERIFY]: 官方文件確切 URL 本 session 未查證,不可捏造連結。
