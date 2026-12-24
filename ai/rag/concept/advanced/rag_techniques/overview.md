---
title: RAG Techniques — Concept Map
aliases: [RAG concept map, RAG techniques overview]
tags: [rag, overview]
created: 2026-08-17
related:
  - "[[summary]]"
  - "[[README]]"
---
# RAG Techniques — Concept Map

> [!summary] TL;DR
> - 每個 RAG 技巧可以依「作用在哪個時期」分類：**chunking / ingestion**（建索引前，每份文件做一次）、**retrieval**（每個 query 都做），或**兩者都有**。
> - Ingestion 時期的工作改變「資料怎麼存」，成本付一次；retrieval 時期的工作改變「怎麼搜、怎麼組 prompt」，每個 request 都付。
> - 原 concept map 的 11 個概念中，4 個有完整筆記、2 個只被其他筆記部分涵蓋、5 個還沒寫；沒寫和部分涵蓋的都列在 [README.md](README.md) 的「尚未撰寫」。另外 contextual retrieval、adaptive splitter 不在原 concept map 裡，但有筆記。

> [!info] 查證
> - 查證日期：2026-10-16。本篇是分類整理，沒有需要實測的 code；分類是原筆記的設計判斷。

---
## 1. 分類圖

### 1.1 圖解

每個技巧放在它作用的時期；顏色代表本資料夾的筆記狀態：

```mermaid
flowchart LR
    subgraph ING["Ingestion：每份文件一次"]
        AS["Adaptive splitter<br>chunking/02"]
        CR["Contextual retrieval<br>contextual-retrieval/"]
        AM["Attribution metadata pipeline"]
    end
    subgraph BOTH["兩者都有"]
        HI["Hierarchical / summary indexing"]
        AF["Active-source vector filtering"]
        EV["RAG evaluation framework"]
    end
    subgraph RET["Retrieval：每個 request"]
        QR["Query routing<br>routing/01–03"]
        QT["Query transformation<br>query-transformation/01–02"]
        HS["Hybrid search & reranking<br>hybrid-search/、reranking/"]
        SA["State-aware context allocation<br>部分見 production-patterns/01"]
        PE["Prompt efficiency & memory<br>prompt-caching/"]
        CC["Citation constraints & post-verification<br>部分見 production-patterns/02"]
        ST["Studio / artifact generation"]
    end
    ING --> BOTH --> RET
    classDef done fill:#d4edda,stroke:#2e7d32,color:#1b1b1b
    classDef partial fill:#fff3cd,stroke:#b8860b,color:#1b1b1b
    classDef todo fill:#eeeeee,stroke:#9e9e9e,color:#555555
    class AS,CR,QR,QT,HS,PE done
    class SA,CC partial
    class AM,HI,AF,EV,ST todo
```

- 綠色：有完整筆記；黃色：只被其他筆記部分涵蓋；灰色：還沒寫（列在 [README.md](README.md)「尚未撰寫」）。
- Contextual retrieval 和 adaptive splitter 不在原 concept map 裡，但本資料夾有筆記，見 <u>Section 2</u> 表格最後兩列。

---
## 2. 對照表

### 2.1 每個概念的類別與重點

| 概念 | 類別 | 重點與理由 | 筆記 |
| :-- | :-- | :-- | :-- |
| **Hybrid search & reranking** | Retrieval | query 時同時搜 dense / sparse 表示，再重排候選 | [hybrid-search/](hybrid-search/01-dense-vs-sparse-bm25.md)、[reranking/](reranking/01-cross-encoders-and-rerankers.md) |
| **Query transformation**（HyDE、sub-query decomposition） | Retrieval | 在打索引之前修改或擴充使用者的 query，不影響文字怎麼存 | [query-transformation/](query-transformation/01-hyde.md) |
| **Hierarchical / summary indexing** | 兩者 | Ingestion：預先算好摘要、地圖、parent / child 節點。Retrieval：依 query 動態路由到摘要或細節節點 | 尚未撰寫 |
| **Active-source vector filtering** | 兩者 | Ingestion：在 vector payload 加 metadata（`document_id`）。Retrieval：依目前 UI 狀態對 store 執行 JSON pre-filter | 尚未撰寫 |
| **State-aware context allocation** | Retrieval | 依 UI 選取狀態，動態決定檢索 context 怎麼組進 prompt 的 token 預算 | 部分見 [production-patterns/01](production-patterns/01-context-window-management.md) |
| **Prompt efficiency & memory management**（prompt caching、isolation） | Retrieval | 在模型執行期間管理 context window、prompt 結構與 provider 的 token cache | [prompt-caching/](prompt-caching/01-radix-tries-and-caching.md)、[production-patterns/01](production-patterns/01-context-window-management.md) |
| **Attribution metadata pipeline** | Chunking → vector store | 純 ingestion 工作：把文字切成結構化 chunk、綁定精確的行號 / 頁碼 offset、把 JSON metadata 寫進 DB payload | 尚未撰寫 |
| **Citation constraints & post-verification** | Retrieval | 生成時的 prompt 約束，以及生成中 / 生成後的後處理步驟 | 部分見 [production-patterns/02](production-patterns/02-asynchronous-verification-updates.md) |
| **Query routing / agentic RAG** | Retrieval | 在檢索之前或之上的 orchestration 層，決定 query 的路徑（跳過搜尋 / 多步 agent / 標準 RAG） | [routing/](routing/00-cascade-routing.md)（cascade：rule-based → semantic → agentic） |
| **Studio / artifact generation** | Retrieval | 下游的應用功能，用檢索到的 chunk 產生特定格式的輸出 | 尚未撰寫 |
| **RAG evaluation framework**（RAGAS / TruLens） | 兩者 | 評估 **retrieval**（context recall、context precision）以及 **generation / chunking**（faithfulness、answer relevance） | 尚未撰寫 |
| Contextual retrieval | Ingestion | embedding / 建索引前，把全文 context prepend 到每個 chunk | [contextual-retrieval/](contextual-retrieval/01-concept.md) |
| Adaptive splitter | Chunking | 依格式 / 語言路由到不同切法 | [chunking/02](chunking/02-adaptive-splitter.md) |

---
## Self-Test

1. Ingestion 時期和 retrieval 時期的技巧，成本結構有什麼不同？
2. 為什麼 hierarchical indexing 被歸為「兩者都有」？
3. Query transformation 會不會影響文字在索引裡怎麼存？

<details>
<summary>答案</summary>

1. Ingestion 時期每份文件付一次成本，之後每次查詢都受益；retrieval 時期每個 request 都要付。
2. 摘要、parent / child 節點要在 ingestion 時預先算好；query 時又要動態決定走摘要還是細節節點。
3. 不會，它只修改或擴充 query 本身。

</details>
