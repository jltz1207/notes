---
title: Claude Code 知識缺口分析
aliases: [Claude Code gap analysis]
tags: [claude-code, gap-analysis]
created: 2026-08-06
related: ["[[plan]]"]
---

# Claude Code 知識缺口分析

> 分析日期:2026-08-06
>
> **歷史快照**:本篇路徑是資料夾重新編號前的舊路徑(例如 `hooks/`、`claude-md/`、`slash-cmd/cmd.md`),不再更新。現行路徑見 [README.md](README.md),後續缺口見 [plan.md](plan.md)。
> VAULT_PATH: `/claude-code`
> GOAL:能在任何新任務前正確選出該用哪個機制(subagent / agent team / workflow / skill / hook / plugin / CLAUDE.md / MCP),講得出為什麼,並預估 context 成本與失效模式。
> ACTIVE_DELIVERABLE:用 Claude Code 完成 AsistAi 的下一個實質改動(retrieval pipeline 重構),過程中把設定收斂成:CLAUDE.md + 至少 2 個 skill + 1 個 hook + 1 個自訂 subagent。
> 拆解軸:**決策/選用判準軸**(以「情境觸發什麼需求」為節點,而非逐機制列舉)——理由見步驟 B。

---
## 步驟 A — 筆記庫盤點

| 檔案 | 行數 | 實際涵蓋概念 | 深度 | Outbound 問題 |
|---|---|---|---|---|
| `README.md` | 25 | 頂層索引,列出 concepts/workflows | 索引 | **2 個死連結**:L13 `slash-cmd/concept.md`(實為 `cmd.md`);L17 `claude-md-as-system-prompt/concept.md`(資料夾已不存在)。**完全未索引 `claude-md/` 系列**(全庫最完整內容反而不可見) |
| `CLAUDE.md` | 48 | 給 Claude 的 repo 工作指令 | meta | 自身仍描述已刪除的 `claude-md-as-system-prompt/concept.md`(L26-27) |
| `claude-code-progress.md` | 380 | 過去一次自我審計 transcript:hooks JSON 輸出通道、permissions 完整 precedence、subagent 零記憶、MCP 信任邊界、compaction 觸發點 | MENTIONED_ONLY(內容紮實但未進正式筆記) | — |
| `claude-md/00-basic.md` | 59 | 三層診斷框架、兩套 memory 對照、機制階梯 | SHALLOW(是地圖,非內容;缺失效模式/真實觀察) | — |
| `claude-md/01-loading-mode.md` | 248 | Eager/Lazy、Ordering、soft-weighting 陷阱、**內嵌真實 `/context` 截圖** | **SOLID** | Prereq 死連結(`00-mental-model.md` 應為 `00-basic.md`) |
| `claude-md/02-scopes-and-locations.md` | 171 | 四 scope 選擇判準、`/init`、worktree 陷阱 | 近 SOLID | Prereq 死連結(`01-resolution-walk.md` 應為 `01-loading-mode.md`) |
| `claude-md/03-imports.md` | 138 | `@path` imports、context 成本論證、external-import 對話框陷阱 | 近 SOLID | — |
| `claude-md/04-rules.md` | 220 | path-scoped rules、決策表、glob 語法版本敏感陷阱 | 近 SOLID | — |
| `claude-md/04b-rules-symlink.md` | 62 | symlink 共用、團隊協作靜默斷裂陷阱 | SHALLOW-近SOLID | — |
| `claude-md/05-auto-memory.md` | 233 | Auto memory 全機制、**內嵌真實截圖** | **SOLID** | Prereq 死連結(同上) |
| `claude-md/06-when-to-load.md` | 95 | 何時載入總表、規劃 vs 執行細節分界(AsistAi 例) | 近 SOLID | — |
| `claude-md/06b-compaction.md` | 50 | Compaction 存活表、經典 bug | 近 SOLID | — |
| `claude-md/07-enforcement.md` | 134 | Guidance vs Enforcement,全庫最強的選用判準篇 | 近 SOLID | Prereq 死連結(同上) |
| `claude-md/08-debugging-playbook.md` | 132 | 除錯手冊,症狀→成因表 | 近 SOLID | — |
| `claude-md/summary/summary.md` | 34 | 2 層 precedence 速查圖 | SOLID(依賴讀過 00-07) | — |
| `hooks/concept.md` | 134 | Hooks 機制,**已知含造假**:`if`/`match` 語法虛構(L13-14)、`$CLAUDE_TOOL_FILE_PATH` 虛構(L32)、exit code 1 語意錯誤(L56-57);無 JSON stdout 通道 | SHALLOW + **WRONG** | 錯誤從未同步進 `claude-md/` 系列 |
| `permissions/concept.md` | 98 | 評估邏輯、三模式扎實;precedence tree 截斷於第 2 項 | SHALLOW(截斷) | — |
| `plugins/concept.md` | 27 | 只寫到可包含內容 + user-level 路徑就截斷 | **STUB** | — |
| `session-and-context-storage/concept.md` | 52 | 儲存位置、context 非持久性、resume | SHALLOW(被 `06b` 取代但較舊不精確) | — |
| `skills/concept.md` | 11 | 一句定義即截斷 | **STUB** | — |
| `slash-cmd/cmd.md` | 106 | 指令參考表,每指令附「選用判準」欄 | SOLID(限指令選用範疇) | — |
| `tools/concept.md` | 51 | 工具分類列舉,無選用判準/失效模式 | SHALLOW | — |
| `workflows/long-session-best-practices.md` | 58 | Branch isolation、PreCompact hook、TodoWrite | SHALLOW,**含錯誤**:L8 worktree 定義完全錯誤(未修正) | — |
| `workflows/plan-mode-prompting.md` | 38 | Plan Mode 重要性 + 1 個範例 prompt | SHALLOW,含未查證的 "80%" 統計 | — |
| `workflows/prompt-engineering-fundamentals.md` | 89 | Build Cycle、prompt 結構公式、worked example | SOLID(屬「寫 prompt」軸,非「選機制」軸) | — |
| `workflows/study-plan.md` | 94 | 7 模組課程大綱 | SHALLOW(僅目錄,MCP/subagent/plugin 模組無內容) | — |

