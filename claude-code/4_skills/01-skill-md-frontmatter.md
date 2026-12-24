---
title: Claude Code — SKILL.md Frontmatter 完整欄位
aliases: [SKILL.md frontmatter, disable-model-invocation, argument-hint, allowed-tools]
tags: [claude-code, skills]
created: 2026-08-07
type: mechanism
status: draft
prerequisites: []
related:
  - "[[02-auto-invocation]]"
  - "[[02-skill-vs-claude-md]]"
  - "[[slash-cmd]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# SKILL.md Frontmatter 完整欄位

> [!summary] TL;DR
> - `description` 是 Claude 判斷要不要自動叫用的依據，比內文更重要。
> - `disable-model-invocation: true` 讓 skill 只能用 `/name` 明確呼叫。
> - `argument-hint` 只影響 autocomplete；`arguments` 讓位置參數改用具名的 `$name`；`allowed-tools` 限制執行期間能用的 tool（確切語法待查證）。
> - 存放位置：專案層 `.claude/skills/`、個人層 `~/.claude/skills/`。
> - skill 從沒被觸發時，先用 `/name` 明確呼叫：找不到是路徑或 frontmatter 問題；找得到但不會自動觸發，才是 description 寫法的問題。

---
## 是什麼

- SKILL.md 由 YAML frontmatter 加 Markdown 內容組成。
    - 其中 description 欄位決定 Claude 何時調用這個 Skill——所以 description 寫得夠具體、包含觸發詞，是 Skill 好不好用的關鍵，比內文更重要。

```yaml
---
description: Fix a GitHub issue following our standards
disable-model-invocation: true
argument-hint: [issue-number]
---
Fix GitHub issue $ARGUMENTS following our coding standards.
```

- `description`:不只是文件用途說明——這段文字是 Claude 判斷「現在這個任務該不該自動叫用這個 skill」的依據(見 `4_skills/02-auto-invocation.md`)。
- `disable-model-invocation`:設為 `true` 時強制這個 skill 只能被明確用 `/name` 呼叫,Claude 不會自動判斷相關性去叫用它。
- `argument-hint`:在 CLI 打 `/name` 時 autocomplete 顯示的參數提示,純 UX,不影響實際傳參邏輯。
- `arguments`:具名參數清單,讓 `$ARGUMENTS[N]`/`$N` 的位置參數改用有意義的名字(`$component`、`$from`、`$to`)——已在 `0_summary/slash-cmd.md`「Your own skills」表格覆蓋,本篇不重複解釋傳參語法本身。
- `allowed-tools`:限制這個 skill 執行期間能用哪些工具——`claude-code-progress.md` 的審計提到這個欄位存在,但未附實際語法範例。

> [VERIFY]: `allowed-tools` 的確切語法(工具名稱陣列?還是類似 permissions 的字串比對語法?)未在本 session 查證。Skill 是否有獨立的 `name` frontmatter 欄位、還是完全依賴檔案/資料夾名稱作為識別——本 session 也未實測確認。

---
## 儲存路徑與 scope

1. `.claude/skills/`(專案層)
2. `~/.claude/skills/`(個人層)

---
## Context 成本

Skill 的 body(system prompt 內容)不會在 session 啟動時載入——只有`被判定相關`或`被明確呼叫時`才進 context,這就是 progressive disclosure(見 `decisions/02-skill-vs-claude-md.md`)。

> [VERIFY]: `description` 欄位本身是否在 session 啟動時就以某種形式常駐 context(供 Claude 判斷要不要觸發)——若是,「body 完全不佔用啟動 context」的説法需要修正為「body 不佔用,description 佔一點點」。這點與 `subagents/01-custom-agent-frontmatter.md` 留下的同一個未解問題相通,本 session 均未實測確認。

---
## 失效模式

**症狀**:寫好的 skill 從未被自動呼叫,或用 `/name` 明確呼叫都找不到。

**根本原因(常見,依推論)**:
- (A) 檔案放錯路徑(見上方儲存路徑 VERIFY)
- (B) `description` 寫得太籠統以致 Claude 判斷不出相關性
- (C) YAML frontmatter 語法本身有誤(例如漏了開頭/結尾的 `---`)

**Debug 路徑**:先用 `/name` 明確呼叫排除「路徑放對但 auto-invocation 沒觸發」的可能性;若明確呼叫都找不到,問題在檔案位置或 frontmatter 語法,不在 description 寫法。

---
## References
- Skills 官方文件(URL 待查證)
- 既有筆記:`0_summary/slash-cmd.md`(「Your own skills」表格,傳參語法)、`4_skills/00-concept.md`(已知截斷的舊筆記)

> [VERIFY]: References 裡官方文件確切 URL 未查證,不可捏造連結。
