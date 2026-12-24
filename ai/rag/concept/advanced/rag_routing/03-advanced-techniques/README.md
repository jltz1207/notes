# Part 5 — 進階：Adaptive / Self-reflective RAG

這一節是研究前沿，也是面試加分題。**先把 [實作方法](../02-implementation/routing-methods.md) 做出來再讀這裡。**

這個資料夾把 Part 5 拆成四篇論文／技術，各自留了空間之後可以繼續加深筆記（原始碼閱讀筆記、實驗結果、踩坑紀錄）：

- [Adaptive-RAG](00-adaptive-rag.md) — 依複雜度選檢索策略
- [CRAG（Corrective RAG）](01-crag.md) — post-retrieval routing 代表作
- [Self-RAG](02-self-rag.md) — reflection token，決策 internalize 到模型
- [Agentic Routing / ReAct](03-agentic-routing.md) — 迴圈中反覆決策

---
## 5.5 選擇指南

```text
先做：Static pre-routing（Part 4）
再做：Post-retrieval corrective（CRAG 精神，成本極低）
考慮：NO_RETRIEVAL 分支（Adaptive-RAG 精神，省錢）
最後：Agentic MULTI_HOP 分支（只在數據支持時）
不做：Self-RAG（除非你有 fine-tune 能力與需求）
```

---

⬅ [實作方法](../02-implementation/routing-methods.md) ｜ [回索引](../README.md) ｜ 下一篇 → [工程實作](../04-engineering/langgraph-implementation.md)
