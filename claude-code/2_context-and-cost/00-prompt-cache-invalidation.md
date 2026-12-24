---
title: Claude Code — Prompt Cache 失效觸發條件
aliases: [prompt cache, cache invalidation, cache TTL]
tags: [claude-code, context, cost, prompt-cache]
created: 2026-08-07
type: system-behavior
status: draft
prerequisites: [2_context-and-cost/claude-md/06-when-to-load]
related:
  - "[[01-compaction-threshold]]"
  - "[[06-when-to-load]]"
  - "[[06b-compaction]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Prompt Cache 失效觸發條件

> [!summary] TL;DR
> - Prompt cache 快取的是對話 prefix（system prompt + 前面的訊息）；prefix 一變動，就從變動點開始失效。
> - `/cd` 用「附加」新的 `CLAUDE.md` 而非重建 system prompt，所以會保留 cache。
> - TTL 一般是 1 小時；帳號進入 usage overage 時降到 5 分鐘。
> - 切 model、增減 MCP server、改 permissions、`/clear` **推測**會讓 cache 失效，均未實測。
> - cache 失效不影響正確性，只影響**成本與延遲**。

---
## 觸發條件

Prompt cache 快取的是對話 prefix（system prompt + 前面的訊息）。
- 只要這個 prefix 有變動，快取就從變動點開始失效
- 後面的內容需要重新處理

**已知會保留 cache 的操作**：

- `/cd`（切換 working directory）：透過**附加**新的 `CLAUDE.md` 到既有 system prompt 後面，而不是整個重建，藉此保留 prompt cache（`0_summary/slash-cmd.md:24`）。

**已知的 cache 存活時間（TTL）**：
- 本 session 實際運作環境裡，一般情況下 prompt cache TTL 是 1 小時。
    - 只要 1 小時內有新的請求進來，cache 就持續有效，沒有所謂「用量正常時的中途失效點」。
- 若帳號進入 usage overage 狀態，TTL 會降到 5 分鐘。
- 這是本 session 系統設定裡可直接確認的實際數字，不是推論。

**推測會使 cache 失效的操作**:

> [VERIFY]: 以下清單為根據對 prompt caching 一般原理的推論,均未在本 session 實測確認,使用前務必自行驗證:
> - 中途切換 model(`/model`)——system prompt 針對不同模型可能有差異,理論上會重建。
> - 新增/移除 MCP server 連線——工具定義清單改變,理論上會影響 system prompt 的固定前綴。
> - 修改 permissions 設定導致可用工具清單改變。
> - `/clear` 開新對話——舊對話的 cache 不會被沿用(這點符合預期,但新對話自己的 prefix 是否能利用「同一批固定內容」重新建立 cache 未驗證)。

---
## 影響範圍

Cache 失效不影響功能正確性，只影響**成本與延遲**。
- 沒有 cache 命中時，同樣的 system prompt / 前置內容要整段重新計費、重新處理。
- 這件事跟 GOAL 明確要求的「context 成本估算」直接相關，但目前 vault 裡沒有任何一篇筆記把它當一回事單獨處理，是本篇存在的理由。

受影響的機制清單(理論上,凡是會改變固定前綴內容的機制都有嫌疑,均待驗證):

- `subagents/01-custom-agent-frontmatter.md`——每次 spawn 一個新 agent,它自己的 context 是全新的,是否也吃同一份帳號級 cache TTL 邏輯待確認。
- `3_hooks/01-hook-config-schema.md`——hook 本身不進 context,理論上不影響 cache,但若 hook 修改了 settings.json 進而改變可用工具清單,間接可能影響。

---
## 如何觀察/驗證

> [VERIFY]: 本篇未附具體驗證指令——vault 目前沒有任何筆記示範過如何直接觀測「這次請求有沒有命中 prompt cache」。`/context` 顯示的是 token 用量分佈,不確定是否包含 cache hit/miss 資訊,需要實測確認。

---
## References
- Prompt caching 官方文件(URL 待查證)
- 既有筆記:`0_summary/slash-cmd.md`(`/cd` 保留 cache 的機制)、`2_context-and-cost/claude-md/06-when-to-load.md`、`2_context-and-cost/claude-md/06b-compaction.md`

> [VERIFY]: References 裡官方文件確切 URL 未查證。
