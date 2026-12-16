# RAG Techniques Self Notes — Progress

> 目標：把進階 RAG 技巧整理成可查證的筆記，從 chunking 到 production pattern。
> 本檔記錄架構決策、完成狀態與待辦；筆記清單與一行說明見 [README.md](README.md)。

最後更新：2026-10-19

---
## 1. 架構決策

- **保留主題資料夾名稱**（`chunking/`、`hybrid-search/` ...）：[`../rag_routing/README.md`](../rag_routing/README.md) 直接連到這些資料夾，改名會打斷外部連結。
- **資料夾內的檔案改成 `NN-name.md`**，依前後依賴編號（例如 `hybrid-search/01-dense-vs-sparse-bm25.md` → `02-ensemble-retriever-rrf.md` → `03-hybrid-code-example.md`）。用 `git mv` 搬移，保留歷史。
- 改名對照：
  - `chunking/cjk-basics.md` → `01-cjk-basics.md`；`adaptive-splitter.md` → `02-adaptive-splitter.md`
  - `contextual-retrieval/concept.md` → `01-concept.md`；`code-example.md` → `02-code-example.md`；`when-to-use.md` → `03-when-to-use.md`
  - `hybrid-search/hybrid-search-concept.md` → `01-dense-vs-sparse-bm25.md`；`ensemble-retriever.md` → `02-ensemble-retriever-rrf.md`；`bm25-code-example.md` → `03-hybrid-code-example.md`
  - `reranking/cross-encoders-and-rerankers.md` → `01-...`；`full-pipeline-example.md` → `02-retrieve-then-rerank-code.md`
  - `query-transformation/hyde.md` → `01-hyde.md`；`sub-query-decomposition.md` → `02-...`；`agentic-routing.md` → `03-...`（2026-10-19 再搬到 `routing/03-agentic-routing.md`）
  - `production-patterns/context-window-management.md` → `01-...`；`asynchronous-verification-updates.md` → `02-...`
  - `prompt-caching/radix-tries-and-caching.md` → `01-...`；`langchain-example.md` → `02-...`
- **格式**：frontmatter → TL;DR → 查證 callout → 編號章節（`##` 底下分 `###`）→ Self-Test（`<details>` 答案）；每個 heading 上方放 `---`。
- **內文改成繁體中文**，技術術語保留英文；code identifier / string 保持英文。
- **原筆記的 ASCII 圖改成 mermaid**；legacy 圖 `images/image100.png` 保留，另外加一張含「遞迴」的 mermaid。2026-10-19 改成 base64 inline 嵌進 `chunking/02-adaptive-splitter.md`，`images/` 資料夾已刪除。2026-12-16 再改成圖片檔 `chunking/images/adaptive-splitter-flow.png`（GitHub 不顯示 base64 圖片）。
- **圖解改成用具體例子畫**（2026-10-16 第二輪）：每張 mermaid 圖都改用該篇的實際例子和實測數字（例如 ACME / Globex 的 BM25 2.21 同分），不再畫抽象方框；先畫問題再畫解法，圖下方用 bullet 說明要看哪裡。全部 44 張圖用 `mermaid.parse()`（mermaid 11.4.1 + jsdom）驗證過語法。寫法規則已加進 vault 的 `CLAUDE.md`。
- **查證方式**：所有 demo 在拋棄式 venv 執行（Python 3.14.4、LangChain 1.x）。需要 OpenAI / Anthropic API 的地方用 `FakeListChatModel`、手寫輸出或 local embedding（fastembed）代替，並在 callout 標明。

---
## 2. 完成狀態

| 檔案 | 狀態 |
| :-- | :-- |
| overview.md、summary.md、README.md | ✅ 重寫，summary 加上「查證後的修正重點」表 |
| chunking/01–02 | ✅ 實測 UTF-8、tokens/字、splitter、adaptive router |
| contextual-retrieval/01–03 | ✅ BM25 前後對照、fake LLM pipeline、gating stub；LLM 生成 context 未實測 |
| hybrid-search/01–03 | ✅ BM25Retriever 行為、RRF、hybrid 範例 |
| reranking/01–02 | ✅ FlashRank 三模型比較、pipeline |
| query-transformation/01–02 | ✅ HyDE embedding 對照、sub-query skew / MMR；LLM 部分未實測 |
| routing/00–03 | ✅ 2026-10-19 新增 cascade 總覽（17 query 端到端實測）、rule-based、semantic（bge-small vs multilingual MiniLM 實測）；agentic 的 LLM router 本身未實測 |
| production-patterns/01–02 | ✅ token counter 修正版、async verification 模擬 |
| prompt-caching/01–02 | ✅ radix trie / block 模擬、LangChain payload；實際 cache hit 未實測 |

---
## 3. 待辦

- 有 API key 時補實測：contextual retrieval 的 context 生成、prompt caching 的 `cache_read` 數字、HyDE 用真實 LLM 產生假設答案。
- 中文 BM25：比較 `list`（unigram）、bigram、jieba 分詞的檢索效果。
- `README.md`「尚未撰寫」列的主題（hierarchical indexing、RAG evaluation 等）。
