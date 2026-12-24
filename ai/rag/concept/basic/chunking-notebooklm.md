---
title: NotebookLM 的 chunking 做法
aliases: [NotebookLM chunking, multi-level indexing]
tags: [rag, chunking, notebooklm]
created: 2026-08-03
related: ["[[01-chunking-classification]]", "[[03-chunk-size-selection]]"]
---

# Chunking (Notebooklm)

adaptive splitter

---

Context Retrieval

---

Hybrid search + reranking

```text
[User Query] ──┬──> [Dense Vector Search]  ─┐
               └──> [Sparse BM25 Search]   ─┴──> [Reciprocal Rank Fusion] ──> [Reranker Model] ──> [Top Contexts]
```

---

嚴格依據來源（strict source grounding）與 citation mapping

- **來源 metadata pipeline**：parsing 時，替每個 chunk 加上明確的 metadata：`{ document_id, page_number, line_start, line_end, section_heading }`。
- **在 prompt 裡限制 citation**：強制 LLM 對每個事實性的說法輸出固定格式的行內標記（例如 `[Doc 1, Page 3]`）。
- **生成後查核**：再跑一次驗證（或再呼叫一次 LLM），確認每個 citation 真的支持回答裡的說法。

**Studio / Artifact 生成**：用 background worker 把檢索到的 context 轉成有用的格式，例如 **Markdown 學習指南**、**重點摘要**、**FAQ** 或 **Audio Overview**（用 text-to-speech tool）。

**RAG 評估框架**：用 **RAGAS** 或 **TruLens** 做持續的自動化測試，持續追蹤：

1. *Faithfulness*：答案是不是*只*來自檢索到的 context？
2. *Answer Relevance*：LLM 有沒有回答到使用者的意圖？
3. *Context Recall*：檢索有沒有拿到正確的 chunk？

**Query routing / Agentic RAG**：實作一個 intent router。
- 簡單查詢 → 標準 RAG
- 複雜推理 → 多步驟 agent
- 一般對話 → 完全不檢索

---

**Prefix / Prompt caching：**

* 利用 LLM provider 的 prompt caching（例如 Anthropic、Gemini），把解析好的文件文字或高價值的摘要放進 cache key。
* 之後對同一個 notebook 的 Q&A 會命中 cached tokens，Time-to-First-Token（TTFT）最多降低 80%，推論成本也大幅下降。

---

**Context 密度管理：**

* 檢索到的 chunk 放進 prompt 之前，先壓縮成緊湊的 Markdown（去掉樣板文字、統一標題），讓 token 用得更有效率。

---
## **Multi-Level Indexing (Global vs. Local Retrieval)**

標準的 vector search 擅長找特定細節（「What was the Q3 revenue in Doc A?」），但碰到大範圍的綜合問題就會嚴重失敗（「Compare the main arguments across all uploaded PDFs」）。

* **階層式 / 摘要 index：**
  * Ingestion 時，除了標準 chunk，也產生並儲存**文件層級摘要**、**章節摘要**和 **entity map**。
  * 主題式或跨文件的 query 先送去查這些大範圍摘要，不要撈 20 個零碎的小 chunk。

---
## **Active-Source Vector Filtering (Metadata Filtering)**

Workspace 裡有幾十份文件時，對整個 database 做 similarity search 很浪費，也可能撈到沒勾選的檔案裡的不相關資訊。

Vector database（例如 Pinecone、Weaviate、Qdrant、PGVector）不是全部搜完再過濾，而是用 indexing 時附在每個 chunk 上的 metadata 做 **pre-filtering**。

* **Ingestion 時**：文件產生的每個 vector chunk 都標上 metadata，包括所屬的 `document_id`。
* **Query 時**：使用者勾選部分文件後，系統把 metadata payload 和 vector query 一起送出：

```json
{
  "document_id": {
    "$in": ["doc_123", "doc_456"]
  }
}
```

*（只取這兩份文件的 vector）*

---

**依狀態分配 context：**

* 依目前勾選的來源調整 token 預算。選 1 份文件時，每個 chunk 多分一點 token；10 份文件時，只取排名最前的 parent chunk。

