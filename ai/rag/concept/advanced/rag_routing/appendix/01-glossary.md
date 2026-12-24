---
title: Routing 術語表
aliases: [routing glossary]
tags: [rag, routing, glossary]
created: 2026-08-04
related: ["[[00-decision-cards]]", "[[02-summary]]"]
---

# 附錄 B — 術語表

| 術語 | 說明 |
|---|---|
| **Logical routing** | 依「該用什麼工具／資料源」分流 |
| **Semantic routing** | 依「屬於什麼主題領域」分流 |
| **Static routing** | 一次決策，走固定分支 |
| **Agentic routing** | 迴圈中反覆決策，依中間結果調整 |
| **Pre/Post-retrieval routing** | 決策發生在檢索前／後 |
| **Model routing** | 路由對象是模型本身（大 vs 小），用於省成本 |
| **Reflection token** | Self-RAG 中模型自我評估用的特殊 token |
| **Cost-weighted error** | 依誤判代價加權的錯誤率 |
| **Cascade router** | 多層串接的 router（便宜 → 昂貴） |
| **Document summary index** | Ingestion 時預先生成的文件摘要索引，用於 GLOBAL 查詢 |

---

⬅ [快速決策卡](00-decision-cards.md) ｜ [回索引](../README.md) ｜ 下一篇 → [一句話總結](02-summary.md)
