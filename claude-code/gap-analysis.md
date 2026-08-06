# Claude Code 知識缺口分析

> 產生方式：`/remote-control` 知識缺口分析模板。範圍是 `claude-code/` 子樹(而非整個 `notes/` repo，因為 DOMAIN 限定在 Claude Code 概念本身，其餘主題資料夾與此無關)。
> 分析日期：2026-08-06。此後任何一篇筆記被改寫，這份分析就會開始過期——尤其步驟 A 的深度分級。

## 背景設定(來自模板，供後續 session 對照)

- **GOAL**：能在任何一個新任務前，正確選出該用哪個機制(subagent / agent team / workflow / skill / hook / plugin / CLAUDE.md / MCP)，講得出為什麼，並預估它的 context 成本與失效模式。
- **ACTIVE_DELIVERABLE**(已與使用者確認維持原樣)：用 Claude Code 完成 AsistAi 的下一個實質改動(例如 retrieval pipeline 重構)，過程中把整套設定收斂成一份可重用的 project-level 配置：CLAUDE.md + 至少 2 個 skill + 1 個 hook + 1 個自訂 subagent。
- **CURRENT_CONTEXT**：Windows + VS Code + uv；Python / FastAPI / LangGraph / ChromaDB；已用過 MCP；未系統性用過 hooks、subagents、plugins、sandboxing。
- **拆解軸**(已與使用者確認)：抽象層軸 —— context/載入層 → enforcement 層 → 擴充/組合層 → 協作/orchestration 層。凸顯「選機制」決策；遮蔽跨層的時序類失效模式(這類問題散落在各層底下標註，未獨立成軸)。

---

## 步驟 A — 筆記庫盤點