1. **Parent-child retrieval：**
   - **勾選 1 份文件**：取回符合的 child chunk，*加上*完整的 parent chunk（或整節），讓 LLM 有連續、深入的 context。
   - **勾選 10 份文件**：每份文件只取最相關的 1 或 2 個 child chunk，不帶 parent，才放得進 token 預算。
2. **動態調整 top-K：**
   - 依文件數調整取回的 vector 數（K），例如單一文件 K = 5，10 份文件共 K = 20。

```text
[User Toggles Docs]
      |
      ▼
[Active-Source Vector Filter] ──> Limits search space using metadata ($in)
      |
      ▼
[State-Aware Allocator]  ──> Determines chunk size/depth based on active doc count
      |
      ▼
[LLM Prompt Payload]      ──> Highly tailored, optimal-density context window
```

| 勾選的文件數 | 問題 | 分配策略 | Chunk 粒度 |
| :---- | :---- | :---- | :---- |
| **集中（1–2 份）** | 只取小片段，context 預算會用不完 | **重深度**：每個 chunk 多分 token，取較大的文字區塊、parent 段落或整節 | **Parent chunk**（詳細、完整的 context） |
| **廣泛（10+ 份）** | 每個來源都取大區塊，context 預算會爆 | **重廣度**：只取排名最前的 parent chunk 或較小的 child 片段，盡量涵蓋更多來源 | **Child chunk / 摘要**（精準、簡潔的 context） |

---

Query transformation：**Query rewriting 與 HyDE（Hypothetical Document Embeddings）**

* 先生成一個假設的答案，再 embed 這個答案，去找相似的真實 chunk。

---

**Sub-query decomposition：**

* 使用者問了牽涉多個對象的複雜問題時，拆成平行的 sub-query，同時執行 vector search，合併檢索到的 context，再做最後的綜合。

---

* **非同步更新查核結果：**
  * 先立刻串流 LLM 的回答和行內 citation。生成後的查核放在背景 task 執行，完成後即時在畫面上標示通過查核的 citation。

---
## **Conversation Memory vs. Source Context Isolation**

在文件 notebook 裡多輪對話，如果把之前的對話和原始來源混在一起，品質很容易變差。

**兩個分開的 memory buffer：**

* 在 prompt payload 裡維持兩條獨立的 context：
  1. **來源 context**：乾淨、不會變動的檢索 chunk / 文件。
  2. **對話歷史**：之前對話的壓縮摘要 + 最近 N 組原始訊息。
* 檢索時不要讓對話歷史污染 vector query 字串：一律先用 standalone query transformer 改寫 query。

---
# architect

```text
[ Document Uploaded ]
          |
    ┌─────┴─────┐
    ▼           ▼
[ Store Parent Chunks ]   [ Vectorize Child Chunks ]
(KV/Document Store)       (Vector Database)
    |                           |
    └─────────┬─────────────────┘
              |
    (Wait for User Query...)
              |
    [ User Prompt Sent ]
              |
    [ Read Active Selected Doc IDs (N) ]
              |
    ┌─────────┼─────────┐
    ▼         ▼         ▼
(N = 1)   (N = 2–10)  (N = 10+)
Fetch Child ->  Fetch Child ->  Fetch Child ONLY /
Expand to Parents  Fetch Paragraphs  Summary Chunks
```

使用者會陸續上傳文件（今天 1 份、明天 5 份，直到系統上限），所以 ingestion 引擎**不能假設事先知道最後有幾份文件**。

要處理這種情況，又不用重新 index 舊檔案或影響效能，做法是把兩件事分開：
- **資料 ingestion**：靜態，只寫一次
- **執行檢索**：動態，在 query time 決定

以下是管理動態上傳的架構：

---
## **1. At Ingestion Time: Immutable & Standardized Chunking**

文件上傳時，獨立處理，不受其他文件影響。不管是第 1 份還是第 50 份都一樣。

---
### **A. Tag Every Vector with Universal Metadata**

每個 vector 都用同一套 schema 儲存，才能依 tenant 和多個檔案過濾。

