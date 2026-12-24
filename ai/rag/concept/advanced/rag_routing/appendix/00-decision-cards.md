---
title: Routing 快速決策卡
aliases: [decision cards]
tags: [rag, routing, decision]
created: 2026-08-04
related: ["[[02-interview-qa]]", "[[01-glossary]]"]
---

# 附錄 A — 快速決策卡

**要不要做 router？**
```text
非標準 RAG 類型佔比 > 15%   →  要
只有單一問題形態            →  不要（純複雜度負債）
還沒有 eval set             →  先做 eval set
Baseline recall@5 還很低     →  先修 retrieval，router 救不了「撈不到」
差異能用參數表達            →  不要，調參就好
```

**Static 還是 Agentic？**
```text
路徑能從 query 本身決定      →  Static
需先看到中間結果才能決定      →  Agentic（且只在該分支）
不確定                      →  Static（先跑，看 confusion matrix 再說）
```

**用哪種實作？**
```text
冷啟動、無標註資料           →  LLM structured output
有 500+ 標註、延遲敏感        →  Embedding similarity
流量極大、taxonomy 已穩定     →  Fine-tuned classifier
想要最佳平衡                →  三層 cascade（規則 → embedding → LLM）
```

**先做哪個分支？**
```text
GLOBAL    ← 收益最大（使用者最容易察覺品質差）
METADATA  ← 次之（實作最簡單，效果明確）
CRAG-style post-routing ← 性價比最高（一個 if）
MULTI_HOP ← 最後（複雜度最高）
```

---

⬅ [面試 Q&A](../08-learning-path/02-interview-qa.md) ｜ [回索引](../README.md) ｜ 下一篇 → [術語表](01-glossary.md)