| 檔案 | 標題/主題 | 字數 | 深度 | 指向不存在筆記的 outbound links |
|---|---|---|---|---|
| `README.md` | 頂層索引 | ~326 | 索引，非內容筆記 | 連到已刪除的 `claude-md-as-system-prompt/concept.md`；完全未收錄 `claude-md/` 系列與 `claude-code-progress.md` |
| `CLAUDE.md` | repo 說明 | ~457 | 配置檔 | 第 26-28 行提到已刪除的 `claude-md/README.md`、`claude-md-as-system-prompt/concept.md` |
| `claude-code-progress.md` | 上次自我審核完整 transcript | ~2945 | 真實 session 觀察記錄(素材，非可分級筆記) | 引用的部分缺口已被 `claude-md/` 系列補上(precedence tree、compaction)；MCP/skills/plugins/subagents/hooks-JSON-output 仍未補 |
| `claude-md/00-basic.md` | 三層除錯框架 + 兩套 memory 對照 + mechanism ladder | 179 | SHALLOW(定位為地圖) | — |
| `claude-md/01-loading-mode.md` | Eager/Lazy 載入、Ordering、soft weighting、`--add-dir`、HTML 註解剝除 | 823 | SOLID(缺犯規4：無真實觀察紀錄) | Prereq 誤植 `00-mental-model.md`(實際檔名 `00-basic.md`) |
| `claude-md/02-scopes-and-locations.md` | 四個位置、`/init`、worktree 陷阱、`claudeMdExcludes` | 492 | SOLID(缺犯規4) | Prereq 誤植 `01-resolution-walk.md`(實際檔名 `01-loading-mode.md`) |
| `claude-md/03-imports.md` | `@path` 語法、external import 對話框、`AGENTS.md` 橋接 | 423 | SOLID(缺犯規4) | Prereq 正確 |
| `claude-md/04-rules.md` | `.claude/rules/`、path-scoped、AsistAi 真實對照表、rules vs skills vs CLAUDE.md 決策表 | 682 | SOLID，全庫最紮實一篇 | Prereq 正確 |
| `claude-md/04b-rules-symlink.md` | Symlink 用法、團隊協作陷阱 | 164 | SOLID，但無 Source/Prereq/Verify 標頭 | 結構不一致，非壞連結 |
| `claude-md/05-auto-memory.md` | Auto memory 完整機制、`modified` 保鮮期、subagent 隔離 | 594 | SOLID(缺犯規4) | Prereq 誤植 `00-mental-model.md` |
| `claude-md/06-when-to-load.md` | 三分類載入時機、規劃 vs 執行細節(附 AsistAi indexer 情境) | 283 | SOLID(缺犯規4) | 短編號引用，不構成壞連結 |
| `claude-md/06b-compaction.md` | Compaction 存活差異、診斷、設計後果 | 159 | SOLID，精簡但缺犯規4 | 無 Source/Prereq 標頭 |
| `claude-md/07-enforcement.md` | Guidance vs Enforcement、四機制表、managed CLAUDE.md vs managed settings | 391 | SOLID，對 GOAL 最直接相關 | Prereq 誤植 `00-mental-model.md` |
| `claude-md/08-debugging-playbook.md` | 7 步驟除錯清單、症狀→成因表(10列) | 410 | SOLID，失效模式最完整單篇 | Prereq 正確 |
| `claude-md/summary/summary.md` | Precedence tree 速查 | 166 | SHALLOW(定位為 cheat sheet) | — |
| `hooks/concept.md` | Hook 機制、exit code、生命週期事件 | 336 | SHALLOW ⚠️**含已知造假 schema，未修正** | — |
| `permissions/concept.md` | Deny>Ask>Allow、三模式、config 語法 | 293 | SHALLOW(precedence tree 在第 2 項截斷) | 檔案自身截斷 |
| `plugins/concept.md` | 插件可打包內容、安裝範圍 | 101 | STUB(截斷) | 檔案自身截斷 |
| `skills/concept.md` | Skill 定義 | 58 | STUB，全庫最薄 | 檔案自身截斷 |
| `session-and-context-storage/concept.md` | 聊天紀錄存放、context window 揮發性、resume 影響 | 137 | SHALLOW | — |
| `tools/concept.md` | 內建工具清單 | 126 | SHALLOW(純分類) | — |
| `slash-cmd/cmd.md` | 全指令分類參照表，每列含「when to reach for it」 | 1536 | SOLID(作為參照表)，但非概念筆記 | — |
| `workflows/long-session-best-practices.md` | 分支隔離、PreCompact hook、TodoWrite | 183 | SHALLOW ⚠️**worktree 定義仍是錯的，未修正** | — |
| `workflows/plan-mode-prompting.md` | Plan Mode 重要性 + 範例 prompt | 76 | STUB | — |
| `workflows/prompt-engineering-fundamentals.md` | Build Cycle、prompt 結構公式 | 365 | SOLID(prompting 技巧)，但偏離 DOMAIN 軸心 | — |
| `workflows/study-plan.md` | 7 模組課程大綱 | 606 | STUB(目錄，非內容) | — |

**系統性觀察**：

1. 全庫幾乎沒有一篇滿足模板犯規 4(真實 session 觀察)——`claude-md/` 系列的 Verify 步驟都只是操作腳本，沒有任何一篇記錄「我跑了，看到 X」的實際結果。
2. 兩個已知錯誤仍未修正：`hooks/concept.md` 的假造 schema、`workflows/long-session-best-practices.md` 的 worktree 誤述——都是 `claude-code-progress.md` 上次審核已點名，但重寫 `claude-md/` 系列時沒有回頭訂正。

---

## 步驟 B — Canonical 概念圖譜(抽象層軸)

與筆記內容無關，獨立列出達到 GOAL 水平需掌握的概念。

### Layer 0 · Model/Context 基礎層(LLM 如何消費被餵進去的東西)

- 扁平 token 序列，CLAUDE.md 沒有特權 system 區域，是以 user-message 層級注入
- Attention-based soft weighting：位置/新近度偏向，非確定性覆蓋
- Prompt caching 機制：cache breakpoint、什麼操作會使快取失效、`/cd` 如何刻意保留快取
- Token 預算會計：system prompt、tool definitions、已載入 memory files、對話歷史各自的佔比