**跨檔案一致性問題**:`hooks/concept.md` 的錯誤內容從未被 `claude-md/` 系列(只涵蓋 CLAUDE.md/memory,不涵蓋 hooks 本身)取代或修正;4 個 `claude-md/*.md` 的 Prereq 欄位指向不存在的舊檔名,顯示這系列曾經改過檔名但索引未同步。

---
## 步驟 B — 拆解軸

**候選 1(機制軸)vs 候選 2(決策判準軸)**:候選 1 逐機制列舉,確保機制內部機制細節不遺漏;候選 2 以觸發情境為節點,直接對應「給定任務選機制」的判斷力,但需刻意逼出每個節點底下的機制細節才不流於表面。

**採用候選 2**——已與你確認。以下是完整概念圖譜(11 個決策節點,含跨切面的 context 生命週期)。

---
## 步驟 B(續)— 完整概念圖譜(決策判準軸)

### 節點 1:需要確定性保證(模型判斷力繞不過去)→ Hooks / Permissions
1.1 PreToolUse hook + exit code 2 阻擋機制
1.2 PreToolUse hook + JSON stdout `permissionDecision: allow/deny/ask`(比 exit code 更細緻的決策通道)
1.3 PostToolUse/Stop/SubagentStop 不可阻擋、只能事後回饋(`additionalContext`)的限制
1.4 `permissions.deny` glob 語法與繞過陷阱(前綴匹配 vs 語意等價的其他寫法)
1.5 `permissions.deny` vs hooks 的分工邊界(「這個 tool call 准不准」vs「這個時間點必須跑什麼」)
1.6 exit 0/1/2 + JSON channel 在不同 event 下的語意差異矩陣
1.7 `SessionStart` 的 `reloadSkills: true` 特例
1.8 Managed settings(`permissions.deny`/`sandbox.enabled`/`env`/`forceLoginMethod`)vs Managed CLAUDE.md 的控制 vs 提醒分工
1.9 Sandbox 隔離與 `--dangerously-skip-permissions` 的風險邊界

---
### 節點 2:每個 session 都成立且短 → CLAUDE.md(root)/ Managed policy
2.1 四 scope 選擇判準(還有誰需要這條規則)
2.2 CLAUDE.md 是 user-message-level context,非 system prompt——機率性遵守本質
2.3 `--append-system-prompt` 作為唯一能把指令放進真正 system prompt 層級的手段
2.4 Walk-up eager loading(root→cwd 主幹,不橫移旁支)
2.5 Concatenation 順序與 soft weighting(非 override,矛盾=任意選擇非勝負)
2.6 200 行門檻與 `/doctor` 精簡邏輯(能被 codebase 推導的不該留)

