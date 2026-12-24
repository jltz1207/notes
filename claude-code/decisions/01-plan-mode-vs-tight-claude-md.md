---
title: Claude Code — Plan Mode vs 緊的 CLAUDE.md：防的是不同種類的錯誤
aliases: [plan mode vs CLAUDE.md]
tags: [claude-code, plan-mode, claude-md, decision]
created: 2026-08-10
type: decision
status: draft
prerequisites: [2_context-and-cost/claude-md/07-enforcement, permissions/00-concept]
related:
  - "[[02-skill-vs-claude-md]]"
  - "[[02-plan-mode-prompting]]"
  - "[[07-enforcement]]"
last_reviewed: 2026-08-10
checked_against_version: null
---

# Plan Mode vs 緊的 CLAUDE.md：防的是不同種類的錯誤

> [!summary] TL;DR
> - **Plan Mode** 是執行前的架構關卡：client 端鎖住 `Edit` / `Write`，逼出一份計畫讓你在動手前核准；防的是「整體方向選錯」。
> - **緊的 CLAUDE.md** 仍是 guidance：靠 soft weighting 影響模型；防的是「單一動作違反已知慣例」。
> - 兩者疊加不互斥：先 Plan Mode 審方向，核准後在 CLAUDE.md / rules 約束下實作。
> - 「絕對不能被忽略」的規則兩者都不夠，要用 hook 或 `permissions.deny`。

---
## 兩者各自解決什麼問題

`2_context-and-cost/claude-md/07-enforcement.md` 已經把 Guidance(CLAUDE.md,機率性、模型自己選擇是否遵守)跟 Enforcement(hook/`permissions.deny`,client 端強制執行)分得很清楚,但沒有回答一個介於中間的問題:**Plan Mode 跟「寫得很緊的 CLAUDE.md」比起來,防的是同一種錯誤嗎?**——這正是 gap-analysis 10.4、也是 `claude-code-progress.md` 提過但沒被任何一篇正式筆記回答的問題。

兩者都不是同一軸線上「更強/更弱」的版本,而是防不同種類的錯誤:

- **Plan Mode**(見 `permissions/00-concept.md` 的唯讀工具白名單):是**執行前的架構關卡**。它不是「機率性建議 Claude 要不要規劃」,而是 client 端把 `Edit`/`Write`/`NotebookEdit` 鎖死(`Bash` 則預設交給 classifier 審查,不是整批鎖死,見 `8_plan-mode/01-bash-and-enforcement.md`),逼出一份結構化計畫,由你在**任何檔案被動到之前**逐項核准。它防的是「Claude 選錯了整體方向」——重構切錯模組邊界、漏看了一個關鍵依賴、資料流設計本身就不對。
- **緊的 CLAUDE.md**(強烈措辭的規則、大量負向約束):本質仍是 Guidance 層——內容進 context,靠 soft weighting 影響模型的機率分布,沒有任何 client 端機制保證它一定被遵守(見 `2_context-and-cost/claude-md/01-loading-mode.md` 的 soft-weighting 陷阱)。它防的是「Claude 在單一動作裡違反了一條已知慣例」——用錯了 ORM 寫法、改了不該碰的設定檔、用了團隊禁止的 library。

---
## 決策測試

問:**這次任務的風險,是「整體方向可能一開始就選錯」,還是「執行過程中可能重複違反某條已知規則」?**

- 整體方向風險 → Plan Mode。即使 CLAUDE.md 寫得再緊,它只能影響「每一步怎麼做」,無法在動手之前逼出一次「你打算怎麼做」的人工審閱——這是 Plan Mode 唯一能提供、CLAUDE.md 結構上做不到的保證。
- 已知規則違反風險 → 緊的 CLAUDE.md(或更進一步,`2_context-and-cost/claude-md/07-enforcement.md` 討論的 hook/`permissions.deny`)。Plan Mode 只在動手前擋一次,一旦計畫核准、進入實作階段,它不會逐步檢查每個 Edit 是否符合某條慣例——那是 CLAUDE.md/hook 的工作範圍,不是 Plan Mode 的。

---
## 邊界案例

**兩者疊加,不是互斥**:大型重構的標準組合本來就是「先 Plan Mode 審一次整體方向,核准後在寫得緊的 CLAUDE.md/rules 約束下逐步實作」——`workflows/01-prompt-engineering-fundamentals.md` 的 Build Cycle 六步驟已經隱含這個順序(規劃審閱 → 核准實作),只是沒有明說「這兩層各自防什麼」。

**緊的 CLAUDE.md 也可能在 Plan Mode 內失效**:Plan Mode 產出的計畫仍然是模型生成的文字,如果 CLAUDE.md 因為 soft weighting 或已經被壓縮掉(見既有 `2_context-and-cost/claude-md/06b-compaction.md`)而沒有確實進入 context,Plan Mode 審核的只是「一份看起來合理但其實漏了某條規則」的計畫——你在審閱階段如果不熟悉 CLAUDE.md 內容,同樣審不出這個漏洞。Plan Mode 增加的是「人工核准的關卡」,不是「保證 CLAUDE.md 一定被讀進去」的機制。

**都不夠的情況**:如果某條規則「絕對不能被忽略」(例如禁止 commit 特定檔案),既不該指望 Plan Mode(它只審一次性的整體計畫,不逐條檢查)也不該只依賴緊的 CLAUDE.md(機率性)——這才是 `2_context-and-cost/claude-md/07-enforcement.md` 討論的 hook/`permissions.deny` 該出場的場合。

---
## References
- `2_context-and-cost/claude-md/07-enforcement.md`(Guidance vs Enforcement 框架)
- `permissions/00-concept.md`(Plan Mode 工具白名單)
- `2_context-and-cost/claude-md/01-loading-mode.md`(soft weighting)、`2_context-and-cost/claude-md/06b-compaction.md`(CLAUDE.md 可能因壓縮消失)
- `claude-code-progress.md`(這個問題最早被提出、但未在任何正式筆記回答的出處)