### Layer 1 · 載入/組態層(什麼會進 context，何時進)

- CLAUDE.md 五層 precedence(Managed → User → Project → Local)與「concatenation 不是 override」
- Walk-up 目錄樹解析(只走主幹、不橫移、eager)vs fixed-location scope
- 子目錄 CLAUDE.md / path-scoped rules 的 lazy loading(讀檔觸發，非相關性判斷觸發)
- `.claude/rules/*.md` 有無 `paths` frontmatter 的成本模型差異
- `@import` 機制：launch 時展開、遞迴上限、external-import 核准對話框的信任邊界
- Auto memory(`MEMORY.md` 200行/25KB 索引 + 按需 topic files)vs CLAUDE.md：誰寫的、machine-local vs committed
- `settings.json` / `settings.local.json` 的 **merge** 語意(陣列合併、標量覆蓋)，與 CLAUDE.md 的 **concatenation** 語意是兩種不同機制
- Compaction 對各載入層的存活差異(root 重新注入，子樹要等重新讀取)
- `/context`、`/memory`、`/doctor` 作為此層的內省工具

### Layer 2 · Enforcement/執行邊界層(什麼會確定性地限制 agent 行為)

- Guidance(機率性，模型讀了自己決定)vs Enforcement(確定性，harness 執行)的根本二分
- Permissions 五層 precedence tree + 單一層內 deny>ask>allow 的評估順序
- Permission modes(Default / Auto-Accept Edits / Plan Mode / `--dangerously-skip-permissions`)作為 session 層級開關，與 settings 層級規則是不同東西
- Hooks 完整 lifecycle 事件表(需對照官方文件核對版本正確性)
- Hook exit code 正確語意(0 = 放行且 Claude 無感；2 = 阻擋且 stderr 灌給 Claude；其餘非 0 = 非阻擋錯誤，stderr 進使用者 transcript，不保證進 Claude context)
- Hook 的 JSON-on-stdout 輸出通道：`permissionDecision`、`decision`/`reason`、`additionalContext` —— 比純 exit code 更細緻的 allow/deny/ask 或注入上下文手段
- Hook input contract：JSON 從 **stdin** 傳入(如 `tool_input.file_path`)，不是環境變數
- Sandboxing(`sandbox.enabled`、`sandbox.network`)作為另一層確定性邊界
- `--append-system-prompt` 作為唯一非 user-message 層級的注入點，及其「仍是 guidance」的本質
- Managed policy CLAUDE.md vs managed settings 的職責分工(提醒 vs 控制)

### Layer 3 · 擴充/組合層(可重用能力怎麼打包、常駐成本多少)

- SKILL.md 完整 frontmatter(`name`/`description`/`allowed-tools`/`argument-hint`/`arguments`/`disable-model-invocation`)
- Progressive disclosure：skill body 只在觸發時載入；explicit `/name` 呼叫 vs description-based auto-invocation 的判斷機制
- Skill 可綁定的 bundled scripts/resources
- Subagent(Task tool)機制：冷啟動、zero conversation memory(prompt 即全部已知資訊)、foreground vs background、Plan Mode 下限制為唯讀變體、`isolation: "worktree"` 隔離
- Fork(`/fork`)vs 一般 subagent 的差異：fork 繼承 parent conversation + system prompt，一般 subagent 不會
- Plugins：`plugin.json` manifest 格式、marketplace 註冊/發現(`/plugin marketplace add`)、版本 pinning、啟用/停用生命週期；plugin 作為打包 skills+subagents+hooks+slash commands+output styles+MCP servers 的正規發佈單位
- MCP：transport 類型(stdio vs SSE/HTTP)、server 定義位置(`.mcp.json`/settings)、`mcp__<server>__<tool>` 權限命名空間、MCP server 本質是被授權 tool-call 存取的任意程式碼(信任邊界決策，非單純設定步驟)
- Output styles：另一種可組合擴充(回應格式/verbosity)

