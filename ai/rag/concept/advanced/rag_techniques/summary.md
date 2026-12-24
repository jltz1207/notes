---
title: RAG Techniques — 總結
aliases: [RAG techniques summary, RAG pipeline 總覽]
tags: [rag, summary, pipeline]
created: 2026-08-17
related:
  - "[[overview]]"
  - "[[README]]"
---
# RAG Techniques — 總結

> [!summary] TL;DR
> - 這些技巧不互斥，而是疊在 pipeline 的不同階段：**ingestion**（adaptive splitter、contextual retrieval、雙索引）→ **query time**（routing → query transformation → hybrid search → rerank → context 預算 → 生成 + prompt caching → 背景查核）。
> - 標成 `[Good Practice]` 的四個：hybrid search、contextual retrieval、retrieve-then-rerank、adaptive splitter。**Contextual retrieval + hybrid search** 是 Gold Standard（Anthropic：top-20 failure rate −49%，加 rerank −67%）。
> - 2026-10-16 重新查證後，最重要的幾個修正：LangChain BM25 預設不做任何正規化、中文完全失效；reranker 分數是 sigmoid 不是 softmax，而且小模型會排錯；原 token counter 靜默丟掉對話歷史；`langchain.retrievers` 在 LangChain 1.x 已不存在。完整清單見 <u>Section 5</u>。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-core 1.6.11、langchain-classic 1.0.8、langchain-community 0.4.2、langchain-text-splitters 1.1.3、rank-bm25 0.2.2、FlashRank 0.2.10、tiktoken 0.14.0、fastembed 0.9.0。
> - 本篇是彙整，數字都來自各篇筆記的實測或引用；來源見各列連結。

---
## 1. 技巧比較表

### 1.1 對照

| 技巧 | 階段 | 解決的問題 | 核心機制 | 成本 / 延遲取捨 |
| :-- | :-- | :-- | :-- | :-- |
| **Adaptive splitter** | Ingestion — chunking | `RecursiveCharacterTextSplitter` 在中文詞中間硬切、把 Markdown 標題和內文拆開、把 Python function 切斷 | 依格式 / 語言路由；遞迴：Markdown 先按結構切，每個 leaf section 再偵測語言 | router 延遲可忽略，只在 ingestion。見 [chunking/02](chunking/02-adaptive-splitter.md) |
| **Contextual retrieval** | Ingestion — context injection | chunk 失去全文 context（「the company」「it」），embedding 和 BM25 都不知道在講什麼 | 建索引前用 LLM 為每個 chunk 產生 50–100 tokens 的 context 並 prepend，dense 和 BM25 都吃合併字串 | 每個 chunk 一次 LLM 呼叫，成本隨語料線性成長；搭配 prompt caching 約每百萬 document tokens $1.02（Anthropic）。見 [contextual-retrieval/01](contextual-retrieval/01-concept.md) |
| **Hybrid search** | Retrieval — recall | dense 抓不到精確 token、ID、錯誤代碼；BM25 抓不到改寫和意圖 | dense（bi-encoder cosine）+ sparse（BM25 inverted index + WAND）平行檢索，RRF 合併 | 兩套索引 + fusion；查詢仍是毫秒級。見 [hybrid-search/01](hybrid-search/01-dense-vs-sparse-bm25.md) |
| **Reranking（retrieve-then-rerank）** | Retrieval — precision | 初步排序只是大致正確，bi-encoder 沒讓 query 和 document 互相 attend | cross-encoder 把 `[query + document]` 一起送進 transformer，每對算 logit → sigmoid 分數 | 無法預先計算，每對都要跑一次 transformer，只對 top ~30–50 執行。見 [reranking/01](reranking/01-cross-encoders-and-rerankers.md) |
| **HyDE** | Retrieval — query transformation | 短而模糊的問題和長篇 chunk 在 embedding 空間距離遠 | LLM 先寫一段假設答案，embed 它去搜尋 | 多一次 LLM 呼叫（原筆記估 300–800 ms）；私有知識會讓幻覺帶偏搜尋。見 [query-transformation/01](query-transformation/01-hyde.md) |
| **Sub-query decomposition** | Retrieval — query transformation | 多面向問題的單一 embedding 變成多個概念的平均 | LLM 拆成獨立、已解析代名詞的子查詢 → 平行檢索 → 去重 / rerank / bucket allocation | 多一次拆解呼叫；N 個子查詢平行（總延遲 = 最慢的那個）；外加合併 / rerank。見 [query-transformation/02](query-transformation/02-sub-query-decomposition.md) |
| **Agentic routing** | Pre-retrieval — orchestration | 不是每個 query 都需要同一條 pipeline | 便宜快速的 LLM（前面先擋一層 deterministic 規則）分類成 `DIRECT_LLM` / `SPARSE_ONLY` / `HYBRID_SEARCH` / `FULL_PIPELINE`，強制 structured output | 每個 request 多一次 LLM 呼叫（原筆記估 100–500 ms），除非被規則短路。見 [routing/03](routing/03-agentic-routing.md) |
| **Prompt caching** | Generation — LLM 呼叫層 | 每一輪重送同樣的 system prompt / tool schema / 歷史，重算相同 token 的 attention | Inference server 把 token prefix 對應到 GPU 上的 KV block（radix tree / block hash），命中時跳過那些 token 的 prefill | 寫入 cache 要多付（Claude：5 分鐘 TTL 1.25×、1 小時 2×），讀取約 0.1×；第二次命中就回本。只對**完全相同的 prefix** 有效。見 [prompt-caching/01](prompt-caching/01-radix-tries-and-caching.md) |
| **Context window management** | Generation — prompt 組裝 | 檢索 context + 歷史 + system prompt + 輸出保留超過上限 | upstream（token 預算檢索、chunk 大小、壓縮、rerank、parent-child）+ midstream（各元件分配預算）+ downstream（送出前 tokenizer 檢查） | 避免硬性失敗；取捨在於先犧牲誰：歷史、檢索 context、還是候選數量。見 [production-patterns/01](production-patterns/01-context-window-management.md) |
| **Asynchronous verification updates** | Post-generation — 服務層 | 等 fact-check 跑完才顯示，讓整條 pipeline 感覺很慢 | 答案立刻以「未驗證」狀態串流；背景查核完成後透過 SSE / WebSocket 更新 citation 徽章 | 感知延遲降到只剩生成（模擬：第一個字 3.0 s → 0.5 s），總運算不變。見 [production-patterns/02](production-patterns/02-asynchronous-verification-updates.md) |

