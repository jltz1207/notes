---
title: Self-RAG（2023）
aliases: [Self-RAG, reflection token]
tags: [rag, routing, paper]
created: 2026-08-04
related: ["[[01-crag]]", "[[ai/rag/concept/advanced/rag_routing/03-advanced-techniques/03-agentic-routing]]"]
---

# 5.3 Self-RAG（2023）

**核心想法**：訓練模型輸出特殊的 reflection token，在生成過程中自我決策：

- `[Retrieve]` — 現在需要檢索嗎
- `[IsRel]` — 這段檢索結果相關嗎
- `[IsSup]` — 我生成的這句話有被檢索內容支持嗎
- `[IsUse]` — 這個回答有用嗎

**價值**：把 routing 決策 internalize 到模型裡，而非外掛。
**代價**：需要 fine-tune，多數團隊做不到。

**該學什麼**：不是實作它，而是理解「reflection 可以是模型的一部分而非流程的一部分」這個思路。它也啟發了 `IsSup` 這種 faithfulness 自檢，這個可以用 prompt 便宜地模仿。

> 深入學習待補：用 prompt 模仿 `IsSup`（faithfulness 自檢）的具體實作與評估方式；這塊與生成端的 citation grounding 主題高度重疊，未來可另開筆記串連。

---

⬅ [CRAG](01-crag.md) ｜ [回上一層](README.md) ｜ 下一篇 → [Agentic Routing](03-agentic-routing.md)