### Layer 4 · 協作/Orchestration 層(多 agent、多 session 組合)

- Git worktree 隔離的平行 session：各自獨立 working directory，共用同一份 `.git` object store
- Background 執行(`/background`、`claude agents`)、`/loop`、`/batch`(大規模拆解成多 subagent + 多 worktree + 多 PR)
- `/fork` vs `/subtask` vs `/branch` 的機制差異(繼承範圍、回報方式、是否共用 conversation)
- Cloud/remote agents(`/autofix-pr`、排程 routines)作為脫離互動 session 的執行模式
- 失效模式作為一等公民：endless correction loop、phantom file paths、shared-module breakage 的辨識訊號與介入時機
- 多 agent 間的 context 隔離邊界：conversation memory、auto memory、system prompt 各自會不會跨 agent 共享

---

## 步驟 C — 比對

### Layer 0

| 概念 | 分類 | 說明 |
|---|---|---|
| 扁平 token 序列/無特權 system 區域 | MENTIONED_ONLY | `claude-md/07-enforcement.md:17` 有一句「CLAUDE.md 是以 user message 的形式送進 context」，但沒有展開成一般化框架 |
| Attention-based soft weighting | COVERED_SOLID | `claude-md/01-loading-mode.md` 完整段落，含具體後果推論 |
| Prompt caching 機制 | MENTIONED_ONLY | 只有 `slash-cmd/cmd.md:24` 一行提到 `/cd` 保留快取，無展開 |
| Token 預算會計 | MISSING | 沒有任何檔案量化過各機制的絕對 token 成本(`04-rules.md` 的 verify 步驟要求自己量測，但沒有記錄結果) |

### Layer 1

| 概念 | 分類 | 說明 |
|---|---|---|
| CLAUDE.md 五層 precedence + concatenation | COVERED_SOLID | `00`、`02`、`07`、`summary` 都覆蓋 |
| Walk-up 解析(主幹、eager) | COVERED_SOLID | `01` |
| 子目錄/path rules 的 lazy loading | COVERED_SOLID | `01`、`04`、`06` |
| Rules 有無 `paths` 的成本模型 | COVERED_SOLID | `04`，全庫最紮實 |
| `@import` 機制 | COVERED_SOLID | `03` |
| Auto memory | COVERED_SOLID | `05` |
| `settings.json` merge 語意 vs CLAUDE.md concatenation | COVERED_SHALLOW | `01-loading-mode.md:118-121` 只有一句「merge 的設定，不消耗 token」，沒有展開陣列合併/標量覆蓋的具體規則 |
| Compaction 存活差異 | COVERED_SOLID | `06b` |
| `/context`/`/memory`/`/doctor` | COVERED_SOLID | `08` |

### Layer 2

| 概念 | 分類 | 說明 |
|---|---|---|
| Guidance vs Enforcement 二分 | COVERED_SOLID | `07`，全庫最佳決策框架 |
| Permissions 五層 precedence + deny>ask>allow | COVERED_SHALLOW | `permissions/concept.md` 精確講完 deny>ask>allow(單層內)，但完整五層 precedence tree 在第 2 項截斷；沒有任何一篇把兩者合併成完整流程 |
| Permission modes | COVERED_SOLID | `permissions/concept.md` 2.1–2.4 完整未截斷 |
| Hooks lifecycle 事件表 | COVERED_SHALLOW ⚠️ | `hooks/concept.md` 涵蓋廣，但 schema 造假、部分事件版本存疑 |
| Hook exit code 正確語意 | MISSING | 現有筆記寫錯；正確版本只存在於 `claude-code-progress.md` 的審核評論裡，不是獨立筆記 |
| JSON stdout channel | MISSING | `claude-code-progress.md` 已標記為缺，至今無任何檔案補上 |
| Hook input contract(stdin JSON) | MISSING | 現有筆記寫成環境變數，是錯的 |
| Sandboxing | MISSING | 完全沒出現在任何筆記裡(連 CLI banner 都提示了新功能) |
| `--append-system-prompt` | COVERED_SOLID | `07` |
| Managed CLAUDE.md vs managed settings | COVERED_SOLID | `07`，含合規團隊誤用案例 |