---
### 節點 3:每個 session 都成立但長/多主題,或需跨 worktree/repo 共用 → `.claude/rules/*.md`(無 paths)+ symlink
3.1 無 paths rule 與 CLAUDE.md 等價本質(只整理,不省 context)
3.2 imports vs rules 資料夾的適用時機差異
3.3 symlink 共用(單檔/整包)、循環偵測、團隊協作靜默斷裂陷阱
3.4 `claudeMdExcludes` 在 monorepo 排除不相關檔案

---
### 節點 4:只在「相關檔案被讀到」時才需要成立的執行細節 → Path-scoped rules
4.1 `paths` frontmatter 觸發時機(file read 觸發,非 tool use、非規劃階段)——規劃期架構約束仍須放 CLAUDE.md 的分界
4.2 Glob 語法陷阱:brace expansion 預算(1,000 pattern / 4MiB)、`[` bracket expression 誤判、版本敏感行為
4.3 Compaction 對 nested CLAUDE.md / path rule 的不對稱影響(root 存活,nested 需重新觸發)

---
### 節點 5:偶爾使用的多步驟已知流程 → Skills
5.1 `SKILL.md` frontmatter 完整欄位(`name`/`description`/`allowed-tools`/`argument-hint`/`arguments`/`disable-model-invocation`)
5.2 explicit `/name` vs description-based auto-invocation 的判斷機制
5.3 Progressive disclosure(只有 description 常駐,body 按需載入)——這是 skill 存在的 context 預算理由
5.4 Personal(`~/.claude/skills/`)vs project(`.claude/skills/`)scope
5.5 Skill 可攜帶的 bundled scripts/resources,與純 prompt template 的差異
5.6 `$ARGUMENTS`/`$N`/具名 `arguments:` 三種傳參模式與 shell-style quoting
5.7 Plan Mode 下 skill 是否繼承唯讀限制

---
### 節點 6:需要平行/隔離/大量機械化的工作 → Subagents / Worktrees / 批次委派
6.1 Subagent 啟動時零繼承對話記憶,只吃 prompt 裡給的內容
6.2 Foreground(`/subtask`)vs background(`/fork`/`/background`)執行模式差異
6.3 `/batch` 機制細節(拆 5-30 單位、各自 worktree、各自實作+測試+開 PR)
6.4 Git worktree 本體與 `CLAUDE.local.md` 不會跟著 checkout 的陷阱
6.5 自訂 subagent 定義:`.claude/agents/*.md` frontmatter(model 覆寫、tool 限制、獨立 `memory` 欄位)
6.6 Fork 的特例:唯一會繼承 parent conversation + system prompt 的委派模式
6.7 何時委派划不來:cold-start/context 重建成本 > 自己做的成本
6.8 常見失效模式(endless correction loop / phantom file path / shared module breakage)的早期辨識法

---
### 節點 7:需要外部系統/服務存取 → MCP
7.1 Transport 類型(stdio vs SSE/HTTP)與各自適用場景
7.2 Server 定義存放位置(`.mcp.json` vs settings tree),CLI/IDE/Desktop 共用同一份設定
7.3 `mcp__<server>__<tool>` 權限命名空間(server 級 vs tool 級允許)
7.4 信任邊界本質:MCP server 是被授權執行任意程式碼的第三方,是安全決策不是配置步驟
7.5 斷線處理:`/mcp reconnect <server>`

---
### 節點 8:需要跨團隊/跨機器分發、版本化 → Plugins
8.1 Plugin 可打包的六種組件(skills/subagents/slash commands/hooks/output styles/MCP server defs)
8.2 `plugin.json` manifest 格式
8.3 Marketplace 註冊/發現流程(`/plugin marketplace add`,`/plugin install foo@marketplace`)
8.4 版本 pin、啟用/停用生命週期
8.5 User-level(`~/.claude/plugins/`)vs project-level 安裝範圍
8.6 Skill 需要 Plugin 包裝才能分發給團隊、但單人使用不需要——這條邊界的結構性原因

---
### 節點 9:需要記住「非規則性質」的跨 session 觀察/踩坑心得 → Auto memory
9.1 與 CLAUDE.md 的本質分工(誰寫的、何時寫入)
9.2 `MEMORY.md` 索引層(200行/25KB)+ topic file 細節層,載入時機完全不同
9.3 錯誤/過期 memory 比沒有更糟;`modified` 時間戳保鮮期標記機制
9.4 Subagent 不繼承主對話 auto memory(fork 例外),可透過 `memory` 欄位擁有獨立目錄
9.5 開關粒度(互動式 toggle / per-project / 環境變數 / 改路徑)

