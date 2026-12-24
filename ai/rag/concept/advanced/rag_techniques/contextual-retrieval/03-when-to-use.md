---
title: 該用 Contextual Retrieval / Hybrid Search 嗎？（決策矩陣與 runtime gating）
aliases: [contextual retrieval vs hybrid search, runtime gating, RAG decision matrix]
tags: [rag, contextual-retrieval, hybrid-search, reranking, decision]
created: 2026-08-17
related:
  - "[[01-concept]]"
  - "[[01-dense-vs-sparse-bm25]]"
  - "[[01-cross-encoders-and-rerankers]]"
  - "[[03-agentic-routing]]"
---
# 該用 Contextual Retrieval / Hybrid Search 嗎？

> [!summary] TL;DR
> - 兩者是**互補的不同層**：contextual retrieval 是 ingestion 時的資料加工（改變「怎麼存」）；hybrid search 是 retrieval 時的搜尋架構（改變「怎麼搜」）。
> - 決策只看兩個問題：**chunk 單獨看會失去意義嗎？**（→ contextual retrieval）**使用者需要精確比對詞彙嗎？**（→ hybrid search）兩個都是 → Gold Standard 組合。
> - 部署前要把所有模式都接好（雙索引、reranker、預設參數）；**每個 request 在 runtime 決定要跑哪些步驟**：小文件直接塞進 prompt、候選很少就跳過 rerank。
> - 原筆記的 gating 規則和表格有兩處互相矛盾（N > 1 vs N > 3；大文件用不用 hybrid），本篇以 code 的實際行為為準，用 stub 跑過一次產生決策表（**實測**）。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4。
> - <u>Section 4</u> 的 gating code 是偽代碼（`vector_db`、`reranker` 是假設的介面），用 stub 函式跑過分支邏輯；`8000` tokens、`>3` 文件等門檻是原筆記的設計值，不是量測出來的最佳值。
> - 「~35–50% retrieval failure 下降」改為 Anthropic 原文的 35% / 49% / 67%（見 [01-concept.md](01-concept.md)）。
> - 延遲數字（200–500 ms、50–150 ms）來自原筆記，**未實測**。

---
## 1. 決策矩陣

### 1.1 判斷流程

```mermaid
flowchart TD
    Q1{"chunk 單獨看會失去意義嗎？<br>例：The company's revenue grew by 18% in Q2"}
    Q1 -->|"是"| Q2a{"使用者會搜精確詞彙嗎？<br>例：JIRA-4802、Error 0x80070005"}
    Q1 -->|"否"| Q2b{"使用者會搜精確詞彙嗎？"}
    Q2a -->|"是"| A["Contextual Retrieval + Hybrid Search<br>（Gold Standard）<br>例：產品技術手冊，內文寫 the platform，<br>使用者同時搜概念和錯誤代碼"]
    Q2a -->|"否"| B["Contextual Retrieval + Vector Search<br>例：法律合約、會議逐字稿，<br>通篇 the company，問題都是概念型"]
    Q2b -->|"是"| C["Hybrid Search（Dense + BM25）<br>例：IT KB 短文章，<br>使用者搜 SKU-9941"]
    Q2b -->|"否"| D["Standard Vector Search<br>例：客服 FAQ bot，<br>每則 Q&A 自成一體"]
```

例子取自 <u>Section 2.2</u>、<u>Section 3.2</u>、<u>Section 2.3</u>、<u>Section 3.3</u> 列的情境。

---
### 1.2 對照表

| 架構 | 適用情境 | 主要代價 |
| :-- | :-- | :-- |
| 只用 Contextual Retrieval | 文件大量使用代名詞、隱含 context，但想維持 **vector-only** 的資料庫架構 | ingestion 時 LLM 成本 / 延遲較高；仍會漏掉精確字串比對 |
| 只用 Hybrid Search | chunk 本身已經相當獨立，但使用者同時用模糊概念和精確 ID / keyword 搜尋 | 資料庫變複雜：要維護 lexical + vector 兩套索引和 fusion 演算法 |
| Contextual Retrieval + Hybrid Search | 長篇複雜文件，且使用者同時需要概念理解和精確詞彙 | 準確度最好（Anthropic：top-20 failure rate −49%，再加 rerank −67%），ingestion 成本最高 |

---
## 2. 什麼時候用 Contextual Retrieval

### 2.1 這個技術在解決什麼

當 chunk 有 **semantic isolation（語意孤立）**：人或 AI 單獨讀一個 chunk，看不出它屬於哪份文件、哪個實體、哪個日期或主題。

---
### 2.2 適合的情境

