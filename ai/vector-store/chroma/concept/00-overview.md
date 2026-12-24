---
title: ChromaDB 主題總覽
aliases: [ChromaDB topics]
tags: [vector-store, chroma]
created: 2026-08-17
related: ["[[01-core-data-modeling]]", "[[04-production-architecture]]"]
---

# ChromaDB — Topics

這組筆記涵蓋的主題，順序依學習的先後排列。

---
## 1. Core Data Modeling

寫更多 code 之前，先了解 Chroma 怎麼組織資料（不只是單純的字串）。

- **Collection 與 database**：學會階層。一個 Chroma instance 可以有多個 database，每個 database 可以有多個 collection。
- **Document vs embedding**：分清楚兩種資料：原始文字（回傳給 LLM）和 vector（用來搜尋）。
- **ID 策略**：怎麼管理唯一的 ID。在 production，ID 通常連到主要 SQL database 的 ID 或檔案 hash，避免重複。

---
## 2. Advanced Querying & Filtering

複雜的應用通常不能只靠簡單的 similarity search。

- **Metadata filter**：學 `where` 和 `where_document` 的語法。可以用精確值（`$eq`）、範圍（`$gt`、`$lt`），或邏輯運算子（`$and`、`$or`）過濾。
- **Distance metric**：Chroma 支援幾種計算「接近程度」的方式。
  - **L2（Euclidean）**：適合一般的相似度。
  - **Cosine similarity**：文字的業界標準（看方向，不看長度）。
  - **Inner product**：某些專門的 embedding model 常用。

---
## 3. Embedding Pipeline Management

Chroma 內建預設的 embedding model，但最後通常要換掉。

- **自訂 embedding function**：練習把預設 model 換成 **OpenAI**、**Cohere**，或 **HuggingFace** 的本機 model。
- **Multimodal 檢索**：用 CLIP 之類的 model，把圖片或音訊和文字一起儲存、查詢。
- **維度**：學會處理 "dimension mismatch" 錯誤（例如把 1536 維的 OpenAI vector 存進為 384 維 HuggingFace vector 建立的 collection）。

---
## 4. Production Architecture

從本機 script 變成真正的 service，需要這些知識：

- **Persistent vs ephemeral client**：什麼時候存到磁碟（`PersistentClient`），什麼時候用暫時的 in-memory database 測試（`EphemeralClient`）。
- **Client-server mode**：怎麼把 Chroma 跑成獨立的 Docker container（`chromadb/chroma`），再用 `HttpClient` 連線。要 scale 就一定要會。
- **Chunking 策略**：比較偏 data engineering。了解不同的 chunk size（例如 500 tokens vs 2000 tokens）和 overlap（例如 10%）怎麼影響搜尋準確度。

---
## 5. Maintenance & Optimization

- **Upsert**：用 `.upsert()` 取代 `.add()`，更新既有 document 時才不會出錯。
- **Reset 與 heartbeat**：檢查系統狀態、開發時清除資料的管理指令。
- **評估**：了解檢索品質的指標，例如 **Precision@K**，也就是 Chroma 回傳的前 K 個結果，對使用者是不是真的相關。

> 主題 1-4 已寫成筆記：從 [01-core-data-modeling.md](01-core-data-modeling.md) 到 [04-production-architecture.md](04-production-architecture.md)。主題 5（Maintenance & Optimization）只列在這裡當作 roadmap，還沒有對應的筆記，所以這組筆記沒有涵蓋 upsert、reset / heartbeat 和檢索評估指標。