---
### 節點 10:任務大到「錯誤方向代價很高」→ Plan Mode 與 Build Cycle 紀律
10.1 Plan Mode 工具白名單本質(唯讀工具集,而非單純「先問過你」的 UI 慣例)
10.2 計畫產出不落盤,除非手動存成 PRD.md
10.3 Build Cycle 六步驟與 feature-by-feature 拆解的關係
10.4 Plan Mode vs「寫緊的 CLAUDE.md + Auto-Accept Edits」的實質差異——兩者防的是不同種類的錯誤

---
### 節點 11(跨切面):Context 生命週期管理
11.1 Launch-time eager / on-demand lazy / 永不自動載入 三表
11.2 Compaction 觸發點(~92% window)、`/compact [instructions]` 可操縱保留內容
11.3 `/context` vs `/memory` 的本質差異(actual loaded vs potentially loadable)
11.4 Prompt cache 失效的觸發條件(哪些操作會重建 system prompt、哪些像 `/cd` 一樣保留 cache)
11.5 `--add-dir` 與 `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD` 的範圍差異

---
## 步驟 C — 比對

| 節點.項 | 概念 | 狀態 | 缺什麼 / 依據 |
|---|---|---|---|
| 1.1 | PreToolUse exit 2 阻擋 | COVERED_SHALLOW | `hooks/concept.md` 有但同檔含造假,可信度已被污染 |
| 1.2 | JSON stdout `permissionDecision` | **MISSING** | 全庫無;`claude-code-progress.md` 曾指出缺失,至今未補 |
| 1.3 | PostToolUse 不可阻擋限制 | MENTIONED_ONLY | `hooks/concept.md` 描述籠統,未解釋為何不能 block |
| 1.4 | deny glob 繞過陷阱 | **MISSING** | `permissions/concept.md` 只給基本語法 |
| 1.5 | deny vs hook 分工 | **COVERED_SOLID** | `claude-md/07-enforcement.md` |
| 1.6 | exit/JSON 語意矩陣 | COVERED_SHALLOW/WRONG | `hooks/concept.md` L56-57 exit 1 語意錯誤 |
| 1.7 | `reloadSkills: true` | MENTIONED_ONLY | `hooks/concept.md:72` 一句帶過 |
| 1.8 | Managed settings vs CLAUDE.md 分工 | **COVERED_SOLID** | `claude-md/07-enforcement.md` |
| 1.9 | Sandbox / `--dangerously-skip-permissions` | COVERED_SHALLOW | `permissions/concept.md:75` 一句帶過 |
| 2.1–2.6 | CLAUDE.md root 全套 | **COVERED_SOLID** | `claude-md/01, 02, 07, 08` |
| 3.1–3.4 | rules 資料夾/symlink 全套 | **COVERED_SOLID** | `claude-md/02, 03, 04, 04b` |
| 4.1–4.3 | path-scoped rules 全套 | **COVERED_SOLID** | `claude-md/04, 06, 06b` |
| 5.1 | SKILL.md frontmatter | **MISSING** | `skills/concept.md` 11 行即截斷 |
| 5.2 | auto-invocation 判斷機制 | MENTIONED_ONLY | `slash-cmd/cmd.md:99` 提到 flag,未解釋判斷邏輯 |
| 5.3 | progressive disclosure | **MISSING** | 全庫無此概念,即使是 skill 存在的核心理由 |
| 5.4 | personal vs project scope | **MISSING** | — |
| 5.5 | bundled scripts/resources | **MISSING** | — |
| 5.6 | 傳參模式 | **COVERED_SOLID** | `slash-cmd/cmd.md`「Your own skills」表 |
| 5.7 | Plan Mode 下 skill 限制 | **MISSING** | — |
| 6.1 | subagent 零記憶 | **MISSING**(正式筆記) | `tools/concept.md` 甚至只講「繼承權限」,遺漏更重要的零記憶事實,屬誤導性遺漏 |
| 6.2 | foreground vs background | MENTIONED_ONLY | `slash-cmd/cmd.md` 列出指令但無概念框架 |
| 6.3 | `/batch` 機制 | COVERED_SHALLOW | `slash-cmd/cmd.md` 一行帶過 |
| 6.4 | worktree 本體+陷阱 | **COVERED_SOLID**(但有矛盾) | `claude-md/02` 正確;`workflows/long-session-best-practices.md:8` 定義錯誤,未修正 |
| 6.5 | 自訂 subagent frontmatter | **MISSING** | 全庫無 `.claude/agents/*.md` 相關內容 |
| 6.6 | fork 繼承特例 | MENTIONED_ONLY | `claude-md/05-auto-memory.md:183` 一句帶過 |
| 6.7 | 委派划算與否 | **MISSING** | — |
| 6.8 | 失效模式辨識 | MENTIONED_ONLY | `workflows/study-plan.md:78` 只點名詞彙 |
| 7.1–7.5 | MCP 全套 | **MISSING**(近乎全部) | `tools/concept.md:47` 一句、`study-plan.md` 模組 5 僅大綱 |
| 8.1 | plugin 六組件 | COVERED_SHALLOW | `plugins/concept.md` 有列舉但未展開 |
| 8.2 | manifest 格式 | **MISSING** | 檔案截斷 |
| 8.3 | marketplace 流程 | MENTIONED_ONLY | `slash-cmd/cmd.md` 有指令,概念面未展開 |
| 8.4 | 版本/生命週期 | **MISSING** | 截斷 |
| 8.5 | scope | MENTIONED_ONLY | 只講到 user-level 就截斷 |
| 8.6 | skill 需 plugin 包裝的原因 | **MISSING** | — |
| 9.1–9.5 | Auto memory 全套 | **COVERED_SOLID** | `claude-md/05-auto-memory.md`,全庫最紮實主題之一 |
| 10.1 | Plan Mode 工具白名單本質 | COVERED_SHALLOW | `permissions/concept.md` 有列白名單,無「機制而非UI慣例」框架 |
| 10.2 | 計畫不落盤 | COVERED_SHALLOW | `workflows/plan-mode-prompting.md:9` 提及但未連結 context volatility 論述 |
| 10.3 | Build Cycle | **COVERED_SOLID** | `workflows/prompt-engineering-fundamentals.md` |
| 10.4 | Plan Mode vs 緊 CLAUDE.md 差異 | **MISSING** | `claude-code-progress.md` 自己出過這題(Q6)但筆記從未回答 |
| 11.1 | 三表(launch/on-demand/never) | **COVERED_SOLID** | `claude-md/06-when-to-load.md` |
| 11.2 | compaction 觸發點數字 | COVERED_SHALLOW | `06b-compaction.md` 講行為,無 ~92% 閾值數字 |
| 11.3 | `/context` vs `/memory` | **COVERED_SOLID** | `claude-md/08-debugging-playbook.md` |
| 11.4 | prompt cache 失效觸發條件 | **MISSING** | GOAL 明確要求的「context 成本」核心項,全庫僅 `slash-cmd/cmd.md` 一句提及 `/cd` 保留 cache |
| 11.5 | `--add-dir` 範圍差異 | **COVERED_SOLID** | `claude-md/01-loading-mode.md` |

