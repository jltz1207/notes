# Vector / Embedding — Self Notes

Embedding 的基礎筆記：vector 是什麼、一句話怎麼變成 vector、tokenizer 為什麼要和 model 配對，以及 vector 在 RAG 裡怎麼存、怎麼查。原本是三份英文筆記（`basic-concept.md`、`details-tokenizer.md`、`the-embedding-models.md`），2026-10-21 改寫成四篇，全部用同一組例子：`I'm drinking a hot Java`（咖啡）和 `I'm debugging Java`（程式語言）。

全部數字在 2026-10-21 用 `all-MiniLM-L6-v2`（sentence-transformers 6.1.0、chromadb 1.5.9）實測過，和原筆記不同的地方都在各篇的 `和原筆記的差異` callout 標出來。02b 是之後新增的，另外用 `Qwen/Qwen2.5-0.5B-Instruct` 的 tokenizer 和 `config.json` 實測（tokenizers 0.23.3）。

建議依序閱讀：

```mermaid
flowchart LR
    A["01 是什麼"] --> B["02 怎麼產生"]
    B --> C["03 tokenizer 配對"]
    C --> D["04 在 RAG 裡怎麼用"]
    C -.->|"選讀：讀完 03 Section 0 後"| E["02b LLM 的 tokenizer 與內部流程"]
```

- 主線是 01 → 04，講 embedding model 這一側。
- 02b 講 LLM 那一側，前提是 03 <u>Section 0</u>（tokenizer 在 model 外面），所以接在 03 後面當選讀。

---
## 筆記

- [01-what-is-embedding.md](01-what-is-embedding.md) — vector 和 semantic space、兩句 `Java` 的 cosine 實測、embedding model vs chat model、常見 model 的維度與儲存量（Gemini `text-embedding-004` 已關閉）
- [02-how-embedding-is-made.md](02-how-embedding-is-made.md) — tokenize → lookup（static）→ transformer（contextual）→ pooling 每一步的 shape 與 cosine 實測、mean pooling vs `[CLS]`、static `java` 不是「50% coffee」
- [02b-llm-tokenizer-and-internals.md](02b-llm-tokenizer-and-internals.md) — LLM 的 encode → model → decode、LLM 內部的 embedding lookup + 24 層 transformer + LM head（vs embedding model 的 pooling）、RAG 裡兩套 tokenizer（同一句 MiniLM 9 個 token、Qwen2.5 4 個）
- [03-tokenizer-model-pairing.md](03-tokenizer-model-pairing.md) — tokenizer 不在 model 權重裡（repo 裡 `tokenizer.json` 和 `model.safetensors` 分開）、同一個 ID 在三個 vocab 的意思、tokenizer 錯配的靜默失敗（cos 0.0168）與 `IndexError`、local vs cloud，`HuggingFaceEmbeddingFunction` 其實是 cloud
- [04-vectors-in-rag.md](04-vectors-in-rag.md) — DB 一筆資料的四個欄位、sentence vs chunk、indexing / querying 兩個 phase、Chroma 查詢排序與 `l2` vs `cosine` 實測、三條 production 原則

---
## 相關筆記

- Tokenizer、BPE 的原理：[01-tokenization.md](../../../../context-engineering/01-fundamentals/01-tokenization.md)、[01b-bpe.md](../../../../context-engineering/01-fundamentals/01b-bpe.md)
- Self-attention 的原理：[02-attention.md](../../../../context-engineering/01-fundamentals/02-attention.md)
- Chunk size 怎麼選：[03-chunk-size-selection.md](../chunking-splitter/03-chunk-size-selection.md)
- Chroma 實作：[vector-store/chroma/README.md](../../../../vector-store/chroma/README.md)
