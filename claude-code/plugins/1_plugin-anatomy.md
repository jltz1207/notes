---
type: mechanism
status: draft
prerequisites: [skills/1_skill-md-frontmatter, subagents/1_custom-agent-frontmatter]
related: [plugins/2_marketplace-lifecycle, decisions/3_skill-vs-plugin-distribution]
last_reviewed: 2026-08-06
checked_against_version: null
---

# Plugin 的組成、Manifest 與安裝範圍

## 是什麼

依既有 `plugins/0_concept.md` 的記載,Plugin 是把多種功能打包成**版本化捆綁包(Versioned Bundles)**的機制,一次安裝就能同時取得:

- **Skills**(見 `skills/1_skill-md-frontmatter.md`)
- **Subagents**(見 `subagents/1_custom-agent-frontmatter.md`)
- **Slash Commands**
- **Hooks**(見 `hooks/1_hook-config-schema.md`)
- **Output Styles**
- **MCP 伺服器定義**(見 `mcp/0_transport-and-config-location.md`)

這六種組件本篇不重複解釋各自的機制——都已有獨立筆記,plugin 只是把它們打包成一個可安裝、可版本化的單位。

**安裝範圍**:依 `plugins/0_concept.md` 已記載的部分,User-level 位於 `~/.claude/plugins/`,適用該使用者的所有專案。Project-level 的確切路徑在原筆記被截斷,未記載完整。

> [VERIFY]: Project-level plugin 的確切存放路徑未查證——依 vault 裡其他機制的慣例(`skills/` 用 `.claude/skills/`、`agents/` 用 `.claude/agents/`)推測可能是 `.claude/plugins/`,但這僅為類比推論,未經本 session 確認。

**Manifest 格式**:`plugin.json` 應該是描述這個 plugin 打包了什麼、版本號、依賴關係的宣告檔,類比 `SKILL.md`/agent frontmatter 的角色,但用在整個 plugin 而非單一組件層級。

> [VERIFY]: `plugin.json` 的確切欄位結構(是否有 `name`/`version`/`description`,以及如何指向被打包的 skills/hooks/agents 檔案路徑)**vault 內完全沒有記載**,本節純屬推測,不可依此格式實際撰寫 manifest。

## 選用判準

這篇談的是「plugin 長什麼樣」,不是「該不該把東西包成 plugin」——後者是 `decisions/3_skill-vs-plugin-distribution.md` 的範圍。本篇內部唯一的判準是打包範圍:一個 plugin 該包含哪些組件,取決於它們是否構成一套完整、有意義一起安裝/一起停用的功能集合,而非把不相關的 skills/hooks 硬湊在一起。

## Context 成本

延續 skills 與 subagent 定義本身的 progressive disclosure 邏輯(見 `decisions/2_skill-vs-claude-md.md`):Plugin 打包的 skills/agents 各自的 body 仍然是按需載入,plugin 本身不會因為「打包」這個動作而讓內容變成全程佔用 context。

> [VERIFY]: Plugin 裡打包的 hooks 是否在安裝當下就寫入 `settings.json`(因此跟一般手動設定的 hook 成本結構相同,見 `hooks/1_hook-config-schema.md`),還是有另一層間接機制——未查證。

## 失效模式

**症狀**:安裝了一個 plugin,但期待的 skill/hook 沒有生效。

**根本原因(推論)**:可能是 manifest 裡的路徑指向錯誤,或安裝範圍(user-level vs project-level)跟你預期的不一致,導致該 plugin 沒有被目前這個 session 掃描到。

**Debug 路徑**:用 `/plugin list`(見 `plugins/2_marketplace-lifecycle.md`)確認 plugin 是否真的被識別為已安裝,再檢查它打包的個別組件(用各自機制的 debug 路徑,例如 `/hooks` 檢查 hook 是否生效)。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- 既有筆記:`plugins/0_concept.md`(六組件清單、user-level 路徑,project-level 截斷)
- `skills/1_skill-md-frontmatter.md`、`subagents/1_custom-agent-frontmatter.md`、`hooks/1_hook-config-schema.md`、`mcp/0_transport-and-config-location.md`

> [VERIFY]: Plugin 官方文件確切 URL 未查證,不可捏造連結。
