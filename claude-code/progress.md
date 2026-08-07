# Progress:P0/P1 筆記生成進度

> 依 `gap-analysis.md` 的 P0/P1 清單與 `note-design-spec.md` 的 Part B 規劃,逐批生成筆記的進度追蹤。
> 最後更新:2026-08-06(P1 全數完成)

## P0(共 7 個概念、8 篇筆記)—— **8/8 完成**

| 概念(gap-analysis 編號) | 檔案 | 狀態 |
|---|---|---|
| 1.1 hook schema 修正 | `hooks/hook-config-schema.md` | ✅ draft |
| 1.2 JSON stdout channel | `hooks/exit-code-vs-json-decision-channel.md` | ✅ draft |
| 6.1 subagent 零記憶心智模型 | `subagents/context-isolation.md` | ✅ draft |
| 6.5 自訂 subagent frontmatter | `subagents/custom-agent-frontmatter.md` | ✅ draft |
| 5.1 SKILL.md frontmatter | `skills/skill-md-frontmatter.md` | ✅ draft |
| 5.2 auto-invocation 判斷機制 | `skills/auto-invocation.md` | ✅ draft |
| 5.3 progressive disclosure | `decisions/skill-vs-claude-md.md` | ✅ draft |
| 11.4 prompt cache 失效條件 | `context-and-cost/prompt-cache-invalidation.md` | ✅ draft |

**P0 已全數生成完畢。** 全部 8 篇 `status: draft`——結構、定義、判準、References 已寫完,3 個 reflection sections(我什麼時候會用它/我實際跑出來的觀察/未解問題)留空待你填寫,填完後才可手動改 `status: verified`。

## P1(共 11 個概念、11 篇筆記)—— **11/11 完成**

| 概念 | 檔案 | 狀態 |
|---|---|---|
| 6.7 委派划算與否 | `decisions/subagent-vs-solo.md` | ✅ draft |
| 6.8 失效模式辨識 | `pitfalls/subagent-correction-loop.md` | ✅ draft |
| 6.2 foreground vs background | `subagents/foreground-vs-background.md` | ✅ draft |
| 6.4 修正 worktree 定義 | `pitfalls/worktree-definition-corrected.md` | ✅ draft |
| 7.1+7.2 MCP transport/設定位置 | `mcp/transport-and-config-location.md` | ✅ draft |
| 7.3 MCP 權限命名空間 | `mcp/permission-namespacing.md` | ✅ draft |
| 7.4 MCP 信任邊界 | `decisions/mcp-trust-boundary.md` | ✅ draft |
| 1.4 deny 繞過陷阱 | `pitfalls/permissions-deny-bypass.md` | ✅ draft |
| 8.1+8.2+8.5 Plugin 結構/manifest/scope | `plugins/plugin-anatomy.md` | ✅ draft |
| 8.3+8.4 Marketplace/版本生命週期 | `plugins/marketplace-lifecycle.md` | ✅ draft |
| 8.6 skill 需 plugin 包裝的原因 | `decisions/skill-vs-plugin-distribution.md` | ✅ draft |

**P1 已全數生成完畢。**

## 總計

- 已生成:**19 / 19 篇(P0、P1 全數完成)**——`note-design-spec.md` Part B 規劃的完整清單已生成完畢
- 所有筆記 `status` 均為 `draft`,尚無任何一篇進到 `verified`——需要你逐篇填完 3 個 reflection sections 並對照真實 session 驗證後才能升級狀態
- 累積 `[VERIFY]` 標記最密集的主題(依密度排序):`mcp/` 系列(vault 原本幾乎空白,推論成分最高,含 vault 內部本身 `/plugin marketplace add` 記載不一致的問題)、`plugins/` 系列(manifest 格式、project-level 路徑均未查證)、`subagents/custom-agent-frontmatter.md`(frontmatter 確切欄位名未查證)
- 資料夾產出總覽:`hooks/` +2、`subagents/` +4、`skills/` +2、`mcp/` +2、`plugins/` +2、`decisions/` +5、`pitfalls/` +3、`context-and-cost/` +1(新資料夾)

## 下一步

19 篇 draft 已就緒。優先工作轉為:逐篇填寫 reflection sections、對照 `/hooks`、`/context`、`/plugin list` 等指令實測驗證各篇的 [VERIFY] 標記(尤其 `mcp/` 與 `plugins/` 兩組密度最高),並視驗證結果把 `status` 從 `draft` 推進到 `verified`。此外,`pitfalls/worktree-definition-corrected.md` 指出的 `workflows/long-session-best-practices.md:8` 錯誤定義,以及 `hooks/concept.md`/`skills/concept.md`/`plugins/concept.md` 三份已知過時的舊筆記,仍未實際修正或淘汰,可視為這批新筆記完成後的下一輪維護項目。
