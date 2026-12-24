---
title: Claude Code — Skill vs CLAUDE.md：規則該放哪裡
aliases: [skill vs CLAUDE.md]
tags: [claude-code, skills, claude-md, decision]
created: 2026-08-07
type: decision
status: draft
prerequisites: [4_skills/01-skill-md-frontmatter, 2_context-and-cost/claude-md/06-when-to-load]
related:
  - "[[03-skill-vs-plugin-distribution]]"
  - "[[04-rules]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Skill vs CLAUDE.md：規則該放哪裡

> [!summary] TL;DR
> - 問一句：這條規則在 90% 的 session 裡用得到嗎？用得到 → CLAUDE.md（或無 `paths` 的 rule）；用不到但是一整套多步驟流程 → skill。
> - 只對特定檔案成立的執行細節 → path-scoped rule。
> - 短規則、只在特定任務類型用到：有明確檔案路徑特徵就用 path-scoped rule，靠使用者說要做什麼來觸發就用 skill。
> - 「絕對不能被忽略」→ hook 或 `permissions.deny`。

---
## 兩者各自解決什麼問題

CLAUDE.md(含 `.claude/rules/*.md` 無 `paths` 版本)解決的是「每個 session 都成立的規範」——不管這次任務碰不碰得到相關程式碼,這條規則都該在。載入時機是 session 啟動的 eager loading(見既有 `2_context-and-cost/claude-md/01-loading-mode.md`、`2_context-and-cost/claude-md/06-when-to-load.md`)。

Skill 解決的是「偶爾才用得到的多步驟流程或專門知識」——不是每次都成立,而是「被呼叫或被判定相關時才需要」。它的 body 用 progressive disclosure 的方式載入:frontmatter 的 `description` 是輕量的候選清單項目(見 `4_skills/02-auto-invocation.md`),完整 body 只在真的被觸發時才進 context。

兩者的根本差異不是「內容重不重要」,而是「這條資訊每個 session 都要在場,還是可以等到真的用得到才出現」。

---
## 決策測試

問一句:**這條規則,在 90% 的 session 裡用得到嗎?**

- 用得到 → CLAUDE.md(或無 `paths` 的 rule)。全程佔用 context 是必要成本,因為它幾乎每次都要用。
- 用不到,但一旦用到就是一整套多步驟流程(不只是一句規則)→ Skill。讓它平常不佔 context,只在真的觸發時才付出成本。
- 用不到,且只是單一檔案相關的執行細節(不是「流程」而是「這個目錄的慣例」)→ 不是這篇的範圍,見既有 `2_context-and-cost/claude-md/04-rules.md` 的 path-scoped rules。

---
## 邊界案例

**兩者都說得通的情況**:一條規則本身很短(一兩句話),但只在特定任務類型(例如「寫 migration」)才用得到。

- 若這個任務類型有明確的檔案路徑特徵(例如都在 `alembic/**` 底下)→ 用 path-scoped rule(`2_context-and-cost/claude-md/04-rules.md`),觸發時機是「讀到符合檔案」,比 skill 的「Claude 判斷任務相關」更確定。
- 若這個任務類型沒有明確檔案路徑、是靠「使用者說要做什麼」觸發(例如「幫我準備一份 PR 描述」)→ 用 skill,因為 path-scoped rule 沒有觸發點可以掛。

**都不夠的情況**:規則短、每次都用得到,但你想要「絕對不能被忽略」——這已經不是 CLAUDE.md/skill 的範圍,是 `2_context-and-cost/claude-md/07-enforcement.md` 討論的 guidance vs enforcement 邊界,該考慮 hook 或 `permissions.deny`。

---
## References
- 既有筆記:`2_context-and-cost/claude-md/01-loading-mode.md`、`2_context-and-cost/claude-md/04-rules.md`、`2_context-and-cost/claude-md/06-when-to-load.md`、`2_context-and-cost/claude-md/07-enforcement.md`
- `4_skills/01-skill-md-frontmatter.md`、`4_skills/02-auto-invocation.md`