---
## 2. 組合使用：完整 pipeline

### 2.1 圖解

一個 request 的完整生命週期：

```mermaid
flowchart TD
    subgraph ING["INGESTION（離線，每份文件一次）"]
        RD["Raw document"] --> AS["Adaptive splitter<br>依格式 / 語言路由"]
        AS --> CRT["Contextual retrieval<br>LLM 補上全文 context"]
        CRT --> DIW["Dual index write<br>dense vector store + BM25 index"]
    end
    subgraph QT["QUERY TIME（線上，每個 request）"]
        UQ["User query"] --> AR["Cascade routing<br>規則 → semantic → LLM classifier"]
        AR -->|DIRECT_LLM| GEN
        AR -->|"需要檢索"| QTR["Query transformation（視情況）<br>HyDE 或 sub-query decomposition"]
        QTR --> HS["Hybrid search（recall）<br>dense + BM25，RRF 合併"]
        HS --> RR["Reranking（precision）<br>top ~50 → top 3–5"]
        RR --> CW["Context window management<br>各元件 token 預算"]
        CW --> GEN["Generation<br>prompt caching 重用固定 prefix"]
        GEN --> AV["Asynchronous verification<br>先串流，背景查核更新徽章"]
    end
    DIW -.-> HS
```

- 上半（ingestion）每份文件只跑一次，下半（query time）每個 request 都跑；兩邊只在 index 相接。
- 被判成 `DIRECT_LLM` 的 query 會跳過整段檢索，直接到 Generation。
- 查核（Asynchronous verification）放在串流之後，不會拖慢第一個字。

---
### 2.2 哪些一直開、哪些看情況

- **一直開、成本低**：routing 的 deterministic 規則層（regex，實測約 0.85 µs，見 [routing/01](routing/01-rule-based-routing.md)）；prompt caching（放對位置時讀取很便宜，但寫入有加價，prefix 不固定時反而多付錢）。
- **Ingestion 時一次性投資**：adaptive splitter、contextual retrieval，成本每份文件付一次。
- **Runtime 動態判斷**：query transformation、hybrid search、reranking，見 <u>Section 3.3</u>。連兩個字的問候語都跑完整三步是在浪費延遲。

---
## 3. `[Good Practice]` 與決策

### 3.1 原筆記標記的 Good Practice

除非有特定限制，否則預設就該優先考慮的做法：

