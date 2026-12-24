# Progress:P0/P1/P2 筆記生成進度

> 依 `gap-analysis.md` 的 P0/P1/P2 清單與 `note-design-spec.md` 的 Part B 規劃,逐批生成筆記的進度追蹤。
> 最後更新:2026-08-10(P2 全數完成)
>
> **2026-09-29 更新**:資料夾已重新編號(`hooks/` → `3_hooks/`、`skills/` → `4_skills/`、`plugins/` → `5_plugins/`、`context-and-cost/` → `2_context-and-cost/`,其餘資料夾內檔名加上 `N_` 前綴),下方路徑已改成新路徑。`plugins/plugin-anatomy.md` 已刪除,內容由 `5_plugins/` 系列取代;表格與段落裡提到它的地方保留原名作為歷史紀錄。

---
## P0(共 7 個概念、8 篇筆記)—— **8/8 完成**

| 概念(gap-analysis 編號) | 檔案 | 狀態 |
|---|---|---|
| 1.1 hook schema 修正 | `3_hooks/01-hook-config-schema.md` | ✅ draft |
| 1.2 JSON stdout channel | `3_hooks/02-exit-code-vs-json-decision-channel.md` | ✅ draft |
| 6.1 subagent 零記憶心智模型 | `subagents/00-context-isolation.md` | ✅ draft |
| 6.5 自訂 subagent frontmatter | `subagents/01-custom-agent-frontmatter.md` | ✅ draft |
| 5.1 SKILL.md frontmatter | `4_skills/01-skill-md-frontmatter.md` | ✅ draft |
| 5.2 auto-invocation 判斷機制 | `4_skills/02-auto-invocation.md` | ✅ draft |
| 5.3 progressive disclosure | `decisions/02-skill-vs-claude-md.md` | ✅ draft |
| 11.4 prompt cache 失效條件 | `2_context-and-cost/00-prompt-cache-invalidation.md` | ✅ draft |

**P0 已全數生成完畢。** 全部 8 篇 `status: draft`——結構、定義、判準、References 已寫完,對照真實 session 驗證後才可手動改 `status: verified`。

---
## P1(共 11 個概念、11 篇筆記)—— **11/11 完成**

| 概念 | 檔案 | 狀態 |
|---|---|---|
| 6.7 委派划算與否 | `decisions/04-subagent-vs-solo.md` | ✅ draft |
| 6.8 失效模式辨識 | `pitfalls/01-subagent-correction-loop.md` | ✅ draft |
| 6.2 foreground vs background | `subagents/02-foreground-vs-background.md` | ✅ draft |
| 6.4 修正 worktree 定義 | `pitfalls/02-worktree-definition-corrected.md` | ✅ draft |
| 7.1+7.2 MCP transport/設定位置 | `mcp/00-transport-and-config-location.md` | ✅ draft |
| 7.3 MCP 權限命名空間 | `mcp/01-permission-namespacing.md` | ✅ draft |
| 7.4 MCP 信任邊界 | `decisions/00-mcp-trust-boundary.md` | ✅ draft |
| 1.4 deny 繞過陷阱 | `pitfalls/00-permissions-deny-bypass.md` | ✅ draft |
| 8.1+8.2+8.5 Plugin 結構/manifest/scope | `plugins/plugin-anatomy.md`(已刪除,由 `5_plugins/` 取代) | ✅ draft |
| 8.3+8.4 Marketplace/版本生命週期 | `5_plugins/06-marketplace-and-lifecycle.md`、`5_plugins/03-auto-update.md` | ✅ draft |
| 8.6 skill 需 plugin 包裝的原因 | `decisions/03-skill-vs-plugin-distribution.md` | ✅ draft |

**P1 已全數生成完畢。**

---
## P2(共 6 個概念、6 篇筆記)—— **6/6 完成**

