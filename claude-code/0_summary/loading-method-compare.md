---
title: Claude Code — 六種 loading method 對照（CLAUDE.md / Rules / Memory / Skill / Hook / Plugin）
aliases: [loading method, 載入機制對照]
tags: [claude-code, context, claude-md, skills, hooks, plugins]
created: 2026-08-12
related:
  - "[[01-loading-mode]]"
  - "[[00b-loading-method]]"
  - "[[01-plugin-essentials]]"
  - "[[05-context-cost]]"
---

# Claude Code — 六種 loading method 對照

> [!summary] TL;DR
> - CLAUDE.md、Rules、Memory、Skill 都是 **guidance**，會進 context；Hook 是 **enforcement**，config 本身不進 context（只有輸出會進）；Plugin 是 **packaging**，載入規則依各 component 而定。
> - token 成本：CLAUDE.md 全程常駐最貴；Skill 只常駐 metadata，body 按需；Hook config 成本為 0。
> - CLAUDE.md / Rules / Skill 會沿目錄 walk-up 疊加；**Hook 完全不 walk-up**，在子目錄啟動時 parent 的 project hooks 根本不載入。
> - compaction 後：project-root CLAUDE.md 重新注入；nested CLAUDE.md 和 path-scoped rule 要再讀到對應檔案才回；skill body 有 budget（每個 ≤5k、總 ≤25k tokens），超過丟最舊的。

---
## 1. 主表：loading method（六種機制）

| 維度 | CLAUDE.md | Rules (unscoped = global) | Memory（auto） | Skill | Hook | Plugin |
|---|---|---|---|---|---|---|
| **load 什麼**(總量) | Markdown 全文 | `.claude/rules/*.md`<br>- 遞迴（掃 sub-folder）<br>- 分 unscoped 與 `paths` scoped 兩類 | `MEMORY.md` index + 各 topic 檔案 | ①`name`+`desc` ②body ③reference | JSON config(event→handler) | manifest + 底下 components |
| **初始 load 什麼**(啟動當下) | 固定位置 + walk-up 命中的**全文** | 無 `paths` 的 rule 全文（等同 `.claude/CLAUDE.md` 優先權）；有 `paths` 的不載 | **僅** `MEMORY.md` 前 200 行或前 25KB（先到先算）；topic 檔案不載 | **僅** layer① → system-reminder | **整份** config → dispatcher | manifest + 各 component eager 部分 |
| **什麼時候 load** | 啟動 eager；cwd 底下子目錄 lazy | unscoped 啟動 eager；path-scoped 讀到 match glob 才 lazy | 啟動 eager（僅 index）；topic 檔案 Claude 按需自己讀 | ①啟動 ②trigger ③指令引導 | 啟動 eager；**設定變更時熱重載** | install 時 + 啟動 + 各 component |
| **load 去哪** | context | context | context（對話起始） | context | config 本身**不進 context**（dispatcher）；但 hook **輸出**會進 | 分派到各自目的地 |
| **誰決定 load** | runtime 自動 | runtime 自動（glob 決定 path-scoped 何時進） | runtime 載入 index；**內容由 Claude 自己寫**，topic 由 Claude 決定何時讀 | ①自動 ②③模型 | dispatcher，deterministic | user 安裝；component 依各自規則 |
| **token 成本** | 全程常駐，最貴 | unscoped 常駐；path-scoped 觸發才花 | index 常駐（有上限）；topic 按需 | metadata 常駐、body 按需 | config **0**；hook stdout / deny reason 有成本 | 視 component 而定 |
| **walk-up** | ✅ 走到根目錄<br>✅ root + 各層全 concat | ⚠️ `~/.claude/rules/` → project rules 是 **scope 疊加**；目錄 walk-up 行為以 `/context` 為準 | ❌ 目錄由 git repo 決定，所有 worktree / 子目錄共用同一個 | ✅ 啟動目錄往上到 repo root 每層 `.claude/skills/` | ❌ **完全不 walk-up**（見 <u>Section 2</u>） |（依 component） |
| **巢狀目錄合併**(父+子，同 project) | **concat 疊加**<br>每層都讀，子目錄 lazy | **concat 疊加**，非 override；nested `.claude/rules/` 屬 on-demand 載入 | ❌ 無此概念（單一 project memory 目錄） | **union 併清單**<br>父子都併入，nested lazy，同名→qualified variant | ❌ 不合併也不 override：**parent 的根本不載入** | 依 component（skill union / hook shadow…） |
| **子目錄 lazy** | ✅ | ✅（path-scoped = glob 版；nested rules dir = 目錄版） | ❌ | ✅ | ❌ |（依 component） |
| **live reload** | 一般 snapshot | 一般 snapshot | Claude session 中即時讀寫；啟動注入的 index 是 snapshot | `SKILL.md` 改動免重啟 | ✅ **免重啟**，並觸發 `ConfigChange` hook | skill 即時；其餘 `/reload-plugins`（待查） |
| **compaction 後** | ✅ 重新注入（**僅 project-root**）；nested CLAUDE.md ❌ | unscoped ✅；path-scoped ⚠️ 要再讀到 match 檔才回 | ⚠️ 未在官方 compaction 清單中明列，待驗 | metadata 通常回；body 有 budget | ➖ 無關（config 不在 context） | 依 component |
| **多層 merge**(跨 scope) | concatenate（root→cwd 順序）；`claudeMdExcludes` 可排除 | user rules 先載、project rules 優先權較高；一樣是 concat | 累積式（Claude 續寫） | **enterprise > personal > project**；任一層蓋掉同名 bundled skill；plugin skill 有 namespace 不衝突 | **additive**：array concat + dedup，平行執行，決策取最嚴格 | 各 component 自己的規則 |
| **誰寫的** | 你 | 你 | **Claude** | 你 / plugin 作者 | 你 | plugin 作者 |
| **本質** | guidance | guidance（path-scoped 版） | guidance（self-authored） | guidance（結構化 prompt） | **enforcement**（只能收緊，不能放寬） | packaging |