- **敘事型、連續的文件**：長 PDF、財報、法律合約、法規文件、會議逐字稿。專有名詞（「ACME Corp」「Project Titan」）只在開頭出現一次，之後都用「the company」「the platform」「the target」。
- **Codebase 與 API 文件**：code block 或函式說明引用了變數，卻沒顯示 module / class import 或完整 namespace。
- **多主題的長文件**：一份 50 頁文件涵蓋 10 條產品線，「Pricing」那一節的每段不會重複寫出產品名。

---
### 2.3 什麼時候跳過

- **原子化、自成一體的語料**：短 Q&A、單一主題的 KB 文章、微網誌，每個 chunk 本來就有完整 context。
- **ingestion 延遲 / 成本限制嚴格**：每小時要 ingest 數百萬個 chunk，負擔不起每個 chunk 一次 LLM 呼叫。

---
## 3. 什麼時候用 Hybrid Search

### 3.1 這個技術在解決什麼

使用者的 query 是**混合意圖**：有人用概念搜，有人用精確詞彙搜。Dense vector 擅長前者，BM25 擅長後者（機制見 [hybrid-search/01](../hybrid-search/01-dense-vs-sparse-bm25.md)）。

---
### 3.2 適合的情境

- **技術、醫療、企業資料**：同時有概念查詢（「How do I reset my credentials?」）和精確識別碼（`Error 0x80070005`、`JIRA-4802`、`SKU-9941`）。
- **領域縮寫與術語**：query 含有通用 embedding model 訓練時沒看過的內部代號或罕見縮寫。
- **vector search 會漏掉高精準匹配時**：dense vector 把概念映射到語意區域，偶爾會選「語意相近的泛泛文字」而漏掉精確 keyword 命中。

---
### 3.3 什麼時候跳過

- **純概念型知識庫**：回答口語化問題的客服 bot，沒有料號或需要精確比對的字串。
- **想保持基礎架構簡單**：只要 vector 資料庫，不想維護、調整 sparse 索引（BM25）或 rank fusion 權重。

---
## 4. Runtime gating：每個 request 決定跑哪些步驟

### 4.1 為什麼要動態決定

整條 pipeline（hybrid search → RRF → rerank）不是每次都划算。使用者只選了一份 2,000 tokens 的 PDF 時，跑檢索只是多花延遲；候選只剩 2–3 個時，rerank 沒有東西可以重排。

---
### 4.2 部署前要先準備好的（靜態基礎設施）

1. **雙索引**：ingestion 時同時建 dense vectors（語意）和 BM25 tokens（keyword）。
2. **Reranker 可用**：cross-encoder endpoint 或已載入記憶體的本地模型，隨時能接收候選清單。
3. **預設設定**：預設 top-K、權重（例如 0.7 vector / 0.3 BM25）、最大 token 限制。

---
### 4.3 Gating code（偽代碼）

```python
def execute_rag_pipeline(query: str, active_doc_ids: list[str], user_latency_pref: str = "balanced"):
    # Rule 1：只選了 1 份小文件 → 整份直接送進 prompt
    if len(active_doc_ids) == 1 and get_doc_tokens(active_doc_ids[0]) <= 8000:
        return get_raw_document_text(active_doc_ids[0])

    # Rule 2：query 含精確識別碼（ERR_404、Part #123）→ 需要 BM25
    has_exact_identifiers = contains_code_or_sku(query)

    # Step 1：產生候選
    if has_exact_identifiers or len(active_doc_ids) > 3:
        candidates = vector_db.hybrid_search(query, doc_ids=active_doc_ids, top_k=50)
    else:
        candidates = vector_db.vector_search(query, doc_ids=active_doc_ids, top_k=20)

    # Rule 3：候選太少、或使用者要求極低延遲 → 跳過 rerank
    if len(candidates) <= 3 or user_latency_pref == "ultra_fast":
        return candidates[:3]

    # Step 2：rerank
    return reranker.rank(query=query, documents=candidates, top_n=5)
```

---
### 4.4 圖解：Section 4.5 的 7 個情境各走哪條路

```mermaid
flowchart TD
    S["request"] --> R1{"Rule 1<br>只選 1 份文件且 ≤ 8000 tokens？"}
    R1 -->|"是：1 small doc"| FULL["整份文件直接放進 prompt<br>不檢索、不 rerank"]
    R1 -->|"否"| R2{"query 有精確識別碼<br>或文件多於 3 份？"}
    R2 -->|"否：1 huge book<br>2 docs, concept query"| DENSE["dense top_k=20"]
    R2 -->|"是：4 docs, concept query<br>2 docs, error code<br>4 docs, ultra_fast"| HYB["hybrid top_k=50"]
    DENSE --> R3{"Rule 3<br>候選 ≤ 3 或 ultra_fast？"}
    HYB --> R3
    R3 -->|"是：2 docs, error code（候選少）<br>4 docs, ultra_fast"| CUT["直接取前 3 筆<br>跳過 rerank"]
    R3 -->|"否：其餘情境"| RR["rerank top_n=5"]
```

