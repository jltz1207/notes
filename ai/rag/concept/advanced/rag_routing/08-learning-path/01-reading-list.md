---
title: Routing 必讀清單
aliases: [routing reading list]
tags: [rag, routing, learning-path]
created: 2026-08-04
related: ["[[00-adaptive-rag]]", "[[01-crag]]", "[[02-self-rag]]", "[[00-four-week-plan]]"]
---

# 10.2 必讀清單

**論文（依重要性排序）**
1. **Adaptive-RAG**（2024）— 依複雜度選策略，routing 的正統論文（見 [00-adaptive-rag.md](../03-advanced-techniques/00-adaptive-rag.md)）
2. **CRAG: Corrective RAG**（2024）— post-retrieval routing，性價比最高（見 [01-crag.md](../03-advanced-techniques/01-crag.md)）
3. **Self-RAG**（2023）— reflection token，理解「決策可以 internalize」（見 [02-self-rag.md](../03-advanced-techniques/02-self-rag.md)）
4. **RouteLLM**（2024）— model routing，省成本的思路
5. **RAG Survey**（Gao et al.）— 建立全景圖，routing 在其中的定位

**原始碼（讀比看論文有用）**
- `llama_index/core/query_engine/router_query_engine.py` — 最乾淨的 router 實作
- `aurelio-labs/semantic-router` — embedding routing 的完整工程實作，含 threshold 調校
- LangGraph 官方的 `adaptive_rag` / `crag` / `self_rag` cookbook — 直接對照論文

**工具**
- RAGAS — eval 指標
- LangSmith / Langfuse — trace 觀測

> 深入學習待補：每篇論文讀完後，回來這裡補一段「一句話結論 + 對照本筆記哪個章節」的筆記，方便之後複習。

---

⬅ [四週動手計畫](00-four-week-plan.md) ｜ [回索引](../README.md) ｜ 下一篇 → [面試 Q&A](02-interview-qa.md)
