---
title: Claude Code — 請 Claude Code 幫你寫 Skill 時要提供什麼
aliases: [write a skill, skill authoring]
tags: [claude-code, skills]
created: 2026-08-11
related:
  - "[[02-auto-invocation]]"
  - "[[04-more-examples]]"
---

# 請 Claude Code 幫你寫 Skill 時要提供什麼

> [!summary] TL;DR
> - 五類資訊：① 觸發情境（決定 description，最關鍵）② 只有你知道的領域知識與慣例 ③ 固定的步驟順序 ④ 範例輸入 / 輸出 ⑤ 現成的腳本。
> - 沒講清楚觸發詞，Skill 寫得再好也不會被啟動。

---
## 你需要提供的東西（清單）

要 Claude Code 寫出能用的 Skill,你得餵它這幾類資訊:

**① 觸發情境——「什麼時候該用這個 Skill?」**
這決定 description。你要講清楚:使用者/你會怎麼開口、會提到哪些關鍵詞、哪些副檔名或專有名詞。這是最關鍵的,因為Claude 傾向少觸發,除非匹配很明顯才會用。沒講清楚觸發詞,Skill 寫得再好也不會被啟動。

**② 領域知識與慣例——「只有你知道的規則」**
以你的 vault 為例:frontmatter 該有哪些欄位、tag 命名規則、mermaid 圖的慣例、筆記的資料夾結構。以 AsistAi 為例:table schema、`knowledge_base_id` 必填規則、per-user collection 隔離慣例。官方範例就是把 table 名稱、欄位定義、「永遠排除測試帳號」這類規則交給 Claude。

**③ 固定的步驟或工作流——「照什麼順序做?」**
如果任務有明確步驟(先分析→再驗證→才執行),把順序講出來,Claude 會幫你寫成 workflow checklist。

**④ 範例輸入/輸出——「好的成品長怎樣?」**
當產出品質取決於「看過範例」時,提供輸入/輸出配對,就像一般 prompting 那樣。官方的 commit message Skill 就是靠三組範例定義風格的。你給一兩篇「理想的筆記」當範本,效果遠勝抽象描述。

**⑤ 現成的腳本(如果有)**
如果某步驟是確定性操作(掃 frontmatter、找死連結),你手上已有腳本就給它,讓它包進 `scripts/` 而非重寫。