| 概念(gap-analysis 編號) | 檔案 | 狀態 |
|---|---|---|
| 1.6 exit/JSON 語意矩陣(逐 event) | `3_hooks/04-event-decision-matrix.md` | ✅ draft |
| 1.7 SessionStart `reloadSkills` | `3_hooks/03a-session-start-reload-skills.md` | ✅ draft |
| 1.9 Sandbox 隔離與 `--dangerously-skip-permissions` 風險邊界 | `permissions/01-sandbox-and-dangerous-skip.md` | ✅ draft |
| 10.4 Plan Mode vs 緊的 CLAUDE.md | `decisions/01-plan-mode-vs-tight-claude-md.md` | ✅ draft |
| 11.2 Compaction 觸發閾值 | `2_context-and-cost/01-compaction-threshold.md` | ✅ draft |
| 8.2 Plugin manifest 格式細節 | `5_plugins/07-plugin-manifest.md` | ✅ draft |

**P2 已全數生成完畢,且與 P0/P1 不同,這批直接查證了官方文件(`code.claude.com/docs`,2026-08-10 fetch),`checked_against_version` 不是 `null`。** 副作用:查證過程順帶解掉了幾個 P0/P1 遺留的 [VERIFY]——

- `3_hooks/02-exit-code-vs-json-decision-channel.md:22` 的 exit-1 語意 [VERIFY] → 由 `3_hooks/04-event-decision-matrix.md` 用官方文件確認(結論與舊筆記推論有出入,細節見該篇)
- `plugins/plugin-anatomy.md:27` 的 project-level 路徑猜測(`.claude/plugins/`)→ 由 `5_plugins/4_plugin-manifest-schema.md`(現為 `07-plugin-manifest.md`)證實**猜錯**,實際是 scope 對應到不同 settings 檔案的 `enabledPlugins`,程式碼本身另外存在 `~/.claude/plugins/cache`
- gap-analysis 11.2 提問本身預設的「~92% 閾值」前提 → 由 `2_context-and-cost/01-compaction-threshold.md` 證實**不成立**,官方文件沒有這個固定數字
- 額外發現一個之前全庫都沒記載的事實:compaction 後 skill description 索引不會重新注入,只有已呼叫過的 skill body 會

依分工原則,這些發現只記在對應的新 P2 檔案裡,**沒有回頭改動被引用的 P0/P1 檔案本身**(`3_hooks/02-exit-code-vs-json-decision-channel.md`、`plugins/plugin-anatomy.md`)——兩篇之間出現分歧時,以引用官方文件的新檔案為準。

---
## 總計

- 已生成:**25 / 25 篇(P0、P1、P2 全數完成)**——`note-design-spec.md` Part B 規劃的完整清單,加上 gap-analysis 的 P2 清單,均已生成完畢
- 所有筆記 `status` 均為 `draft`,尚無任何一篇進到 `verified`——需要逐篇對照真實 session 驗證後才能升級狀態
- 累積 `[VERIFY]` 標記最密集的主題(依密度排序,P2 加入後重新盤點):`mcp/` 系列(P2 未觸及,vault 原本幾乎空白,推論成分最高,含 vault 內部本身 `/plugin marketplace add` 記載不一致的問題)、`subagents/01-custom-agent-frontmatter.md`(frontmatter 確切欄位名未查證,P2 也未觸及)
- 資料夾產出總覽:`hooks/` +4(P0 2 + P2 2)、`subagents/` +4、`skills/` +2、`mcp/` +2、`plugins/` +3(P1 2 + P2 1)、`decisions/` +6(P1 5 + P2 1)、`pitfalls/` +3、`context-and-cost/` +2(P0 1 + P2 1)、`permissions/` +1(新資料夾,P2)

---
## 下一步

25 篇 draft 已就緒。優先工作轉為:對照 `/hooks`、`/context`、`/plugin list`、`/sandbox` 等指令實測驗證各篇的 [VERIFY] 標記(`mcp/` 系列密度最高,P2 完全沒碰;`subagents/01-custom-agent-frontmatter.md` 次之),並視驗證結果把 `status` 從 `draft` 推進到 `verified`。此外,`hooks/concept.md`(現為 `3_hooks/00-basic.md`)/`skills/concept.md`(現為 `4_skills/00-concept.md`)/`plugins/concept.md`(現為 `5_plugins/00-concept.md`)三份舊筆記是否仍過時,尚未重新檢查。

2026-09-29 已完成:`workflows/00-long-session-best-practices.md:8` 的 worktree 定義已修正;`README.md` 已索引全部資料夾。
