# RAG Techniques — Self Notes

進階 RAG 技巧的個人筆記：從 chunking、ingestion 時的 context injection，到 hybrid search、rerank、query transformation，以及讓 pipeline 在正式環境跑起來的 production pattern。原本是一份 `concept.md` export，已拆成每個主題一個資料夾。整理進度與架構決策見 [progress.md](progress.md)。

全部筆記在 2026-10-16 重新查證過：code demo 實際執行（LangChain 1.x、rank-bm25、FlashRank、tiktoken），和原筆記不同的地方都在各篇的 `和原筆記的差異` callout 標出來。

建議依 pipeline 順序閱讀：

```mermaid
flowchart LR
    O["overview / summary"] --> C["chunking"]
    C --> CR["contextual-retrieval"]
    CR --> H["hybrid-search"]
    H --> R["reranking"]
    R --> Q["query-transformation"]
    Q --> RT["routing"]
    RT --> P["production-patterns"]
    P --> PC["prompt-caching"]
```

---
## 總覽

- [overview.md](overview.md) — Concept map：每個技巧屬於 chunking / ingestion 時期、retrieval 時期，還是兩者都有；哪些已有筆記
- [summary.md](summary.md) — 橫向對照表、完整 pipeline 組合圖、`[Good Practice]` 清單、決策矩陣、production pattern，以及實測推翻原說法的重點整理

---
## Chunking

- [chunking/01-cjk-basics.md](chunking/01-cjk-basics.md) — Unicode vs UTF-8、CJK 的 UTF-8 bytes、中英文 tokens/字實測（cl100k vs o200k）、script 偵測區段
- [chunking/02-adaptive-splitter.md](chunking/02-adaptive-splitter.md) — 為什麼 `RecursiveCharacterTextSplitter` 會切斷中文詞、遞迴路由的 adaptive splitter 可跑 demo、`MarkdownHeaderTextSplitter` 吃掉縮排的陷阱

---
## Contextual Retrieval

- [contextual-retrieval/01-concept.md](contextual-retrieval/01-concept.md) — Ingestion 時注入 context、為什麼 BM25 和 embedding 都要吃合併字串、BM25 前後對照實測、Anthropic 公布的 35% / 49% / 67%
- [contextual-retrieval/02-code-example.md](contextual-retrieval/02-code-example.md) — LangChain contextual ingestion pipeline（fake LLM 實測）、`raw_chunk` 的用途、`langchain_classic` import
- [contextual-retrieval/03-when-to-use.md](contextual-retrieval/03-when-to-use.md) — 決策矩陣、各自適用 / 跳過的情境、runtime gating code 與 stub 跑出的決策表

---
## Hybrid Search

- [hybrid-search/01-dense-vs-sparse-bm25.md](hybrid-search/01-dense-vs-sparse-bm25.md) — Dense vs sparse、BM25 公式、inverted index、WAND、SPLADE；LangChain `BM25Retriever` 的 tokenizer / IDF / 中文陷阱實測
- [hybrid-search/02-ensemble-retriever-rrf.md](hybrid-search/02-ensemble-retriever-rrf.md) — `EnsembleRetriever` 的 weighted RRF（`c=60`）、手算與實測對照、為什麼要接 `[:top_k]`
- [hybrid-search/03-hybrid-code-example.md](hybrid-search/03-hybrid-code-example.md) — BM25 + dense 完整範例與輸出、合併結果裡的雜訊、BM25 零分仍回傳的巧合

---
## Reranking

