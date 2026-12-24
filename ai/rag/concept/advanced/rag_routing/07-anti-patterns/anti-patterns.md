---
title: Part 9：Routing anti-patterns
aliases: [routing anti-patterns, 反模式]
tags: [rag, routing, anti-pattern]
created: 2026-08-04
related: ["[[00-production-considerations]]", "[[00-four-week-plan]]"]
---

# Part 9 — Anti-patterns

| ❌ | 為什麼錯 | ✅ |
|---|---|---|
| 沒有 eval set 就加 router | 憑感覺加，無法驗證 | 先建 eval set，看 taxonomy 分佈 |
| 一上來就做 agentic | 延遲高、不可測、難除錯 | Static 先行 |
| Taxonomy 有 12 類 | 互相混淆，accuracy 崩潰 | 4–7 類 |
| 用參數差異當作分類理由 | 過度設計 | 只有「路徑本質不同」才分類 |
| text-to-SQL 處理 metadata | 多租戶安全風險 | 受限參數化查詢 |
| 租戶隔離靠 router | Router 是概率性的 | Leaf node 強制注入 |
| Router 讀文件內容 | Prompt injection 面 | 只看使用者 query |
| Default = 拒答 | 誤判時體驗最差 | Default = 標準 RAG |
| 不做 router 獨立 eval | 錯誤偽裝成 retrieval 問題 | 加 `expected_route` + confusion matrix |
| 改 prompt 不記版本 | 無法歸因 accuracy 變化 | `router_version` 寫進 log |
| 因為流行而做 agentic | 複雜度沒換到收益 | 看 taxonomy 分佈決定 |

---

⬅ [Production 考量](../06-production/00-production-considerations.md) ｜ [回索引](../README.md) ｜ 下一篇 → [學習路徑](../08-learning-path/00-four-week-plan.md)
