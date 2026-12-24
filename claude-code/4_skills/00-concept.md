---
title: Claude Code — Skills 概念
aliases: [skills, skill, SKILL.md, progressive disclosure]
tags: [claude-code, skills]
created: 2026-08-04
related:
  - "[[00b-loading-method]]"
  - "[[01-skill-md-frontmatter]]"
  - "[[02-auto-invocation]]"
---

# Skills（技能）

> [!summary] TL;DR
> - Skill 是擴充 Claude 專門能力的封裝包：一個 `SKILL.md`，加上可選的參考檔與 scripts；Claude 判斷相關時自動調用。
> - **Progressive disclosure** 三層：啟動時只載入 `name` + `description` → 判定相關時讀 `SKILL.md` 本體 → 需要時才讀參考檔或執行 script。
> - `description` 決定 Claude 何時調用，寫得具體、含觸發詞比內文更重要；`SKILL.md` 內文建議控制在 500 行以內。
> - scripts 是被「執行」不是被「讀取」：程式碼不佔 context，只有輸出佔 token。
> - 呼叫名稱 = `[plugin 的 name + ":"] + skill 的 name`；資料夾名稱不參與。

---
## 1. 是什麼

- Skill 是用來擴充 Claude 專門能力的封裝包。
- 由一個 `SKILL.md` 檔案，加上說明、指示，以及可選的輔助資源（script、template、參考文件）組成。
- Claude 會在判斷相關時自動調用。

---
### 1.1 Skill 跑到一半問使用者問題，答完後會繼續嗎？

會，但不是靠機制保證的，而是靠 context 還在。

Skill 不是一個「執行中的程式」，它是**被載入 context 的一段指示文字**。所以流程是：

```text
Claude 判斷要用 study-plan
  → SKILL.md 內容進入 context
  → Claude 照著做，做到「詢問 goal」這步 → 輸出問題，turn 結束
  → 使用者回答
  → 新的 turn 開始，SKILL.md 內容仍在 context 裡
  → Claude 看到指示，接著往下做
```

---
## 2. 核心概念：漸進式披露（progressive disclosure）

這是 Skills 最重要的設計，分三層：

1. **啟動時**：只把每個 Skill 的 `name` 和 `description` 載入 system prompt。
    - Claude 靠這些 metadata 判斷有哪些 Skill 可用。
    - 這是第一層：發現 Skill，但還沒載入完整指示。
2. **判定相關時**：才讀取 `SKILL.md` 本體到 context。
3. **需要更深資料時**：才去讀 `SKILL.md` 引用的子檔案（例如 `FORMS.md`、`reference.md`），或執行附帶的 script。

例子：
- system prompt 裡有 pdf-processing 的描述，使用者說「幫我抽出這份 PDF 的文字」。
- Claude 就 cat `SKILL.md` 載入指示。
- 判斷不需要填表，就不讀 `FORMS.md`。

> 本質上是把 context 當成稀缺資源做 lazy loading，而不是一次塞爆（跟 RAG 的思路相通）。

---
## 3. 檔案結構

Skill 是一個包含 `SKILL.md` 的目錄，`SKILL.md` 由 YAML frontmatter 加 Markdown 內容組成。
- 其中 `description` 欄位決定 Claude 何時調用這個 Skill。
- 所以 description 寫得夠具體、包含觸發詞，是 Skill 好不好用的關鍵，比內文更重要。

```text
.claude/
└── skills/                        # 所有 project-level Skill 都放這
    ├── pdf-forms/                 # Skill 1:一個 Skill = 一個資料夾
    │   ├── SKILL.md               # 唯一必需檔:入口 + 目錄
    │   ├── FORMS.md               # 參考檔:填表細節,需要時才讀
    │   ├── reference.md           # 參考檔:API 參考,需要時才讀
    │   └── scripts/
    │       ├── analyze_form.py    # 腳本:被執行,不佔 context
    │       └── fill_form.py
    │
    ├── adding-retrievers/         # Skill 2:你 AsistAi 的自訂 Skill
    │   ├── SKILL.md
    │   ├── checklist.md           # 參考檔:新增 retriever 檢查清單
    │   └── examples.md
    │
    └── rag-eval-report/           # Skill 3:最簡形態,只有 SKILL.md
        └── SKILL.md
```

- 只有 `SKILL.md` 是必需的，其他所有東西都由 agent 在需要時用 Read 工具載入。
    - 最簡單的 Skill 甚至可以只有一個 `SKILL.md`，連子資料夾都不用。

---
### 3.1 必需檔：`SKILL.md`