---
## 步驟 D — 優先序

### P0(現正阻塞 ACTIVE_DELIVERABLE)

| 項目 | 前置 | 理由 |
|---|---|---|
| 1.1 修正 + 1.2 JSON stdout channel | 無 | ACTIVE_DELIVERABLE 需要寫 1 個真實 hook;現有筆記唯一的 schema 版本已知造假,直接照抄會靜默失效 |
| 6.1 subagent 零記憶心智模型 | 無 | 寫自訂 subagent 前必須理解它只吃 prompt 裡給的內容,否則寫出的 subagent 會假設它知道對話上下文 |
| 6.5 自訂 subagent frontmatter | 6.1 | ACTIVE_DELIVERABLE 明確要求 1 個自訂 subagent,這是全庫最大的洞——完全 MISSING |
| 5.1 SKILL.md frontmatter | 無 | ACTIVE_DELIVERABLE 要求至少 2 個 skill,連 frontmatter 欄位都還是 STUB |
| 5.2 auto-invocation 判斷機制 | 5.1 | 沒搞懂這個,兩個 skill 可能永遠不會被自動叫到,或叫錯時機 |
| 5.3 progressive disclosure | 5.1 | 這是決定「這條規則該放 CLAUDE.md 還是 skill」的關鍵依據,GOAL 明確要求的判斷力核心 |
| 11.4 prompt cache 失效觸發條件 | 無 | GOAL 明確要求估算 context 成本;retrieval pipeline 重構會頻繁加規則/加 hook,不知道什麼操作會炸 cache,等於盲估成本 |

---
### P1(三個月內需要)

