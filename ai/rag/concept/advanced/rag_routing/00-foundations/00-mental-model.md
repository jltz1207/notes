---
title: Part 0：RAG 與 routing 的心智模型
aliases: [routing mental model, RAG 三層結構]
tags: [rag, routing, mental-model]
created: 2026-08-04
related: ["[[01-first-principles]]"]
---

# Part 0
## 0.1 RAG 的三層結構

```text
┌─────────────────────────────────────────────────────┐
│  Ingestion    載入 → 切分 → 增強 → 嵌入 → 索引         
├─────────────────────────────────────────────────────┤
│  Retrieval    ★ROUTING★ → 改寫 → 檢索 → 融合 → 重排 
├─────────────────────────────────────────────────────┤
│  Generation   組裝 → 生成 → 引用 → 驗證               
└─────────────────────────────────────────────────────┘
```

---
### ingestion 指的是寫入路徑的整條流程:

- Loading:PDF、Word、HTML、網頁 → 原始文字
- Parsing / Cleaning:去頁首頁尾、處理表格、OCR、修掉 PDF loader 塞進來的怪空白
- Chunking:切塊(你的 adaptive splitter 就在這一層)
- Embedding:轉成向量
- Indexing:寫進 ChromaDB(帶 knowledge_base_id 等 metadata)以及 PostgreSQL 的 document / document_chunk

---
### **Routing 位於 Retrieval 層的最上游**
- routing 改變的是**走哪條路**。

這個位置差異很重要：

- Rerank 做壞了 → 答案品質下降 10%
- Routing 做壞了 → 整個問題被送到錯誤的子系統，答案品質下降 80%，而且**看起來很正常**

---
## 0.2 學 RAG 的軌跡 

```text
會用 LangChain 拼出 RAG
    ↓
學會 chunking / embedding / rerank / hybrid（技術的累積）
    ↓
─────── 分水嶺 ───────
    ↓
知道「什麼情況該用什麼」（判斷的形成）
```
Routing 是分水嶺右邊的第一課，因為它**強迫你先定義問題的種類，才能談解法**。這正是系統設計思維與調參思維的差別。

面試時，「你會 rerank 嗎」和「你怎麼決定一個 query 該不該用 rerank」是兩個層級的問題。

---
## 0.3 一個關鍵區分

| | 參數調整 | Routing |
|---|---|---|
| 例子 | 「這類問題需要 k=20 而非 k=5」 | 「這類問題根本不該進 vector store」 |
| 本質 | 同一條路徑，不同參數 | 不同路徑 |
| 需要 router？ | ❌ | ✅ |

**若兩類問題的差異可以用參數表達，就不要做 router。** 這是最常見的過度設計來源。

---

⬅ [回索引](../README.md) ｜ 下一篇 → [第一性原理](01-first-principles.md)
