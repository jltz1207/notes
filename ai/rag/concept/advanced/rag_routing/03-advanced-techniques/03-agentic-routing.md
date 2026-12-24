---
title: Agentic Routing / ReAct
aliases: [agentic routing, ReAct]
tags: [rag, routing, agent]
created: 2026-08-04
related: ["[[langgraph-implementation]]", "[[00-production-considerations]]", "[[02-self-rag]]"]
---

# 5.4 Agentic Routing / ReAct

最泛用也最貴。Agent 在迴圈中反覆決定呼叫什麼工具：

```text
Thought → Action → Observation → Thought → ... → Answer
```

**必要護欄（缺一不可）：**
- `max_steps` = 3~5
- 累積 token / 成本上限，超過就用現有結果強制 synthesize
- Sub-query 去重（避免原地打轉）
- 全域 timeout

**何時真的需要**：只有當 `MULTI_HOP` 類別佔比 > 10%，且該類問題確實無法用固定的 decomposition 模板處理時。

> 深入學習待補：`MULTI_HOP` subgraph 的具體實作（見[工程實作 <u>Section 6.3</u>](../04-engineering/langgraph-implementation.md)）、去重策略的實驗、與 [護欄 failure mode](../06-production/00-production-considerations.md) 的對照。

---

⬅ [Self-RAG](02-self-rag.md) ｜ [回上一層](README.md) ｜ 下一篇 → [選擇指南](README.md#55-選擇指南)