| 項目 | 前置 | 理由 |
|---|---|---|
| 6.7 委派划算與否、6.8 失效模式辨識 | 6.1 | retrieval pipeline 重構屬中大型工作,大機率會用 subagent 平行處理,需要判斷力避免燒 turn |
| 6.2 foreground vs background、6.4 修正 worktree 定義 | 6.1 | 同上,且 `long-session-best-practices.md:8` 現有的錯誤定義會誤導判斷 |
| 7.1–7.4 MCP transport/信任邊界 | 無 | CURRENT_CONTEXT 已用過 MCP,但信任邊界與 transport 選型仍是黑盒;retrieval pipeline 若接新外部服務(如向量DB管理API)會直接用到 |
| 8.1–8.6 Plugins 全套 | 5.1(skill 先懂) | ACTIVE_DELIVERABLE 的終態是「收斂成可重用的 project-level 配置」,一旦要跨 AsistAi 其他 repo 分發,就是 plugin 的場景 |
| 1.4 deny 繞過陷阱 | 1.1 | hook 寫完後,若同時要用 permissions.deny 補防護,需要知道繞過模式避免假安全感 |

---
### P2(值得知道)

| 項目 | 前置 | 理由 |
|---|---|---|
| 1.6 exit/JSON 語意矩陣細節、1.7 reloadSkills、1.9 sandbox | 1.1 | 進階細節,非當前任務必需 |
| 10.4 Plan Mode vs 緊 CLAUDE.md 差異 | 07 已讀 | 屬於方法論思辨,不阻塞任何具體產出 |
| 11.2 compaction ~92% 閾值數字 | 06b 已讀 | 知道行為即可,精確數字屬錦上添花 |
| 8.2 plugin manifest 格式細節 | 8.1 | 只有真的要發布 plugin 時才需要 |

---
## 學習路徑(P0 → P1,依 dependency 排序)

1. **Hooks 正確 schema + JSON stdout channel**(1.1 修正 + 1.2)—— 用 `/hooks` 在真實 session 驗證,別再信任 `hooks/concept.md` 現有版本
2. **Subagent 零繼承記憶心智模型**(6.1)—— 手動 spawn 一個 subagent、問它只有 parent conversation 才知道的事,親眼看它答不出來
3. **自訂 subagent frontmatter**(6.5)—— 基於步驟 2 的理解,寫出 ACTIVE_DELIVERABLE 要求的那個 subagent
4. **SKILL.md frontmatter 全欄位**(5.1)
5. **Auto-invocation 判斷機制**(5.2)
6. **Progressive disclosure 的 context 預算意義**(5.3)—— 完成「這條規則該放哪裡」判斷迴路,寫出 ACTIVE_DELIVERABLE 要求的 2 個 skill
7. **Prompt cache 失效觸發條件**(11.4)—— 在整套 CLAUDE.md + skills + hook + subagent 配置定稿前驗證,避免組合出一個會頻繁炸 cache 的配置
8. **(P1)Subagent 委派失效模式辨識**(6.7, 6.8)+ **修正 worktree 錯誤定義**(6.4)—— 實際用 subagent 處理 retrieval pipeline 子任務時邊做邊練
9. **(P1)MCP 信任邊界與 transport**(7.1–7.4)—— retrieval pipeline 若需要接新外部服務時補齊
10. **(P1)Plugins 全機制**(8.1–8.6)—— 待 CLAUDE.md+skills+hook+subagent 這套配置穩定、值得跨 repo 重用時

---
## 附註:發現的筆記庫問題(非缺口,但影響可信度)

- `hooks/concept.md` 含已知造假(`if`/`match` 語法、`$CLAUDE_TOOL_FILE_PATH`、exit code 1 語意),且從未被 `claude-md/` 系列取代或修正,是目前唯一可能被誤用的筆記。
- `workflows/long-session-best-practices.md:8` 的 worktree 定義錯誤,與 `claude-md/02-scopes-and-locations.md` 的正確定義並存於同一庫。
- 4 個 `claude-md/*.md` 的 Prereq 欄位指向不存在的舊檔名(`00-mental-model.md`、`01-resolution-walk.md`)。
- 頂層 `README.md` 有 2 個死連結,且完全未索引 `claude-md/` 系列。
- `01-loading-mode.md` 與 `05-auto-memory.md` 內嵌 base64 圖片,與 notes 專案根層 `CLAUDE.md` 訂定的「圖片應放 sibling `images/` 資料夾、以相對路徑引用,不內嵌 base64」慣例不一致。