- 「2 docs, error code」走哪條要看候選數：命中少就跳過 rerank，命中多（`many hits`）就 rerank。
- 只有 Rule 1 會完全不檢索；其他情境至少跑 dense。

---
### 4.5 實測：用 stub 跑出來的決策表

把 `get_doc_tokens`、`contains_code_or_sku`（regex `\b[A-Z]{2,}[-_]?\d+\b|#\d+`）換成 stub，並直接指定候選數量，跑出每個情境走哪條路：

```text
1 small doc                      -> full doc pass-through (no search, no rerank)
1 huge book                      -> dense top_k=20 -> rerank top_n=5
2 docs, concept query            -> dense top_k=20 -> rerank top_n=5
4 docs, concept query            -> hybrid top_k=50 -> rerank top_n=5
2 docs, error code               -> hybrid top_k=50 -> candidates[:3] (skip rerank)
2 docs, error code, many hits    -> hybrid top_k=50 -> rerank top_n=5
4 docs, ultra_fast               -> hybrid top_k=50 -> candidates[:3] (skip rerank)
```

整理成表：

| 情境 | Hybrid Search？ | Rerank？ | 理由 |
| :-- | :-- | :-- | :-- |
| 1 份小文件（≤ 8000 tokens） | ❌ | ❌ | 整份放得進 context，檢索只會多花延遲 |
| 1 份很大的文件 / 書 | ❌（只用 dense） | ✅ | 文件內深度檢索，rerank 找出正確章節 |
| 2–3 份文件、概念型 query | ❌（只用 dense） | ✅ | 搜尋範圍不大，沒有精確詞彙需求 |
| 超過 3 份文件 | ✅ | ✅ | 搜尋範圍大，需要 BM25 + vector，rerank 降噪 |
| 精確詞彙 / 錯誤代碼 | ✅ | 視候選數量：≤ 3 就跳過 | BM25 抓精確 token；候選少時 rerank 沒有重排效益 |
| 使用者要求 `ultra_fast` | 依上面規則 | ❌ | 延遲預算優先 |

> [!note] 和原筆記的差異
> 原筆記的文字規則寫「N > 1 份文件就跑 full hybrid + rerank」，表格卻寫「N > 3」，code 也是 `> 3`。這裡以 code 為準：2–3 份文件且沒有精確識別碼時，只跑 dense + rerank。

---
### 4.6 延遲與「Lost in the Middle」（未實測）

原筆記給的估計：

- 對一份已經放得進記憶體的文件跑檢索，約多 200–500 ms，沒有收益。
- 對 2–3 個 chunk 跑 cross-encoder rerank，約多 50–150 ms，沒有重排效益。
- 候選很多（10–50+）時會遇到「Lost in the Middle」：模型容易忽略放在 context 中段的資訊（Liu et al., 2023，*Lost in the Middle: How Language Models Use Long Contexts*）。reranker 把 top 50 壓到最相關的 top 5，可以減輕這個問題。

---
## Self-Test

1. Contextual retrieval 和 hybrid search 分別作用在哪一層？為什麼說它們互補？
2. 決策矩陣只看哪兩個問題？
3. 一份 300k tokens 的書、概念型 query，依本篇的 gating code 會走哪條路？
4. 為什麼候選 ≤ 3 時要跳過 rerank？
5. 部署前一定要準備好哪三樣東西，runtime gating 才能運作？

<details>
<summary>答案</summary>

1. Contextual retrieval 是 ingestion 時改變「怎麼存」；hybrid search 是 retrieval 時改變「怎麼搜」。一個補 chunk 缺的 context，一個補 dense vector 抓不到的精確詞彙，可以疊加。
2. chunk 單獨看會不會失去意義；需不需要精確比對詞彙。
3. 不符合 Rule 1（超過 8000 tokens）、沒有精確識別碼、只有 1 份文件（不 > 3）→ dense top_k=20 → 候選 > 3 → rerank top_n=5。
4. 只有 2–3 個候選時，rerank 幾乎沒有重排空間，卻要多付 cross-encoder 的延遲。
5. 雙索引（dense + BM25）、可用的 reranker、預設參數（top-K、權重、token 限制）。

</details>