### Layer 3

| 概念 | 分類 | 說明 |
|---|---|---|
| SKILL.md 完整 frontmatter | COVERED_SHALLOW | `slash-cmd/cmd.md` 的「Your own skills」段落其實講得不錯，但那是指令參考表的附帶內容，不是 skills 概念本身的說明；`skills/concept.md` 本身是全庫最薄的 STUB |
| Progressive disclosure / auto-invocation 判斷機制 | MISSING | `disable-model-invocation` 暗示有 auto-invocation，但沒有檔案解釋判斷依據 |
| Bundled scripts/resources | MISSING | — |
| Subagent 冷啟動/zero memory/foreground-background/worktree isolation | MENTIONED_ONLY | 散落三處：`tools/concept.md:37` 一句話、`05-auto-memory.md` 提到不繼承 memory、`slash-cmd/cmd.md` 有語法沒機制，沒有一篇整合 |
| Fork vs subagent 差異 | MENTIONED_ONLY | 只有 `05-auto-memory.md:176-178` 一句話 |
| Plugins manifest/marketplace/版本 | MISSING | `plugins/concept.md` 在講到 project-level 位置前截斷 |
| MCP 端到端 | MISSING | 只有 `tools/concept.md` 一句話 + `study-plan.md` 課程大綱；`claude-code-progress.md` 早就標記為「幾乎完全缺」，至今未補 |
| Output styles | MISSING | 只在 `plugins/concept.md` 的清單裡被提一個名詞 |

### Layer 4

| 概念 | 分類 | 說明 |
|---|---|---|
| Git worktree 機制本身 | COVERED_SHALLOW | `02-scopes-and-locations.md` 講的是「worktree 對 CLAUDE.md 載入的影響」，不是 worktree 機制本身；`long-session-best-practices.md` 提到但定義是錯的 |
| Background/loop/batch | MENTIONED_ONLY | `slash-cmd/cmd.md` 有語法+使用時機，但沒有解釋失效模式或機制原理 |
| Fork vs subtask vs branch 差異 | MENTIONED_ONLY | 同上，只有語法表 |
| Cloud/remote agents | MENTIONED_ONLY | `slash-cmd/cmd.md` 一行帶過 |
| 失效模式辨識與介入時機(多 agent 情境) | COVERED_SHALLOW | `study-plan.md` 點名不展開；`08-debugging-playbook.md` 的症狀→成因表是針對「CLAUDE.md/rules 為何不生效」，不是針對「多 agent 協作為何跑歪」這個子題 |
| 多 agent context 隔離邊界總表 | COVERED_SHALLOW | `05-auto-memory.md` 有講 subagent 不繼承 auto memory，但沒有整合成完整對照表 |

---

## 步驟 D — 優先排序與學習路徑

### P0(現正阻塞 ACTIVE_DELIVERABLE：需要 1 個 hook + 2 個 skill + 1 個自訂 subagent)

| 缺口 | 前置條件 | 理由 |
|---|---|---|
| Hooks 正確 schema + exit code 語意 + JSON stdout channel | 無 | 要交付 1 個 hook，而現有筆記(`hooks/concept.md`)的 schema 是確認造假的；照抄會在 settings.json 裡靜默失效 |
| Skills 完整機制(frontmatter、progressive disclosure、auto vs explicit invocation) | 無 | 要交付 2 個 skill；`04-rules.md` 已經打好「rules vs skills vs CLAUDE.md」的決策表基礎，但 skill 本身的結構(`SKILL.md`)幾乎是空白 |
| Subagent/Task 機制(冷啟動、worktree isolation、foreground/background) | 建議先懂 Skills 的按需載入概念 | 要交付 1 個自訂 subagent；目前散落三處、沒有整合，且「零記憶」這個特性直接決定 subagent prompt 該怎麼寫 |