| 項目 | 內容 |
|---|---|
| 是否必需 | ✅ 唯一必需的檔案 |
| 用途 | 整個 Skill 的入口與目錄。不是塞滿所有知識的地方,而是提供概覽,並把 Claude 指向更詳細的材料——像 onboarding 指南裡的目錄。 |
| 載入方式 | 觸發時(第二層):當 Skill 變得相關,Claude 用 bash 的 Read 工具讀取。 |
| 組成 | YAML frontmatter + Markdown 內文 |
| 關鍵細節 | 內文建議控制在 500 行以內以維持效能,超過就拆成獨立檔案。 |

---
### 3.2 可選檔：參考檔（`FORMS.md`、`reference.md`、`examples.md` 等）

| 項目 | 內容 |
|---|---|
| 是否必需 | ⬜ 可選 |
| 用途 | 把細節從主檔搬出來的深度資料。Claude 只在真正需要那個功能時才讀——要填表才讀 FORMS.md,要看 API 才讀 reference.md。 |
| 載入方式 | 需要時(第三層)才讀。在被實際讀取前,完全不消耗 context token。 |
| 命名規則 | 用能表達內容的檔名,像 `form_validation_rules.md`,而非 `doc2.md`——因為 Claude 是像瀏覽檔案系統一樣導航,看得懂的檔名才找得到。 |
| 結構約束 | 引用只能一層深,須從 SKILL.md 直接連出。巢狀太深時,Claude 可能只用 `head -100` 預覽而非完整讀取,導致資訊不完整。 |

---
### 3.3 可選檔：`scripts/` 裡的腳本（`.py` 等）

| 項目 | 內容 |
|---|---|
| 是否必需 | ⬜ 可選 |
| 用途 | 工具腳本。跟參考檔處理方式**完全不同**——被「執行」而非「讀取」。 |
| 載入方式 | 被執行:透過 bash 執行,不需把內容載入 context,只有腳本的「輸出」才消耗 token。 |
| 為何用腳本 | 預先寫好的腳本比臨場生成更可靠、省 token、省時、保證一致性。一支 200 行腳本執行時,程式碼一個 token 都不佔。 |
| 指令寫法 | 須明確標示用途:執行 →「Run `analyze_form.py`」;當參考讀 →「See `analyze_form.py` for the algorithm」。 |

---
### 3.4 可選檔備註

可選檔的讀取和 script 的執行：
- 都是 Claude 自己判斷
- 自動觸發，不需要使用者下命令
- 判斷的依據是 `SKILL.md` 內文裡的「指引」

script 執行與否，取決於作者在 `SKILL.md` 裡怎麼寫：

```text
Run analyze_form.py to extract fields → Claude 判斷該執行時就執行
```

---
## 4. 用 slash command 呼叫

### 4.1 Skill 呼叫名稱的組成

| | **① Plugin 內的 skill** | **② 獨立 skill** |
| --- | --- | --- |
| 檔案位置 | `<plugin-root>/skills/<任意資料夾>/SKILL.md` | `~/.claude/skills/<任意資料夾>/SKILL.md`<br>或 `.claude/skills/<任意資料夾>/SKILL.md` |
| 是否有 manifest | ✅ `.claude-plugin/plugin.json` | ❌ 無 |
| 呼叫語法 | `/<plugin name>:<skill name>` | `/<skill name>` |
| 前綴來源 | `plugin.json` 的 `name` 欄位 | 無前綴 |
| 名稱來源 | `SKILL.md` frontmatter 的 `name` | `SKILL.md` frontmatter 的 `name` |
| 資料夾名是否參與 | ❌ 完全不參與 | ❌ 完全不參與 |
| 範例 | `/study-notes:study-plan` | `/note-format` |
| 撞名處理 | namespace 隔離，可共存 | 後載入者覆蓋先載入者 |

**通則**：

```text
呼叫名 = [plugin 的 name + ":"] + skill 的 name
```

---
### 4.2 加不加參數

```text
加上的例子:
/study-notes:study-plan 我想學 LangGraph 的 state management，目標是能在 AsistAi 裡重構現有的 graph
```

Skill 的 body 是文字指示，Claude 讀完會發現 concept 和 goal 都有了，就不再追問。

---
### 4.3 兩種方式的取捨

| | 一次講完 | 等它問 |
| --- | --- | --- |
| 來回次數 | 1 | 2–3 |
| 你需要先想清楚 | ✅ 全部 | ❌ 邊答邊想 |
| 遺漏欄位 | 它仍會追問缺的 | 它逐項確保 |
| 適合 | 你已經知道要學什麼、到什麼程度 | 主題還模糊 |

**建議一次講完**。
- 主題已經很明確才開始的話，追問只是多一輪。
- 真正該讓它問的是 `goal` 模糊的時候：「我想學 plugin」跟「我想學到能發佈」產生的 plan 深度差很多，說不清楚就讓它幫你逼問。
