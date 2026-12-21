# Eval Set

Eval set 的通用概念：一組「輸入 + 期望結果」的固定考題，用來判斷 prompt、模型或檢索方式改了之後，是變好還是變差。

- [01-concept.md](01-concept.md) — 為什麼不能靠手動試幾句、一條 case 長什麼樣、實測「總分上升但弄壞一條」、和 training set / benchmark / metric 的分別
- [02-building.md](02-building.md) — 怎麼建一份：case 從哪來、怎麼寫期望結果、怎麼評分、為什麼要留 held-out、要多少條

---
## 相關筆記

- [rag_routing/05-evaluation/](../rag/concept/advanced/rag_routing/05-evaluation/) — 專門針對 RAG router 的 eval：指標、樣本數、標註協定、CI pipeline
- [04-long-context-quality.md](../context-engineering/01-fundamentals/04-long-context-quality.md) — 評分方式出錯，會得出假結論的實例
