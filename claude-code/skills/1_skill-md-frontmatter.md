---
type: mechanism
status: draft
prerequisites: []
related: [skills/2_auto-invocation, decisions/2_skill-vs-claude-md]
last_reviewed: 2026-08-06
checked_against_version: null
---

# SKILL.md Frontmatter 完整欄位

## 是什麼

一個 Skill 用 `.claude/skills/`(專案層)或 `~/.claude/skills/`(個人層)底下的一份定義檔表示,YAML frontmatter + 內文 prompt body 的雙層結構——與 `subagents/1_custom-agent-frontmatter.md` 的組織方式一致。

已知欄位,依 vault 既有 `slash-cmd/cmd.md:96-103` 的真實範例整理:

```yaml
---
description: Fix a GitHub issue following our standards
disable-model-invocation: true
argument-hint: [issue-number]
---
Fix GitHub issue $ARGUMENTS following our coding standards.
```

- `description`:不只是文件用途說明——這段文字是 Claude 判斷「現在這個任務該不該自動叫用這個 skill」的依據(見 `skills/2_auto-invocation.md`)。
- `disable-model-invocation`:設為 `true` 時強制這個 skill 只能被明確用 `/name` 呼叫,Claude 不會自動判斷相關性去叫用它。
- `argument-hint`:在 CLI 打 `/name` 時 autocomplete 顯示的參數提示,純 UX,不影響實際傳參邏輯。
- `arguments`:具名參數清單,讓 `$ARGUMENTS[N]`/`$N` 的位置參數改用有意義的名字(`$component`、`$from`、`$to`)——已在 `slash-cmd/cmd.md`「Your own skills」表格覆蓋,本篇不重複解釋傳參語法本身。
- `allowed-tools`:限制這個 skill 執行期間能用哪些工具——`claude-code-progress.md` 的審計提到這個欄位存在,但未附實際語法範例。

> [VERIFY]: `allowed-tools` 的確切語法(工具名稱陣列?還是類似 permissions 的字串比對語法?)未在本 session 查證。Skill 是否有獨立的 `name` frontmatter 欄位、還是完全依賴檔案/資料夾名稱作為識別——本 session 也未實測確認。

## 儲存路徑與 scope

`.claude/skills/`(專案層)或 `~/.claude/skills/`(個人層)。

> [VERIFY]: `skills/0_concept.md` 原文只寫到「儲存路徑:`.claude/skills/...`」就被截斷。確切是「每個 skill 一個資料夾、裡面放 `SKILL.md`」還是「skills 資料夾下直接放 `<name>.md` 平面檔案」未經本 session 確認——寫實際 skill 前務必先查證,否則可能檔案放錯位置導致 Claude 完全偵測不到。

## 選用判準

這篇談的是「怎麼寫」,不是「該不該用 skill」(那是 `decisions/2_skill-vs-claude-md.md` 的範圍)。本篇內部判準僅限:何時該用 `disable-model-invocation: true`——當這個 skill 有副作用、不該被誤觸發(例如會實際發 PR、跑部署腳本)時,強制 explicit-only 比較安全;純粹提供資訊/範本的 skill 通常可以放給 auto-invocation 判斷。

## Context 成本

Skill 的 body(system prompt 內容)不會在 session 啟動時載入——只有被判定相關或被明確呼叫時才進 context,這就是 progressive disclosure(見 `decisions/2_skill-vs-claude-md.md`)。

> [VERIFY]: `description` 欄位本身是否在 session 啟動時就以某種形式常駐 context(供 Claude 判斷要不要觸發)——若是,「body 完全不佔用啟動 context」的説法需要修正為「body 不佔用,description 佔一點點」。這點與 `subagents/1_custom-agent-frontmatter.md` 留下的同一個未解問題相通,本 session 均未實測確認。

## 失效模式

**症狀**:寫好的 skill 從未被自動呼叫,或用 `/name` 明確呼叫都找不到。

**根本原因(常見,依推論)**:檔案放錯路徑(見上方儲存路徑 VERIFY)、`description` 寫得太籠統以致 Claude 判斷不出相關性、或 YAML frontmatter 語法本身有誤(例如漏了開頭/結尾的 `---`)。

**Debug 路徑**:先用 `/name` 明確呼叫排除「路徑放對但 auto-invocation 沒觸發」的可能性;若明確呼叫都找不到,問題在檔案位置或 frontmatter 語法,不在 description 寫法。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- Skills 官方文件(URL 待查證)
- 既有筆記:`slash-cmd/cmd.md`(「Your own skills」表格,傳參語法)、`skills/0_concept.md`(已知截斷的舊筆記)

> [VERIFY]: References 裡官方文件確切 URL 未查證,不可捏造連結。
