---
title: Routing 面試問答
aliases: [routing interview Q&A]
tags: [rag, routing, learning-path, interview]
created: 2026-08-04
related: ["[[01-reading-list]]", "[[00-decision-cards]]"]
---

# 10.3 面試會怎麼問

**Q：你的 RAG 系統怎麼處理「總結這份文件」這種問題？**
→ 這題在測你有沒有意識到崩潰 ②。答「top-k 撈不到全域資訊，需要 routing 到 summary index 或 map-reduce」。

**Q：什麼時候該用 agentic RAG？**
→ 用維度三的判準：「正確路徑能否從 query 本身決定」。強調 80% 流量 static 就夠，agentic 只給必要分支。

**Q：怎麼知道你的 router 有效？**
→ 講 confusion matrix + cost-weighted error + 「router 錯誤會偽裝成 retrieval 錯誤，所以必須獨立評估」。這句話最能顯示深度。

**Q：Router 加了但答案沒變好，怎麼查？**
→ 先看 router accuracy（是分錯了嗎）→ 再看 per-route 的答案品質（是分對了但下游沒做好嗎）。這是分層歸因的思維。

---

⬅ [必讀清單](01-reading-list.md) ｜ [回索引](../README.md) ｜ 下一篇 → [附錄](../appendix/00-decision-cards.md)
