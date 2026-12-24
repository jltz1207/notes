---
title: Claude Code — Skill 的 Auto-Invocation 與 description 寫法
aliases: [auto-invocation, skill description, undertrigger]
tags: [claude-code, skills]
created: 2026-08-07
type: mechanism
status: draft
prerequisites: [4_skills/01-skill-md-frontmatter]
related:
  - "[[01-skill-md-frontmatter]]"
  - "[[01-custom-agent-frontmatter]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Auto-Invocation：Claude 怎麼判斷該不該自動叫用一個 Skill

> [!summary] TL;DR
> - 沒設 `disable-model-invocation: true` 的 skill，Claude 會依 `description` 判斷是否相關並主動觸發；subagent 的 `description` 是同一套機制。
> - description 寫法：一句「做什麼」+ 一句「Use when」；一律第三人稱；塞進使用者真正會講的關鍵詞、副檔名、同義詞；絕不寫「Helps with documents」這種模糊描述。
> - Claude 傾向 **undertrigger**（少觸發），所以要主動把觸發情境寫全。
> - 硬限制：非空、最多 1,024 字元、不能含 XML tag。
> - description 管「選不選」，內文管「怎麼做」；測試觸發時每種情境跑多次看 hit rate。

---
## 是什麼

沒有設 `disable-model-invocation: true` 的 skill,不需要你打 `/name`,Claude 會依據 `description` 欄位的文字內容,自行判斷目前任務是否與這個 skill 相關,相關就主動觸發。

這與 `subagents/01-custom-agent-frontmatter.md` 裡自訂 agent 的 `description` 判準邏輯是同一套機制——skill 與 subagent 都靠這段文字讓 Claude 做「該不該用你」的判斷,寫法原則相通。

---
## 寫 description 的具體判準:
**一、同時寫清楚「做什麼」和「何時用」**

這是整份指南反覆強調的骨架。description 要同時包含 Skill 做什麼、以及具體該在什麼觸發情境使用。官方的寫法固定是「一句動作 + 一句 Use when」:

> Extract text and tables from PDF files, fill forms, merge documents. **Use when** working with PDF files or when the user mentions PDFs, forms, or document extraction.

前半句是能力,後半句是觸發條件。缺了後半句,Claude 知道它會做什麼,卻不知道何時輪到它。

---

**二、一律用第三人稱**

因為 description 會被注入系統提示,人稱不一致會造成辨識問題。

| | |
|---|---|
| ✅ | Processes Excel files and generates reports |
| ❌ | I can help you process Excel files |
| ❌ | You can use this to process Excel files |

---

**三、塞進使用者真正會講的關鍵詞**

description 要具體、包含關鍵字詞,因為 Claude 是靠它從可能上百個 Skill 中挑出對的那一個。

這裡有個很重要的行為傾向要對抗:**Claude 偏向「少觸發」(undertrigger)**——除非匹配很明顯,否則它傾向不使用這個 Skill。對策是主動放入具體的觸發語句與情境,而不是只寫一句乾巴巴的摘要;必要時甚至可以明說「即使使用者沒有直接講出 X」也要啟動。

所以要把檔案副檔名(`.xlsx`)、同義詞、動作名詞、專有名詞都寫進去。你猜使用者會怎麼開口,就把那些字放進 description。

---

**四、絕不寫模糊的描述**

官方直接點名的反例:

> ❌ Helps with documents <br>
> ❌ Processes data <br>
> ❌ Does stuff with files <br>

「Helps with documents」這種寫法對 Claude 完全沒有幫助——它沒有任何觸發條件。

---

**五、記住兩個硬限制**

description 必須非空、最多 1,024 字元、不能含 XML tag。

值得注意的是:這裡跟「內文要精簡」的原則正好相反。內文每個 token 都在跟對話歷史搶 context,要能省則省;但 description 不會有這個負擔,所以你反而應該**盡量把觸發情境寫全**,不要為了簡潔而漏掉關鍵詞。

---

**六、分工:description 管「選不選」,內文管「怎麼做」**

description 提供足夠細節讓 Claude 判斷何時選它,SKILL.md 其餘部分才負責實作細節。不要把實作步驟塞進 description,那不是它的工作。

---
## Context 成本

本篇與 `4_skills/01-skill-md-frontmatter.md` 共用同一個未解的 VERIFY:description 欄位是否常駐啟動 context(供比對用),還是每次判斷才動態讀取。兩篇都留了這個問題,不在此重複展開,只互相參照。

---
## 失效模式

**症狀 1**:Skill 該觸發時沒觸發。**根本原因**:description 太籠統或用詞跟使用者實際會打的話對不上。**修法**:把 description 換成更貼近真實使用情境的措辭,而非工整的功能說明。

**症狀 2**:Skill 在不相關的情境被誤觸發。**根本原因**:description 涵蓋範圍寫得太寬。**修法**:收窄 description,或如果誤觸發的代價高,直接改用 `disable-model-invocation: true` 放棄 auto-invocation,改成純手動呼叫——這是把「選用判準」的問題丟回上一篇處理,而非在這篇解決。

**Debug 路徑**:同一句話分別測試「應該觸發」和「不該觸發」兩種情境各跑幾次,觀察 hit rate,而不是只測一次就下結論——auto-invocation 判斷本質上不是規則式的,零星測試容易誤判。

---
## References
- Skills 官方文件(URL 待查證)
- 對照:`4_skills/01-skill-md-frontmatter.md`、`subagents/01-custom-agent-frontmatter.md`(同一套 description 判準邏輯)

> [VERIFY]: References 裡官方文件確切 URL 未查證。
