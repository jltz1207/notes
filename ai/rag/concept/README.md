# RAG 概念：索引

- [concept-map.md](concept-map.md) — 主索引：RAG engineer 的完整 concept map，按 layer 分類，標示優先級與學習狀態

---
## basic/：基礎

- [basic/vector/README.md](basic/vector/README.md) — vector、embedding、tokenizer
- [basic/chunking-notebooklm.md](basic/chunking-notebooklm.md) — NotebookLM 式應用的 chunking 與檢索：固定切法入庫、依勾選的文件數在 query time 換策略

chunking-splitter/：
- [basic/chunking-splitter/01-chunking-classification.md](basic/chunking-splitter/01-chunking-classification.md) — chunking 的 4 個 level、為什麼重要、五種主流切分策略
- [basic/chunking-splitter/02-token-vs-character-splitting.md](basic/chunking-splitter/02-token-vs-character-splitting.md) — 用 token 數切 vs 用字元數切
- [basic/chunking-splitter/03-chunk-size-selection.md](basic/chunking-splitter/03-chunk-size-selection.md) — chunk size 的取捨、依資料類型的經驗值、怎麼用 benchmark 選
- [basic/chunking-splitter/04-basic-syntax.md](basic/chunking-splitter/04-basic-syntax.md) — 切完寫進 vector store 的 code、splitter 回傳的 `Document`
- [basic/chunking-splitter/advanced/chunking-techniques.md](basic/chunking-splitter/advanced/chunking-techniques.md) — 各種切法的細節：fixed-size、recursive、Markdown / code、table、multi-vector、parent-child、semantic、late chunking

---
## advanced/：進階

- [advanced/rag_techniques/README.md](advanced/rag_techniques/README.md) — hybrid search、reranking、query transformation、contextual retrieval、prompt caching 等
- [advanced/rag_routing/README.md](advanced/rag_routing/README.md) — query routing：分類、實作、評估、production

應用例子/：
- [advanced/應用例子/asistai-architecture-blueprint.md](advanced/應用例子/asistai-architecture-blueprint.md) — 把 concept map 落到 NotebookLM 式應用：架構、資料模型、四階段實作、取捨
- [advanced/應用例子/應用心得.md](advanced/應用例子/應用心得.md) — 一段心得：產品形態會重新排列 concept 的優先級
