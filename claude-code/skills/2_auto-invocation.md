---
type: mechanism
status: draft
prerequisites: [skills/1_skill-md-frontmatter]
related: []
last_reviewed: 2026-08-06
checked_against_version: null
---

# Auto-Invocation:Claude 怎麼判斷該不該自動叫用一個 Skill

## 是什麼

沒有設 `disable-model-invocation: true` 的 skill,不需要你打 `/name`,Claude 會依據 `description` 欄位的文字內容,自行判斷目前任務是否與這個 skill 相關,相關就主動觸發。

這與 `subagents/1_custom-agent-frontmatter.md` 裡自訂 agent 的 `description` 判準邏輯是同一套機制——skill 與 subagent 都靠這段文字讓 Claude 做「該不該用你」的判斷,寫法原則相通。

> [VERIFY]: 判斷的確切機制(是每個 session 啟動時把所有 skill 的 description 一次性放進某個候選清單讓 Claude 檢索,還是每次使用者發話時才動態比對)未在本 session 查證,只能確定「description 品質直接決定觸發準確度」這個結果,機制本身待確認。

## 選用判準

這篇要回答的問題是「description 該怎麼寫」,不是「該不該讓這個 skill 可以被自動叫用」(那是 `skills/1_skill-md-frontmatter.md` 裡 `disable-model-invocation` 的判準)。

寫 description 的具體判準:

- 要寫「什麼情況該用」而非「這是什麼」——本 session 系統提示裡列出的內建 agent description(例如 `claude-code-guide`)就是這種寫法:「Use this agent when the user asks questions...」,而非單純介紹功能。Skill 的 description 應該仿照這個模式。
- 要包含觸發情境的關鍵字,而非只有抽象描述——這樣才能跟使用者實際打出來的話對得上。

## Context 成本

本篇與 `skills/1_skill-md-frontmatter.md` 共用同一個未解的 VERIFY:description 欄位是否常駐啟動 context(供比對用),還是每次判斷才動態讀取。兩篇都留了這個問題,不在此重複展開,只互相參照。

## 失效模式

**症狀 1**:Skill 該觸發時沒觸發。**根本原因**:description 太籠統或用詞跟使用者實際會打的話對不上。**修法**:把 description 換成更貼近真實使用情境的措辭,而非工整的功能說明。

**症狀 2**:Skill 在不相關的情境被誤觸發。**根本原因**:description 涵蓋範圍寫得太寬。**修法**:收窄 description,或如果誤觸發的代價高,直接改用 `disable-model-invocation: true` 放棄 auto-invocation,改成純手動呼叫——這是把「選用判準」的問題丟回上一篇處理,而非在這篇解決。

**Debug 路徑**:同一句話分別測試「應該觸發」和「不該觸發」兩種情境各跑幾次,觀察 hit rate,而不是只測一次就下結論——auto-invocation 判斷本質上不是規則式的,零星測試容易誤判。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- Skills 官方文件(URL 待查證)
- 對照:`skills/1_skill-md-frontmatter.md`、`subagents/1_custom-agent-frontmatter.md`(同一套 description 判準邏輯)

> [VERIFY]: References 裡官方文件確切 URL 未查證。
