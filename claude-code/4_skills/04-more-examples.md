---
title: Claude Code — Skill 的 10 個用途
aliases: [skill use cases]
tags: [claude-code, skills]
created: 2026-08-11
related: ["[[claude-code/4_skills/00-concept]]", "[[05-claude-code-asist]]"]
---

# Skill 的用途

> [!summary] TL;DR
> - 不用自訂：Anthropic 預建的 PowerPoint、Excel、Word、PDF skill，環境裡有就自動使用。
> - 需要自訂：凡是牽涉**你自己的**私有知識都要自己寫 `SKILL.md`，例如內部資料查詢、house style、commit 慣例、審查流程、高風險操作 SOP、研究方法論。

---
## 不用自訂(Anthropic 預建,開箱即用)

| # | 用途 | 說明 |
|---|---|---|
| 1 | 文件格式處理 | Anthropic 直接提供 PowerPoint、Excel、Word、PDF 四個預建 Skill,環境裡有就自動使用。 |
| 2 | PDF 抽取與填表 | 屬於上面 PDF 預建 Skill 的能力範圍,抽文字/表格、填表、合併文件都涵蓋。 |

這兩個本質是同一批預建 Skill——預建 Agent Skill 在 claude.ai、Claude API、AWS 上的 Claude Platform、Microsoft Foundry 都可用。你什麼都不用做,叫它做投影片、整理 Excel、填 PDF 就會觸發。

---
## 需要自訂(得自己寫 SKILL.md)

| # | 用途 | 為何必須自訂 |
|---|---|---|
| 3 | 企業內部資料查詢(BigQuery 等) | 需要餵進**你自己的** table schema、欄位定義、過濾規則(如「排除測試帳號」)。 |
| 4 | 團隊 house style / 撰寫規範 | 你們的風格、術語、格式標準是私有知識,Claude 不會預先知道。 |
| 5 | Git commit 訊息生成 | 需綁定**你團隊的** commit 慣例(type/scope 格式等)才有用。 |
| 6 | 程式碼審查流程 | 要把**你專案的**慣例與審查重點固定下來。 |
| 7 | 資料庫遷移 / 高風險操作 | 得寫死**你系統特定的**指令與順序,鎖成 SOP。 |
| 8 | 批次操作 + 驗證 | 驗證規則、計畫檔格式都依**你的**資料結構而定。 |
| 9 | 研究 / 資料綜合工作流 | 要嵌入**你的**方法論(例如你的 faithfulness decompose-then-verify)。 |
| 10 | 領域知識封裝 | 本質就是打包**只有你/你團隊知道的**專業知識。 |

---