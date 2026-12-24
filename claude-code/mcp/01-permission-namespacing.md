---
title: Claude Code — MCP 工具的權限命名空間
aliases: [mcp__server__tool, MCP permissions]
tags: [claude-code, mcp, permissions]
created: 2026-08-07
type: mechanism
status: draft
prerequisites: [mcp/00-transport-and-config-location, permissions/00-concept]
related:
  - "[[00-transport-and-config-location]]"
  - "[[00-mcp-trust-boundary]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# MCP 工具的權限命名空間

> [!summary] TL;DR
> - MCP 工具在 permissions 裡寫成 `mcp__<server>__<tool>`，套用和內建 tool 相同的 allow / ask / deny 邏輯。
> - 兩種粒度：整個 server `mcp__filesystem`，或單一工具 `mcp__filesystem__read_file`。
> - tool 級 deny 綁的是工具名稱字面值，server 更新後改名或新增工具就不會被涵蓋（推論）；敏感 server 優先從「該不該裝」限制。

---
## 是什麼

依既有 `permissions/00-concept.md:85` 的真實記載:MCP 工具在 permissions 設定裡用 `mcp__<伺服器名>__<工具名>` 格式命名。這讓 MCP 提供的工具可以套進跟內建工具(`Bash`、`Read`、`Write`…)完全相同的 allow/ask/deny 評估邏輯(見 `permissions/00-concept.md` 的評估邏輯段落),不需要另一套規則系統。

兩種允許粒度:

- 整個 server 的所有工具:`mcp__filesystem`
- 單一工具:`mcp__filesystem__read_file`

---
## 選用判準

- 你信任這個 server 提供的所有工具、不想逐一列舉 → 用 server 級允許(`mcp__<server>`)。
- 你只想開放這個 server 底下的少數幾個工具(例如允許讀取但不允許寫入)→ 用 tool 級允許(`mcp__<server>__<tool>`)。

這條判準的取捨,與 `decisions/00-mcp-trust-boundary.md` 討論的信任邊界是同一件事的兩面:那篇回答「該不該裝這個 server」,本篇回答「裝了之後,權限開多寬」。

---
## Context 成本

命名空間本身不是額外的 context 機制,只是既有 permissions 評估邏輯(見 `permissions/00-concept.md` 「最嚴格者優先」段落)的延伸套用,不重複解釋。

---
## 失效模式

**症狀**:以為 deny 掉了某個危險的 MCP 工具,結果 server 底下換了個工具名稱或新增了一個功能相近的工具,原本的 deny 規則沒有涵蓋到。

**根本原因**:Tool 級的 deny 規則(`mcp__<server>__<tool>`)綁定的是具體工具名稱字面值,server 更新後若工具改名或拆分,舊規則不會自動涵蓋新工具名——這與 `permissions/00-concept.md` 描述的「Bash 字面首碼匹配」是同一種脆弱性,只是換了個命名空間。

**Debug 路徑**:對真正敏感的 server,優先考慮從 server 級別限制連線本身(見 `decisions/00-mcp-trust-boundary.md` 是否該裝),而不是依賴逐一列舉 tool 級 deny 規則來補洞。

> [VERIFY]: 上述「server 更新後工具改名導致舊 deny 規則失效」的具體案例未在本 session 實測,是根據字面匹配特性的合理推論。

---
## References
- 既有筆記:`permissions/00-concept.md:85`(命名空間格式的原始記載)、`mcp/00-transport-and-config-location.md`