```jsonc
{
  "id": "vector_99812",
  "values": [0.012, -0.453, "..."],
  "metadata": {
    "user_id": "usr_456",
    "notebook_id": "nb_88",
    "document_id": "doc_102",
    "parent_id": "parent_doc_102_sec3",
    "chunk_type": "child", // "child", "parent", or "summary"
    "token_count": 256
  }
}
```

---
### **B. Index Hierarchically (Parent-Child Strategy)**

不要只存一種 chunk size。上傳時，用**多種解析度**儲存文件：

* **Child vectors**：小 chunk（100–250 tokens），embed 進 vector DB，用於精準檢索。
* **Parent chunks**：中型段落（500–1000 tokens），存在 document / KV store，提供較深的 context。
* **文件摘要**：上傳時產生的高層次摘要 chunk，標上 chunk_type: "summary"。

**關鍵規則**：Ingestion 是 **idempotent（冪等）** 的。Vector 只寫一次；使用者新增文件時，不會重新 embed 或重新切舊文件。

---
## **2. At Query Time: Dynamic Runtime Adaptation**

Index 不變，**會調整的是 query pipeline**：依使用者按下「Enter」那一刻 notebook 的狀態決定。

---
### **Step 1: Detect Notebook State**

讀取前端的狀態：

1. $N$ = 使用者**目前勾選**幾個來源。
2. $T$ = LLM 目前的 prompt token 上限（例如 128k 或 1M context window）。

```python
active_doc_ids = get_user_selected_doc_ids() # e.g., ["doc_1", "doc_5", "doc_12"]
active_doc_count = len(active_doc_ids)
```

---
### **Step 2: Dynamically Route Retrieval Strategy**

因為事先用階層式 chunk 建好 index，query time 可以依 $N$ 立刻換檢索策略：

#### **Case A：勾選單一文件（$N = 1$）**

* **策略**：重深度的檢索。
* **檢索目標**：先取排名最前的 child chunk，再立刻換成它們的 **parent chunk**，或讀整節。
* **Query payload：**

```python
filter = {"notebook_id": "nb_88", "document_id": active_doc_ids[0]}
top_k = 5
# Fetch parent chunks for deep analysis
```

#### **Case B：勾選中等數量（$N = 2 \text{ to } 10$）**

* **策略**：平衡的精準 RAG。
* **檢索目標**：取排名最前的 child chunk，再取前後相鄰的段落，並按比例分配預算（$Top\_K \text{ per doc} = \frac{\text{Total Context Budget}}{N}$）。
* **Query payload：**

```python
filter = {
    "notebook_id": "nb_88",
    "document_id": {"$in": active_doc_ids},
    "chunk_type": "child"
}
top_k = 15 # Spread across active sources
```

#### **Case C：勾選大量文件（$N = 10 \text{ to } 50+$）**

* **策略**：重廣度，搜尋摘要或片段。
* **檢索目標**：$N$ 很大時，先取**文件摘要**，找出哪些文件相關；或只取小的 child 片段，不展開 parent。
* **Query payload：**

```python
# Optional Stage 1: Search ONLY summary chunks across all 50 docs
filter = {
    "notebook_id": "nb_88",
    "document_id": {"$in": active_doc_ids},
    "chunk_type": "summary"
}
```

---
## **Summary Architecture**

```text
                      [ Document Uploaded ]
                                │
                  ┌─────────────┴─────────────┐
                  ▼                           ▼
        [ Store Parent Chunks ]      [ Vectorize Child Chunks ]
        (KV/Document Store)           (Vector Database)
                  │                           │
                  └─────────────┬─────────────┘
                                │
                    (Wait for User Query...)
                                │
                    [ User Prompt Sent ]
                                │
               [ Read Active Selected Doc IDs (N) ]
                                │
    ┌───────────────────────────┼───────────────────────────┐
    ▼                           ▼                           ▼
(N = 1)                     (N = 2–10)                  (N = 10+)
Fetch Child ->              Fetch Child ->              Fetch Child ONLY /
Expand to Parents           Fetch Paragraphs            Summary Chunks
```

把儲存和執行分開之後：

1. **上傳又快又便宜**：不用管總共有幾個檔案。
2. **Query 準確**：token 分配會依目前勾選的檔案數即時調整。