- [reranking/01-cross-encoders-and-rerankers.md](reranking/01-cross-encoders-and-rerankers.md) — Cross-encoder vs bi-encoder、retrieve-then-rerank 流程、sigmoid 而非 softmax、三個 FlashRank 模型的實測排名
- [reranking/02-retrieve-then-rerank-code.md](reranking/02-retrieve-then-rerank-code.md) — 完整 pipeline 圖、`ContextualCompressionRetriever` + `FlashrankRerank` 實測、預設模型更正
- [reranking/dive-in/walkthrough.md](reranking/dive-in/walkthrough.md) — 白話拆解 cross-encoder 怎麼從「query + doc」算出一個相關度分數：拼接、attention、`[CLS]` → linear head → logit → sigmoid
- [reranking/dive-in/cls-sep.md](reranking/dive-in/cls-sep.md) — `[CLS]` / `[SEP]` special token 是什麼、token type ids 怎麼區分 query 與 doc

---
## Query Transformation

- [query-transformation/01-hyde.md](query-transformation/01-hyde.md) — HyDE 流程、query vs 假設答案的 embedding 排名實測、適用時機與私有知識的風險
- [query-transformation/02-sub-query-decomposition.md](query-transformation/02-sub-query-decomposition.md) — 拆解、平行檢索計時、去重、global vs bucket allocation 的 topic skew 實測、MMR 實測、dynamic thresholding

---
## Routing

依 cascade 順序：便宜的層先跑，沒把握才往下傳。先讀 00 理解整體設計，再看每一層。

- [routing/00-cascade-routing.md](routing/00-cascade-routing.md) — Cascade routing 是什麼、每層要能棄權 / 依成本排序 / 出口接 default、17 個 query 實測（① 11 / ② 3 / ③ 3）、cascade vs 只用 semantic（LLM 呼叫 3 vs 8）、對調順序結果相同、前層誤判救不回來

- [routing/01-rule-based-routing.md](routing/01-rule-based-routing.md) — Regex / 問候語 allowlist / 比較關鍵字的規則層、三種 router 延遲對照（實測約 0.85 µs）、詞數規則 vs allowlist 前後對照、`COVID-19` 與「比較」的誤判
- [routing/02-semantic-routing.md](routing/02-semantic-routing.md) — 範例句 embedding + cosine + threshold、bge-small vs multilingual MiniLM 實測（約 3.2 ms）、英文模型不懂中文、threshold 不能跨模型沿用、三層 cascade 圖
- [routing/03-agentic-routing.md](routing/03-agentic-routing.md) — LLM 路由的取捨、structured output、先規則後 LLM、詞數規則在中文的誤判

---
## Production Patterns

- [production-patterns/01-context-window-management.md](production-patterns/01-context-window-management.md) — Upstream / midstream / downstream 策略、token 分配預算、原 token counter 的 bug 與修正版實測
- [production-patterns/02-asynchronous-verification-updates.md](production-patterns/02-asynchronous-verification-updates.md) — 先串流、背景查核、SSE 更新徽章；blocking vs async 時間軸模擬

---
## Prompt Caching

- [prompt-caching/01-radix-tries-and-caching.md](prompt-caching/01-radix-tries-and-caching.md) — KV cache、radix trie、block 重用模擬、prefix 只差一個 token 就全部 miss、cache 的隔離範圍與 TTL
- [prompt-caching/02-langchain-example.md](prompt-caching/02-langchain-example.md) — LangChain + Claude 的 `cache_control`、usage 欄位、Sonnet 5.5 不能傳 `temperature`

---
## 圖片

- [images/](images/) — legacy 圖檔（`image100.png`，adaptive splitter 流程圖），由 [chunking/02-adaptive-splitter.md](chunking/02-adaptive-splitter.md) 引用

---
## 尚未撰寫

[overview.md](overview.md) concept map 裡有列、但還沒有筆記的主題：

- Hierarchical / summary indexing（parent-child、摘要節點）
- Active-source vector filtering（依 UI 選取的文件做 metadata pre-filter）
- State-aware context allocation
- Attribution metadata pipeline（行號 / 頁碼 offset 寫進 metadata）
- Citation constraints & post-verification（prompt 約束與事後驗證）
- Studio / artifact generation
- RAG evaluation framework（RAGAS / TruLens）