---
## 2. Hook 的 scope 模型（跟其他五種不同軸）

Hooks 不做目錄 walk-up，它跟著 **settings 的固定 scope**：

| Scope | 位置 |
|---|---|
| Managed | `managed-settings.json` / MDM plist / registry |
| User | `~/.claude/settings.json` |
| Project | repo 的 `.claude/settings.json`，**從 session 執行的目錄讀** |
| Local | `.claude/settings.local.json`，v2.1.211 起在 **git repo root**（經 worktree 解析），涵蓋任何子目錄啟動的 session |

**實測**（2026-12-24，Claude Code 2.1.332，見 [06-only-subfolder.md](../3_hooks/06-only-subfolder.md)）：
- 有 `parent/.claude/settings.json` 和 `parent/sub/.claude/settings.json` 兩份
- 在 `sub/` 啟動 → 只有 `sub` 那份算 project scope
- parent 的 hooks 不存在

> [!warning] 這跟 CLAUDE.md / rules / skills 的 walk-up 直覺相反，是最容易踩的坑。

---
## 3. Context window 的位置

| 東西 | 落在 context 的哪裡 | compaction 後 |
|---|---|---|
| **CC 自身指令 + tool definitions** | system prompt(frozen prefix) | ✅ 不動——prefix 凍結,永遠 cache-hit |
| **CLAUDE.md(project-root)** | system prompt **之後的第一則 user message**(project context) | ✅ 啟動時從 disk 讀入,compaction 後重新注入 |
| **CLAUDE.md(nested / path-scoped)** | 同上,但只在讀到該目錄檔案時才進 | ⚠️ 不自動回;下次讀到該目錄檔案才 lazy 重載 |
| **available skills list(metadata)** | first user message / 之後每個 tool result 的 `<system-reminder>` | ⚠️ 通常會重新注入(反而常**過度**重發);project-level skill 有消失成 "Unknown skill" 的 bug |
| **invoked skill body(layer②)** | 觸發時 append 到 user message | ⚠️ 會重新附上但有 budget:每 skill ≤5k、總 ≤25k tokens,超過丟**最舊**,過大則截斷、**保留開頭** |
| **rules / memories / deferred tools** | 同樣在 first user message | ✅ 從 disk 重新注入(path-scoped rule 同 nested CLAUDE.md,lazy 才回) |
| **Hook** | **不進 context**(runtime dispatcher) | ➖ 無關——根本不在 context,compaction 碰不到 |

> [!tip] 三個從上表推出的操作結論
> 1. **關鍵步驟放 SKILL.md 頂部**——截斷保留開頭,放底部的流程 compaction 後最先丟。
> 2. **長 session invoke 多個 skill 時舊的會被整個丟**——要保完整內容,compaction 後顯式 `/skill-name` re-invoke。
> 3. **要「一定發生」用 hook 不用 skill**——compaction 侵蝕 skill,但碰不到不在 context 的 hook。