- **Hybrid search** — [hybrid-search/01](hybrid-search/01-dense-vs-sparse-bm25.md)
- **Contextual retrieval** — [contextual-retrieval/01](contextual-retrieval/01-concept.md)
- **Retrieve-then-rerank** — [reranking/01](reranking/01-cross-encoders-and-rerankers.md)
- **Adaptive splitter** — [chunking/02](chunking/02-adaptive-splitter.md)

**Contextual retrieval + hybrid search** 在 [contextual-retrieval/03](contextual-retrieval/03-when-to-use.md) 被稱為 Gold Standard：適合同時「chunk 脫離上下文就沒意義」且「需要精確比對詞彙」的文件。

---
### 3.2 決策矩陣（濃縮版）

| chunk 脫離上下文就失去意義？ | 需要精確比對詞彙？ | 建議 |
| :-- | :-- | :-- |
| 是 | 是 | Contextual retrieval + hybrid search（Gold Standard） |
| 是 | 否 | Contextual retrieval + vector search |
| 否 | 是 | Hybrid search（dense + BM25） |
| 否 | 否 | 標準 vector search |

---
### 3.3 Runtime gating（stub 實測的決策表，完整版見 [contextual-retrieval/03](contextual-retrieval/03-when-to-use.md) Section 4）

| 情境 | Hybrid search？ | Rerank？ |
| :-- | :-- | :-- |
| 1 份小文件（≤ 8000 tokens） | ❌ | ❌，整份直接送進 prompt |
| 1 份很大的文件 / 書 | ❌（只用 dense） | ✅ |
| 2–3 份文件、概念型 query | ❌（只用 dense） | ✅ |
| 超過 3 份文件 | ✅ | ✅ |
| 精確詞彙 / 錯誤代碼 | ✅ | 候選 ≤ 3 就跳過 |

---
## 4. Production pattern

### 4.1 讓 pipeline 在正式產品跑得動

著重成本、延遲和使用者感知的即時性，而不是檢索準確度本身：

- **Token 預算紀律**（[production-patterns/01](production-patterns/01-context-window-management.md)）：把 context window 當成嚴格分配的預算，一定要幫 `max_tokens` 留位置；用目標模型的 tokenizer 計算。
- **動態 pipeline 開關**（[contextual-retrieval/03](contextual-retrieval/03-when-to-use.md)）：要不要跑檢索、hybrid、rerank，在 request 當下依文件數量、token 大小、query 型態決定。
- **Prompt caching 當預設**（[prompt-caching/01](prompt-caching/01-radix-tries-and-caching.md)）：長篇固定的 system prompt、tool schema、多輪歷史最值得快取；固定內容放前面，時間戳等變動內容放在最後一個 breakpoint 之後。原筆記說「cache hit rate 經常超過 90%」是經驗說法，未實測。
- **感知延遲和實際運算解耦**（[production-patterns/02](production-patterns/02-asynchronous-verification-updates.md)）：不影響「現在顯示內容是否正確」的工作（fact-check、citation 驗證）放到背景，不要擋住第一個 token。
- **Orchestration 用輕量模型**（[routing/03](routing/03-agentic-routing.md)）：路由 / 分類不要用主力模型；用小模型、強制 structured output，deterministic 規則放在 LLM 前面，而且規則要考慮中文。

---
## 5. 重新查證後的修正重點

### 5.1 實測推翻或收窄的說法

