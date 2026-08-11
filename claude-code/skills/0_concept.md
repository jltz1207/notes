# Skills (技能)

- 是用來擴充 Claude 專門能力的封裝包
- 由一個 SKILL.md 檔案加上說明、指示、以及可選的輔助資源（script、template、參考文件）組成，Claude 會在判斷相關時自動調用。

---
## 1. **核心概念：漸進式披露（progressive disclosure）**

這是 Skills 最重要的設計，分三層：

1. **啟動時**——只把每個 Skill 的 `name` 和 `description` 載入系統提示。Claude 在啟動時載入這些 metadata 來判斷有哪些 Skill 可用，這是第一層，發現 Skill 但尚未載入完整指示。
2. **判定相關時**——才讀取 SKILL.md 本體到 context。
3. **需要更深資料時**——才去讀 SKILL.md 引用的子檔案（例如 `FORMS.md`、`reference.md`）或執行附帶腳本。

例如系統提示裡有 pdf-processing 的描述，使用者說「幫我抽出這份 PDF 的文字」，Claude 就 cat SKILL.md 載入指示；判斷不需要填表，就不讀 FORMS.md。這對你做 RAG 應該很有共鳴——本質上是把 context 當成稀缺資源做 lazy loading，而不是一次塞爆。

---
## 2. **檔案結構**

Skill 是一個包含 SKILL.md 的目錄，SKILL.md 由 YAML frontmatter 加 Markdown 內容組成。其中 description 欄位決定 Claude 何時調用這個 Skill——所以 description 寫得夠具體、包含觸發詞，是 Skill 好不好用的關鍵，比內文更重要。

```
pdf/
├── SKILL.md              # 唯一必需檔。入口與導航
├── FORMS.md              # 填表指南,需要時才讀
├── reference.md          # API 完整參考,需要時才讀
├── examples.md           # 使用範例,需要時才讀
└── scripts/
    ├── analyze_form.py   # 工具腳本,被「執行」而非「讀取」
    ├── fill_form.py
    └── validate.py
```
- 只有 SKILL.md 是必需的,其他所有東西都由 agent 在需要時用 Read 工具載入。
    - 最簡單的 Skill 甚至可以只有一個 SKILL.md,連子資料夾都不用

---
## 必需檔:`SKILL.md`

| 項目 | 內容 |
|---|---|
| 是否必需 | ✅ 唯一必需的檔案 |
| 用途 | 整個 Skill 的入口與目錄。不是塞滿所有知識的地方,而是提供概覽,並把 Claude 指向更詳細的材料——像 onboarding 指南裡的目錄。 |
| 載入方式 | 觸發時(第二層):當 Skill 變得相關,Claude 用 bash 的 Read 工具讀取。 |
| 組成 | YAML frontmatter + Markdown 內文 |
| 關鍵細節 | 內文建議控制在 500 行以內以維持效能,超過就拆成獨立檔案。 |

---
## 可選檔:參考檔(`FORMS.md`、`reference.md`、`examples.md` 等)

| 項目 | 內容 |
|---|---|
| 是否必需 | ⬜ 可選 |
| 用途 | 把細節從主檔搬出來的深度資料。Claude 只在真正需要那個功能時才讀——要填表才讀 FORMS.md,要看 API 才讀 reference.md。 |
| 載入方式 | 需要時(第三層)才讀。在被實際讀取前,完全不消耗 context token。 |
| 命名規則 | 用能表達內容的檔名,像 `form_validation_rules.md`,而非 `doc2.md`——因為 Claude 是像瀏覽檔案系統一樣導航,看得懂的檔名才找得到。 |
| 結構約束 | 引用只能一層深,須從 SKILL.md 直接連出。巢狀太深時,Claude 可能只用 `head -100` 預覽而非完整讀取,導致資訊不完整。 |
---
## 可選檔:`scripts/` 裡的腳本(`.py` 等)

| 項目 | 內容 |
|---|---|
| 是否必需 | ⬜ 可選 |
| 用途 | 工具腳本。跟參考檔處理方式**完全不同**——被「執行」而非「讀取」。 |
| 載入方式 | 被執行:透過 bash 執行,不需把內容載入 context,只有腳本的「輸出」才消耗 token。 |
| 為何用腳本 | 預先寫好的腳本比臨場生成更可靠、省 token、省時、保證一致性。一支 200 行腳本執行時,程式碼一個 token 都不佔。 |
| 指令寫法 | 須明確標示用途:執行 →「Run `analyze_form.py`」;當參考讀 →「See `analyze_form.py` for the algorithm」。 |

---
## 3. **載入位置（Claude Code）**

Project Skills 放 `.claude/skills/`，可透過 git 與團隊共享；User Skills 放 `~/.claude/skills/`，跨所有專案生效；另外還有隨 plugin 一起安裝的 Plugin Skills。

**與其他機制的分別**

| 機制 | 觸發方式 | 特點 |
|---|---|---|
| CLAUDE.md | 永遠載入 | 專案常駐規則，會一直佔 context |
| Skill | Claude 自主判斷 | 按需載入，可帶腳本與多層檔案 |
| Slash command | 使用者手動打 `/xxx` | 明確、可預期 |
| Subagent | 委派任務 | 獨立 context window |
| MCP | 外部工具連接 | 提供新的 tool，不是提供知識 |

一個實用的判斷準則：**規則永遠適用 → 寫進 CLAUDE.md；只在特定情境適用 → 寫成 Skill。**你之前建的那套 gap analysis / note generation 的 prompt template，其實正是很典型的 Skill 候選——與其每次貼 prompt，不如包成 Skill 讓 Claude 自己認出情境。