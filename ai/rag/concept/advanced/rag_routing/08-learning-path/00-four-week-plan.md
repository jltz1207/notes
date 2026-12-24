---
title: Routing 四週動手計畫
aliases: [four-week plan]
tags: [rag, routing, learning-path]
created: 2026-08-04
related: ["[[01-first-principles]]", "[[anti-patterns]]", "[[01-reading-list]]"]
---

# 10.1 四週動手計畫

---
### Week 1 — 建立測量基礎
- [ ] 準備一個 30–50 份文件的語料（用自己的 PDF / 筆記 / 公開資料集）
- [ ] 寫 100 條 query，人工標註 `expected_route` + `gt_chunks`
- [ ] 刻意加入邊界案例與各類崩潰形態（[<u>Section 1.2</u> 的五種](../00-foundations/01-first-principles.md#12-假設crash的五種形態)）
- [ ] 跑純 baseline RAG，記錄「哪些問題答錯、錯在哪一類」
- **產出**：一張表，證明有 X% 的問題標準 RAG 在原理上答不好

---
### Week 2 — Static Router
- [ ] 用 LLM structured output 實作 router
- [ ] 量 accuracy + 畫 confusion matrix
- [ ] 依 confusion matrix 修 taxonomy 定義與範例
- [ ] 實作 `GLOBAL` 分支（document summary index）
- **產出**：對照實驗 —— router-off vs router-on 的答案品質差異

---
### Week 3 — 優化與加固
- [ ] 實作 EmbeddingRouter，與 LLM router 比 accuracy / 延遲
- [ ] 調 confidence threshold（畫 accuracy vs coverage 曲線）
- [ ] 加 post-retrieval corrective（CRAG 精神）
- [ ] 實作 `METADATA` 分支
- **產出**：三層 cascade router，附延遲與成本數據

---
### Week 4 — Agentic 與工程化
- [ ] LangGraph 完整圖，含 `MULTI_HOP` subgraph
- [ ] 加護欄（recursion limit、token 上限、timeout）
- [ ] Router eval 寫進 CI
- [ ] 完整 trace 記錄與觀測
- **產出**：可以講給別人聽的完整系統 + 一篇技術筆記

---

⬅ [Anti-patterns](../07-anti-patterns/anti-patterns.md) ｜ [回索引](../README.md) ｜ 下一篇 → [必讀清單](01-reading-list.md)