### P1(三個月內需要)

| 缺口 | 前置條件 | 理由 |
|---|---|---|
| Permissions 完整五層 precedence | 建議在 hooks/skills/subagent 都學過後 | 這三者各自被什麼權限層管控，是理解「為何某個 subagent 做不到某件事」的基礎；目前是團隊/enterprise 情境才會撞到，AsistAi 現在是個人專案，故非 P0 |
| MCP 端到端(transport、trust boundary、權限命名空間) | 無直接前置 | Retrieval pipeline 重構若涉及外部服務(向量DB、API)會用到；且是把這次「收斂成可重用配置」延伸到「連接真實 workflow」的下一步，`study-plan.md` module 5 已點名 |
| Sandboxing 機制 | 建議在 subagent/background 執行機制學完後 | Safe autonomous operation 的最後一塊拼圖，`study-plan.md` module 6 已點名；CLI 本身都在提示新功能 |
| Plugins 完整機制(manifest、marketplace、版本) | 建議在 hooks/skills/subagent 都學會後 | 如果要把這次收斂出的配置打包成可分享/跨專案復用的單位，需要 plugin 知識；deliverable 沒明講要發布，故排 P1 而非 P0 |
| Orchestration 層(worktree 真實機制、fork/subtask/branch 差異、background/loop/batch 失效模式) | 建議在 subagent 機制學完後 | `study-plan.md` module 6 主題；這次 deliverable 只需要單一 subagent，還沒到多 agent 協作的必要程度 |

### P2(值得知道)

- Token/prompt caching 機制細節 —— 對日常操作影響小，優先度低
- Output styles —— 冷門功能
- Layer 0 的底層理論框架(扁平 token 序列)—— 已有 soft weighting 這個實用結論可用，底層理論非當務之急

### 額外：已知錯誤，優先修正順序高於「學新東西」

- `hooks/concept.md` 的假造 schema —— **必須先修正**，因為 P0 就是要做 hook，照抄現有筆記會直接失敗
- `workflows/long-session-best-practices.md` 的 worktree 誤述 —— 優先度較低(P1)，不會直接讓 hook/skill/subagent 失敗，但仍是個未修正的已知錯誤

### 學習路徑(涵蓋所有 P0 與 P1，依 dependency 排序)

1. **Hooks 正確機制**(schema + exit code + JSON stdout channel)—— 起點：獨立、確定性最強，且現有筆記有錯必須先破除
2. **Skills 完整機制**(frontmatter + progressive disclosure + invocation 判斷)—— 承接 `04-rules.md` 已有的 guidance 機率性 vs hook 確定性對比
3. **Subagent/Task 機制**(冷啟動 + worktree isolation + foreground/background)—— 需要先理解 skill 的「按需載入」，才能理解 subagent 的「零記憶」是同一個「context 邊界」問題的另一種表現
4. **Permissions 完整五層 precedence**—— 在 hooks/skills/subagent 都學過後，理解它們各自被什麼權限層管控
5. **MCP 端到端**—— 把前面工具串接到外部世界；是這次 deliverable 收斂成「可重用配置」後的下一步延伸
6. **Sandboxing 機制**—— 進一步的安全邊界，晚於 MCP 是因為 MCP 本身就是需要 sandbox 思考的信任邊界案例
7. **Plugins 完整機制**—— 打包發布，依賴前面全部機制先各自學會才有東西可打包
8. **Orchestration 層**(worktree 機制、fork/subtask/branch、background/loop/batch 失效模式)—— 多 agent 協作，在單一 subagent 機制穩固後才有意義