| 原說法 | 實測結果 | 筆記 |
| :-- | :-- | :-- |
| 1000 字中文 chunk 可能變 2000 tokens | `cl100k_base` 1127、`o200k_base` 718 tokens；倍數依 tokenizer 而定 | [chunking/01](chunking/01-cjk-basics.md) <u>Section 3</u> |
| 「中」= `U+4E00`、`E4 B8 80` | 那是「一」；「中」= `U+4E2D`、`E4 B8 AD` | [chunking/01](chunking/01-cjk-basics.md) <u>Section 1.3</u> |
| （未提）| `MarkdownHeaderTextSplitter` 會 `strip()` 每一行，code 縮排消失 | [chunking/02](chunking/02-adaptive-splitter.md) <u>Section 3.3</u> |
| BM25 前處理會轉小寫、stemming | LangChain `BM25Retriever` 預設只有 `split()`；中文整句一個 token | [hybrid-search/01](hybrid-search/01-dense-vs-sparse-bm25.md) <u>Section 4</u> |
| BM25 IDF 用 Lucene 公式 | `rank_bm25` 沒有 `+1`，半數文件出現的詞 IDF = 0，更多則為負 | [hybrid-search/01](hybrid-search/01-dense-vs-sparse-bm25.md) <u>Section 4.3</u> |
| `from langchain.retrievers import EnsembleRetriever` | LangChain 1.4.6 `ModuleNotFoundError`，改用 `langchain_classic` | [hybrid-search/03](hybrid-search/03-hybrid-code-example.md) <u>Section 3</u> |
| Contextual retrieval 降低 ~35–50% 失敗率 | Anthropic：−35%（embedding）、−49%（+BM25）、−67%（+rerank），指標是 top-20 failure rate | [contextual-retrieval/01](contextual-retrieval/01-concept.md) |
| Reranker 用 softmax 正規化 | 每對各自 sigmoid，分數不加總為 1；同一對分數會隨同批候選浮動 | [reranking/01](reranking/01-cross-encoders-and-rerankers.md) <u>Section 3.3</u> |
| Reranker 會把真正回答問題的 B 排第一 | 三個 FlashRank 模型只有一個做到 | [reranking/01](reranking/01-cross-encoders-and-rerankers.md) <u>Section 3.3</u> |
| FlashRank 預設 `ms-marco-TinyBERT-L-6-v2` | `FlashrankRerank` 預設 `ms-marco-MultiBERT-L-12` | [reranking/02](reranking/02-retrieve-then-rerank-code.md) <u>Section 3</u> |
| Bucket allocation 一律用原始 query 打分 | 這樣做 skew 反轉成 1 A + 3 B；bucket 內用子查詢打分才平衡 | [query-transformation/02](query-transformation/02-sub-query-decomposition.md) <u>Section 4.3</u> |
| 「少於 2 個詞 → DIRECT_LLM」 | 中文問句被當成問候語，跳過檢索 | [routing/03](routing/03-agentic-routing.md) <u>Section 4</u> |
| Token counter 範例可直接用 | `chat_history` 沒算進預算、也沒放進 prompt | [production-patterns/01](production-patterns/01-context-window-management.md) <u>Section 4</u> |
| Radix trie 的 `r`→`t` 可合併成 `rt` | `car` 是詞，`r` 節點必須保留 | [prompt-caching/01](prompt-caching/01-radix-tries-and-caching.md) <u>Section 2.3</u> |
| 讀 cache 是 O(1) | 讀取量和 prefix 長度成正比（推論） | [prompt-caching/01](prompt-caching/01-radix-tries-and-caching.md) <u>Section 5.4</u> |
| 所有人共用同一個 radix tree | Claude API 依 workspace 隔離 | [prompt-caching/01](prompt-caching/01-radix-tries-and-caching.md) <u>Section 5.2</u> |
| `ChatAnthropic(..., temperature=0)` | Claude Sonnet 5.5 對非預設 sampling 參數回 400 | [prompt-caching/02](prompt-caching/02-langchain-example.md) |

---
### 5.2 沒有實測的部分

所有需要呼叫 LLM API 的步驟（contextual retrieval 的 context 生成、HyDE 的假設答案、sub-query 拆解、agentic router、prompt caching 的實際命中數字）都沒有實測：環境沒有 Anthropic / OpenAI API key。各篇已在查證 callout 標明，並用 fake LLM 或手寫輸出驗證其餘部分。

---
## Self-Test

1. 依 <u>Section 2</u> 的 pipeline，哪些技巧在 ingestion、哪些在 query time？
2. 四個 `[Good Practice]` 是哪些？Gold Standard 是哪個組合？
3. 為什麼 prompt caching 不是「零成本」？
4. 在中文語料上，hybrid search 和 agentic routing 各有哪個實測陷阱？

<details>
<summary>答案</summary>

1. Ingestion：adaptive splitter、contextual retrieval、雙索引。Query time：agentic routing、query transformation、hybrid search、reranking、context window management、生成（prompt caching）、asynchronous verification。
2. Hybrid search、contextual retrieval、retrieve-then-rerank、adaptive splitter；Gold Standard 是 contextual retrieval + hybrid search。
3. 寫入 cache 要加價（Claude 5 分鐘 TTL 1.25×、1 小時 2×）。prefix 每次都不同（例如含時間戳）時，每次都付寫入加價卻沒有讀取；低於最低長度則根本不快取。
4. Hybrid search：LangChain BM25 預設用空白切，中文整句一個 token、分數全 0。Agentic routing：以 `split()` 數詞的規則把中文問句當成問候語。

</details>
