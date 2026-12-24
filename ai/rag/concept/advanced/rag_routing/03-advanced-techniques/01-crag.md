---
title: CRAG：Corrective RAG（2024）
aliases: [CRAG, Corrective RAG, retrieval evaluator]
tags: [rag, routing, paper]
created: 2026-08-04
related: ["[[00-adaptive-rag]]", "[[02-self-rag]]"]
---

# 5.2 CRAG — Corrective RAG（2024）

**核心想法**：檢索後加一個 evaluator 判斷結果品質，分三種情況：

```text
Correct    → 正常生成（可再做知識精煉）
Ambiguous  → 結合檢索結果 + web search
Incorrect  → 丟棄檢索結果，改走 web search 或拒答
```

**這是 post-retrieval routing 的代表作。** 實作成本極低（一個評分模型 + 兩個分支），卻能大幅降低「撈到垃圾還硬答」的幻覺。

**強烈建議這是你做的第二個 routing 元件**（第一個是 static pre-routing）。

> 深入學習待補：evaluator 怎麼設計（可先用相似度分數當 proxy）、web search fallback 的實作、與租戶隔離的交互（web search 結果不受 `knowledge_base_id` 限制，要另外處理引用來源標示）。

---

⬅ [Adaptive-RAG](00-adaptive-rag.md) ｜ [回上一層](README.md) ｜ 下一篇 → [Self-RAG](02-self-rag.md)
