---
title: Adaptive-RAG（2024）
aliases: [Adaptive RAG, NO_RETRIEVAL]
tags: [rag, routing, paper]
created: 2026-08-04
related: ["[[00-classification-dimensions]]", "[[01-crag]]"]
---

# 5.1 Adaptive-RAG（2024）

**核心想法**：不同複雜度的問題該用不同的檢索策略。訓練一個小型分類器判斷 query 複雜度：

| 複雜度 | 策略 |
|---|---|
| 簡單 | **不檢索**，LLM 直接答（常識問題） |
| 中等 | 單次檢索 |
| 複雜 | 多步迭代檢索 |

**為什麼重要**：它把「要不要檢索」也變成 routing 決策。很多 RAG 系統對「1+1 等於多少」也去撈 5 個 chunk，純粹浪費。

**與本筆記的對應**：這是[維度五](../01-taxonomy/00-classification-dimensions.md#維度五不同routing的對象)的「策略 routing」，可以直接加進你的 taxonomy（新增一類 `NO_RETRIEVAL`）。

> 深入學習待補：論文原文重點整理、複雜度分類器的訓練資料怎麼來、與現有 taxonomy 的合併方案。

---

⬅ [回上一層](README.md) ｜ 下一篇 → [CRAG](01-crag.md)
