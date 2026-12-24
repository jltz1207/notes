---
title: Context Engineering 學習進度
tags: [context-engineering, llm, progress]
created: 2026-10-19
updated: 2026-10-28
---
# Context Engineering 學習進度

> 本檔集中記錄架構決策、各階段的筆記規劃與既有筆記連結、已討論重點與待辦。本資料夾不放 `README.md`，本檔就是索引。

最後更新：2026-10-28

---
## 1. 主題定義

在有限的 context window 裡，決定每次呼叫 LLM 時要放什麼、放多少、怎麼排列，以兼顧回答品質、成本與 latency。

---
## 2. 架構決策

- **資料夾名稱用 `context-engineering`**：比 `context-window-management` 更貼近目前業界用語，範圍也涵蓋 RAG、memory、agent。
- **每個階段一個資料夾**，用 `NN-name/` 依先後依賴排序；資料夾內的筆記檔名 `NN-name.md`，編號在每個階段內重新從 01 起算。
- **已在 vault 其他地方寫過的主題不重寫**，只在本檔 <u>Section 4</u> 連結既有筆記並寫明涵蓋範圍。既有筆記只涵蓋一部分時，本資料夾的新筆記只補缺口。
- **每篇筆記開頭放 `## 0.` 直覺版**（2026-10-20）：用一個比喻、問句標題、逐步追蹤先講懂概念，正式內容從 <u>Section 1</u> 開始；交叉引用寫 `Section N.N`，不寫 `§`。依 vault `CLAUDE.md` 的 "Explain a brand-new concept the easy way first"。
- **尚未撰寫的主題不建立空白 placeholder 檔案**，預計檔名用反引號列出，不做連結。
- **規劃與既有筆記連結集中在本檔 <u>Section 4</u>，不另建 `README.md`**。階段資料夾在寫出第一篇筆記前是空的，git 不會追蹤，只存在於本機。
- **寫筆記時依 vault `CLAUDE.md`**：內文繁體中文、技術術語保留英文；heading 上方放 `---`；工具 / 機制類筆記的 `##` 依問題順序拆 `###`（為什麼 → 圖解 → 實測 → 判斷 → 設定 → 限制）；不加 self-test。

---
## 3. 學習路徑

```mermaid
flowchart LR
    S1["① 底層原理<br>4 篇新筆記"] --> S2["② API 成本與限制<br>3 篇新筆記 + 1 個連結"]
    S2 --> S3["③ 內容選擇<br>1 篇新筆記 + 3 個連結"]
    S3 --> S4["④ 對話與記憶<br>3 個連結"]
    S4 --> S5["⑤ Agent 場景<br>3 篇新筆記 + 1 個連結"]
    S5 --> S6["⑥ 評估與監控<br>2 篇新筆記"]
    classDef linked fill:#e8f5e9,stroke:#43a047
    class S3,S4 linked
```

- 21 個主題中 8 個已有既有筆記、只需連結；要新寫的是 13 篇，① 的 4 篇與 ② 的 2 篇已完成（2026-10-19），③ 的 1 篇已完成（2026-10-21），② 的第 3 篇已完成（2026-10-26）。
- ③ 和 ④（綠色）幾乎都在 `ai/rag/`、`ai/agent/`、`claude-code/` 寫過，複習時直接走連結即可。
- 剩下缺口最大的是 ⑥（vault 內沒有 retrieval eval 與 LangSmith / Langfuse 筆記）。

---
## 4. 各階段規劃

### 4.1 第 1 階段：底層原理（`01-fundamentals/`）

> 回答三個問題：context 為什麼有上限、為什麼越長越貴越慢、為什麼塞越多品質不一定越好。

| 主題 | 本資料夾筆記 | 和既有筆記的分工 |
| :-- | :-- | :-- |
| Tokenization（BPE、tokenizer 差異、中英文 token 效率、pre-tokenization） | [01-tokenization.md](01-fundamentals/01-tokenization.md)、[01a-corpus.md](01-fundamentals/01a-corpus.md)、[01b-bpe.md](01-fundamentals/01b-bpe.md)、[01c-training-vs-encoding.md](01-fundamentals/01c-training-vs-encoding.md) | token 基礎與中文 token 數已有筆記。這組只補：tokenizer / vocab 基本概念、跨 provider tokenizer 比較，以及 pre-tokenization 對數字 / 拼字 / 縮排的影響（`01-tokenization.md`，<u>Section 4</u> 於 2026-10-20 補）；tokenizer 語料 vs 模型訓練語料、公開語料資料集（`01a-corpus.md`）；BPE 演算法（`01b-bpe.md`）；tokenizer training vs encoding 對照，含換語料、重複 encode、成本實測（`01c-training-vs-encoding.md`，2026-10-21 新增）。2026-10-20 從 `01-tokenization.md` 拆出後兩篇 |
| Transformer attention（Q/K/V、causal mask、multi-head、O(n²) 成本） | [02-attention.md](01-fundamentals/02-attention.md)、[02b-qkv.md](01-fundamentals/02b-qkv.md)、[02c-next-token.md](01-fundamentals/02c-next-token.md) | vault 內沒有對應筆記。`02-attention.md` 講整體流程（Q/K/V、causal mask、multi-head、O(n²)、真模型 SmolLM2-135M）；`02b-qkv.md` 深入 Q/K/V：玩具例子 `it` 找 `animal`、為什麼用內積與 ÷ √d_k（實測）、W_Q 如何由 gradient descent 學出、multi-head 不是切開輸入（2026-10-22 新增）；`02c-next-token.md` 講模型怎麼產生下一個 token：autoregressive、prefill / decode、LM head、residual stream 怎麼收集前文（2026-10-26 從 `03-kv-cache.md` <u>Section 0.3</u>–<u>Section 0.4</u> 拆出，未新跑實測，數字引自 `02-attention.md`、`03-kv-cache.md`）。 |
| KV cache（記憶體估算、GQA/MQA、PagedAttention） | [03-kv-cache.md](01-fundamentals/03-kv-cache.md) | block 重用與 radix trie 已有筆記，這篇只補每 token 記憶體估算與架構變體 |
| 長 context 品質（lost-in-the-middle、needle-in-a-haystack、有效 context） | [04-long-context-quality.md](01-fundamentals/04-long-context-quality.md) | 既有筆記只有一段未實測的簡述 |

**相關的既有筆記**

| 主題 | 既有筆記 | 已涵蓋 |
| :-- | :-- | :-- |
| Tokenization | [tokens-and-context/01-token-basics.md](../rag/code/langchain/tokens-and-context/01-token-basics.md) | token 是什麼、語言造成的 token 數偏差（英文筆記） |
| Tokenization | [rag_techniques/chunking/01-cjk-basics.md](../rag/concept/advanced/rag_techniques/chunking/01-cjk-basics.md) | UTF-8 bytes、中文每字 token 數（tiktoken 0.14.0 實測） |
| Tokenization | [vector/03-tokenizer-model-pairing.md](../rag/concept/basic/vector/03-tokenizer-model-pairing.md) | tokenizer 與 embedding model 必須配對（錯配實測）、local vs cloud |
| KV cache | [rag_techniques/prompt-caching/01-radix-tries-and-caching.md](../rag/concept/advanced/rag_techniques/prompt-caching/01-radix-tries-and-caching.md) | KV cache 以 block 為單位重用、radix trie 管理 prefix、inference server 記憶體配置 |
| 長 context 品質 | [contextual-retrieval/03-when-to-use.md](../rag/concept/advanced/rag_techniques/contextual-retrieval/03-when-to-use.md) <u>Section 4.6</u> | Lost in the Middle 簡述、reranker 把 top 50 壓到 top 5 可減輕（未實測） |
| 長 context 品質 | [rag/concept/concept-map.md](../rag/concept/concept-map.md) | 「Context window 與注意力成本」列為待學，附複現實驗建議（答案放首 / 中 / 尾） |

---
### 4.2 第 2 階段：API 層的成本與限制（`02-api-cost-and-limits/`）

> 呼叫 API 時，token 怎麼算錢、怎麼省錢、時間花在哪裡。

| 主題 | 本資料夾筆記 | 和既有筆記的分工 |
| :-- | :-- | :-- |
| Token counting（官方 tokenizer、input/output 上限） | [01-token-counting.md](02-api-cost-and-limits/01-token-counting.md) | `usage_metadata` 與 token budget 已有筆記，這篇只補送出前用官方 token counting API 精確計數、各模型 input / output 上限 |
| Prompt caching（前綴規則、cache 斷點、TTL、prompt 結構設計） | 不另寫 | 已有完整筆記，見下表 |
| Latency 組成（prefill / TTFT 與 decode） | [02-latency.md](02-api-cost-and-limits/02-latency.md) | 既有筆記只有 TTFT vs throughput 的定義，這篇補 prefill（決定 TTFT）與 decode（決定吐字速度） |
| 應用程式的 context 控制（預算、`trim_messages`、`token_counter`、結束原因、壓縮時機） | [03-context-budget-in-apps.md](02-api-cost-and-limits/03-context-budget-in-apps.md) | 既有的 [01-context-window-management.md](../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md) 只講 RAG 的三層策略與分配比例（未實測）。這篇用 LangChain 從 app 角度串起整個流程，並實測 counter 誤差與前綴穩定度（2026-10-26 新增，沒有跑模型，只用 Qwen tokenizer 計數）。2026-10-28：該篇的 <u>Section 6</u> 改用 LangChain `SummarizationMiddleware`（`create_agent` + fake model 實測），ACME 對話重建、全篇數字重測；腳本在 `02-api-cost-and-limits/scripts/03-context-budget/` |

**相關的既有筆記**

| 主題 | 既有筆記 | 已涵蓋 |
| :-- | :-- | :-- |
| Token counting | [tokens-and-context/02-usage-metadata.md](../rag/code/langchain/tokens-and-context/02-usage-metadata.md) | LangChain `usage_metadata` 的三類 token 用量 |
| Token counting | [tokens-and-context/04-context-window.md](../rag/code/langchain/tokens-and-context/04-context-window.md) | context window 上限如何運作、LLM 上限 vs application 上限 |
| Token counting | [production-patterns/01-context-window-management.md](../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md) <u>Section 4</u> | token budget code（實測） |
| Token counting | [tokens-and-context/code/06-budget-class.md](../rag/code/langchain/tokens-and-context/code/06-budget-class.md) | LangGraph 裡累積 token 用量並在超過上限時停下 |
| Prompt caching | [rag_techniques/prompt-caching/01-radix-tries-and-caching.md](../rag/concept/advanced/rag_techniques/prompt-caching/01-radix-tries-and-caching.md) | 機制、radix trie、TTL（Claude 預設 5 分鐘、可選 1 小時）、為什麼 cache hit 常發生 |
| Prompt caching | [rag_techniques/prompt-caching/02-langchain-example.md](../rag/concept/advanced/rag_techniques/prompt-caching/02-langchain-example.md) | `cache_control` 斷點、最低可快取長度；只驗證 payload，未實際呼叫 API |
| Prompt caching | [tokens-and-context/03-advanced-token-architectures.md](../rag/code/langchain/tokens-and-context/03-advanced-token-architectures.md) | `cache_read` / `cache_creation`、reasoning tokens 在 usage 裡的位置 |
| Prompt caching | [claude-code/2_context-and-cost/00-prompt-cache-invalidation.md](../../claude-code/2_context-and-cost/00-prompt-cache-invalidation.md) | Claude Code 中 prompt cache 失效的觸發條件 |
| Latency | [tokens-and-context/05-misc-concepts.md](../rag/code/langchain/tokens-and-context/05-misc-concepts.md) <u>Section 4</u> | TTFT vs throughput 定義 |
| Latency | [rag_routing/.../05-router-latency.md](../rag/concept/advanced/rag_routing/05-evaluation/00-evaluation-and-metrics/指標及例子/05-router-latency.md) | router 這一層的 latency 指標 |

---
### 4.3 第 3 階段：內容選擇（`03-content-selection/`）

> 從一大堆可用資料中，挑出這次呼叫真正需要的部分，並決定擺放順序。

| 主題 | 本資料夾筆記 | 和既有筆記的分工 |
| :-- | :-- | :-- |
| RAG 基礎（chunking、embedding、vector store、top-k） | 不另寫 | 已在 `ai/rag/`、`ai/vector-store/` 寫過，見下表 |
| Retrieval 強化（hybrid search、reranker、HyDE、query rewriting） | 不另寫 | 已在 `rag_techniques/` 寫過，見下表 |
| Routing（rule-based / semantic / agentic、cascading 設計） | 不另寫 | 已在 `rag_techniques/routing/`、`rag_routing/` 寫過，見下表 |
| Context ordering（擺放位置、引用格式） | [01-context-ordering.md](03-content-selection/01-context-ordering.md) | 既有筆記只把它列為待學。這篇實測答案文件位置、問題位置、`LongContextReorder`、文件格式與引用、先抄原句再回答 |

**相關的既有筆記**

| 主題 | 既有筆記 | 已涵蓋 |
| :-- | :-- | :-- |
| RAG 基礎 | [rag/concept/basic/chunking-splitter/](../rag/concept/basic/chunking-splitter/) | chunking 分類、chunk size 選擇、token vs character splitting |
| RAG 基礎 | [rag/concept/basic/vector/](../rag/concept/basic/vector/) | embedding 概念、產生流程（static → contextual → pooling）、tokenizer 配對、存進 vector DB 與查詢 |
| RAG 基礎 | [rag/code/langchain/rag-architecture/](../rag/code/langchain/rag-architecture/) | loader → splitter → embeddings → retriever → prompt → chain 各層 |
| RAG 基礎 | [vector-store/chroma/README.md](../vector-store/chroma/README.md) | vector store 實作（Chroma） |
| Retrieval 強化 | [rag_techniques/README.md](../rag/concept/advanced/rag_techniques/README.md) | 進階技巧總索引 |
| Retrieval 強化 | [rag_techniques/hybrid-search/](../rag/concept/advanced/rag_techniques/hybrid-search/) | dense vs BM25、RRF、hybrid 範例 |
| Retrieval 強化 | [rag_techniques/reranking/](../rag/concept/advanced/rag_techniques/reranking/) | cross-encoder、retrieve-then-rerank |
| Retrieval 強化 | [rag_techniques/query-transformation/01-hyde.md](../rag/concept/advanced/rag_techniques/query-transformation/01-hyde.md) | HyDE |
| Retrieval 強化 | [rag_techniques/query-transformation/02-sub-query-decomposition.md](../rag/concept/advanced/rag_techniques/query-transformation/02-sub-query-decomposition.md) | query 拆成子問題 |
| Retrieval 強化 | [rag_techniques/contextual-retrieval/](../rag/concept/advanced/rag_techniques/contextual-retrieval/) | 為 chunk 加上下文後再索引 |
| Routing | [rag_techniques/routing/](../rag/concept/advanced/rag_techniques/routing/) | cascade 總覽、rule-based、semantic、agentic routing |
| Routing | [rag_routing/README.md](../rag/concept/advanced/rag_routing/README.md) | routing 的分類、評估、production、決策層 |
| Context ordering | [production-patterns/01-context-window-management.md](../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md) <u>Section 3</u> | midstream：動態組 prompt |
| Context ordering | [rag/concept/concept-map.md](../rag/concept/concept-map.md) | 「Context 組裝順序」列為待學：最相關的放頭尾 |

---
### 4.4 第 4 階段：對話與記憶管理（`04-conversation-and-memory/`）

> 對話越來越長時，哪些留、哪些壓縮、哪些搬到 context 外面。

| 主題 | 本資料夾筆記 | 和既有筆記的分工 |
| :-- | :-- | :-- |
| 對話歷史策略（sliding window、summarization、compaction 觸發時機） | 不另寫 | 已在 `ai/agent/`、`claude-code/` 寫過，見下表 |
| 結構化狀態（關鍵事實抽成 JSON / schema） | 不另寫 | 已在 `ai/agent/` 寫過，見下表 |
| 長期 memory（跨 session 儲存、檢索、更新、遺忘） | 不另寫 | 已在 `ai/agent/`、`claude-code/` 寫過，見下表 |

**相關的既有筆記**

| 主題 | 既有筆記 | 已涵蓋 |
| :-- | :-- | :-- |
| 對話歷史策略 | [agent/05-memory/01-message-pruning.md](../agent/05-memory/01-message-pruning.md) | LangGraph：`RemoveMessage` 刪訊息、summary 欄位 + summarizer node 定期摘要 |
| 對話歷史策略 | [claude-code/2_context-and-cost/01-compaction-threshold.md](../../claude-code/2_context-and-cost/01-compaction-threshold.md) | Claude Code compaction 觸發閾值、什麼會留下 |
| 對話歷史策略 | [claude-code/2_context-and-cost/claude-md/06b-compaction.md](../../claude-code/2_context-and-cost/claude-md/06b-compaction.md) | `/compact` 後 root CLAUDE.md 會重新注入、子資料夾 CLAUDE.md 不會 |
| 對話歷史策略 | [claude-code/1_basic/workflows/00-long-session-best-practices.md](../../claude-code/1_basic/workflows/00-long-session-best-practices.md) <u>Section 2</u> | Precompact |
| 結構化狀態 | [agent/01-graph-basics/02-state-schema.md](../agent/01-graph-basics/02-state-schema.md) | LangGraph state schema |
| 結構化狀態 | [agent/05-memory/04-schema-structured-output.md](../agent/05-memory/04-schema-structured-output.md) | 用 `with_structured_output` 抽出 user profile |
| 結構化狀態 | [agent/05-memory/05-trustcall.md](../agent/05-memory/05-trustcall.md) | TrustCall 建立與更新 schema |
| 長期 memory | [agent/05-memory/02-memory-store.md](../agent/05-memory/02-memory-store.md) | LangGraph `MemoryStore`：namespace、存、取、search |
| 長期 memory | [agent/05-memory/06-memory-types.md](../agent/05-memory/06-memory-types.md) | memory 的資料結構類型 |
| 長期 memory | [projects/memory-agent.md](../projects/memory-agent.md) | 實作：profile、to-do、instruction 三種長期 memory |
| 長期 memory | [claude-code/2_context-and-cost/claude-md/05-auto-memory.md](../../claude-code/2_context-and-cost/claude-md/05-auto-memory.md) | Claude Code auto memory |

---
### 4.5 第 5 階段：Agent 場景（`05-agent/`）

> Agent 會多步呼叫 tool，context 增長得比聊天快；這一階段處理 tool output、隔離與跨步驟的狀態。

| 主題 | 本資料夾筆記 | 和既有筆記的分工 |
| :-- | :-- | :-- |
| Tool output 管理（截斷、摘要、外部儲存 + reference） | `01-tool-output.md` | 既有筆記只講 tool 呼叫機制，沒講 output 大小 |
| Context engineering 文章閱讀（Anthropic、LangChain 等） | `02-readings.md` | vault 內沒有對應筆記 |
| Sub-agent 與 context 隔離 | 不另寫 | 已在 `claude-code/`、`ai/agent/` 寫過，見下表 |
| Multi-step 任務的狀態持久化（progress 檔案、checkpoint） | `03-state-persistence.md` | checkpointer 已有筆記，這篇只補 progress 檔案交接、跨 session 接續 |

**相關的既有筆記**

| 主題 | 既有筆記 | 已涵蓋 |
| :-- | :-- | :-- |
| Tool output | [agent/02-tools-and-routing/02-tools.md](../agent/02-tools-and-routing/02-tools.md) | `AIMessage`、`tool_calls` 結構 |
| Sub-agent 隔離 | [claude-code/subagents/00-context-isolation.md](../../claude-code/subagents/00-context-isolation.md) | subagent 不繼承對話記憶、context 成本、失效模式 |
| Sub-agent 隔離 | [claude-code/decisions/04-subagent-vs-solo.md](../../claude-code/decisions/04-subagent-vs-solo.md) | 何時委派給 subagent 划得來 |
| Sub-agent 隔離 | [agent/08-subgraph-and-parallel/01-sub-graph.md](../agent/08-subgraph-and-parallel/01-sub-graph.md) | LangGraph sub-graph：manager graph 分派給 worker graph |
| 狀態持久化 | [agent/04-persistence/01-checkpointer-and-thread-id.md](../agent/04-persistence/01-checkpointer-and-thread-id.md) | LangGraph checkpointer、SQLite / Postgres |
| 狀態持久化 | [claude-code/1_basic/workflows/00-long-session-best-practices.md](../../claude-code/1_basic/workflows/00-long-session-best-practices.md) <u>Section 3</u> | TodoWrite |

---
### 4.6 第 6 階段：評估與監控（`06-eval-and-monitoring/`）

> 前面的策略有沒有用，要靠量測：每個區塊用了多少 token、壓縮或檢索後品質有沒有掉。

| 主題 | 本資料夾筆記 | 和既有筆記的分工 |
| :-- | :-- | :-- |
| Observability（各區塊 token 用量、LangSmith、Langfuse） | `01-observability.md` | 既有筆記有單次呼叫的 token 用量與 listener；LangSmith 只被提到，Langfuse 沒有 |
| Eval（compaction 前後品質、retrieval recall/precision、端到端品質） | `02-eval.md` | 既有的 eval 筆記只針對 router |

**相關的既有筆記**

| 主題 | 既有筆記 | 已涵蓋 |
| :-- | :-- | :-- |
| Observability | [tokens-and-context/02-usage-metadata.md](../rag/code/langchain/tokens-and-context/02-usage-metadata.md) | 單次呼叫的 token 用量 |
| Observability | [tokens-and-context/code/06-budget-class.md](../rag/code/langchain/tokens-and-context/code/06-budget-class.md) | 在 LangGraph state 累積 token 計數 |
| Observability | [agent/05-memory/07-debugging-with-listeners.md](../agent/05-memory/07-debugging-with-listeners.md) | `with_listeners(on_end=...)` 監看每次呼叫 |
| Eval | [rag_routing/05-evaluation/](../rag/concept/advanced/rag_routing/05-evaluation/) | router 指標、eval set 樣本數與建構、threshold 曲線、CI pipeline |

---
## 5. 已討論重點摘要（2026-10-19，尚未驗證，寫筆記時需實測）

| 重點 | 內容 | 寫筆記時的去處 |
| :-- | :-- | :-- |
| HyDE | 先讓 LLM 生成假設答案，再用其 embedding 檢索真實文件；利用 answer-to-answer 相似度。代價是多一次 LLM 呼叫，對陌生領域可能偏離 | 對照 [01-hyde.md](../rag/concept/advanced/rag_techniques/query-transformation/01-hyde.md)，缺的補進去 |
| Agentic routing | 由 LLM 判斷 query 走哪條路徑（向量庫、SQL、web search 等），可多步、可修正 | 對照 [03-agentic-routing.md](../rag/concept/advanced/rag_techniques/routing/03-agentic-routing.md) |
| Cascading routing | rule-based → semantic → agentic 逐層 fallback。關鍵在「miss」的定義與 threshold 調校；rule 層要保守 | 對照 [00-cascade-routing.md](../rag/concept/advanced/rag_techniques/routing/00-cascade-routing.md) |
| Prompt caching | 在 LLM 伺服器端快取 prompt 前綴的 KV cache；前綴需完全一致，穩定內容放前面。與 client 端的 response / semantic cache 不同層次 | 對照 [01-radix-tries-and-caching.md](../rag/concept/advanced/rag_techniques/prompt-caching/01-radix-tries-and-caching.md)；client 端 cache 的對比若沒寫到要補 |
| KV cache | 每層 attention 的 K、V 張量；因 causal mask 舊 token 的 K、V 不變，所以可快取。Llama-3-8B fp16 每 token 約 128 KB | 已寫進 [03-kv-cache.md](01-fundamentals/03-kv-cache.md)：用官方 config.json 算出 128 KiB（131,072 bytes），並用 SmolLM2 的實際 cache tensor 驗證公式 |
| Context window 管理 | 預算分配、對話歷史壓縮、以檢索取代塞入、tool output 精簡、sub-agent 隔離；compaction 應累積到門檻再做，避免頻繁破壞 prompt cache | 總覽對照 [01-context-window-management.md](../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md)；compaction 與 cache 的取捨見 <u>Section 6</u> |

---
## 6. 待辦

- **第 1、2 階段已完成**（2026-10-19）：6 篇都有實測（本機 Ollama `qwen2.5:1.5b`、SmolLM2、tiktoken / HF tokenizer），所有 mermaid 用 `mermaid.parse()`（mermaid 11.4.1 + jsdom）驗證過。
- **第 3 階段已完成**（2026-10-21）：[01-context-ordering.md](03-content-selection/01-context-ordering.md)，`qwen2.5:1.5b` 上 350 題多文件 QA。下一步：第 5 階段 `05-agent/01-tool-output.md`（第 4 階段全部是連結）。
- **[03-context-budget-in-apps.md](02-api-cost-and-limits/03-context-budget-in-apps.md) 沒實測到的部分**（2026-10-26 環境沒有 Ollama server 與 Claude API key）：
  - 裁剪 / 釘住事實後，模型在第 15 輪能不能答出 `A-1024`；漏掉 `include_system` 時模型是否真的不遵守規則。
  - Ollama `/api/chat` 超過 `num_ctx` 時丟掉哪些訊息。
  - 每輪滑動 vs 到門檻才壓縮的實際 TTFT（目前用 [02-latency.md](02-api-cost-and-limits/02-latency.md) 的 prefill 速度推算）；用 LLM 寫的摘要取代寫死的字串。
  - `SummarizationMiddleware` 用真的 `ChatOllama`：server 回報的 `usage_metadata` 觸發路徑（目前用 Qwen 計數模擬）、LLM 寫的摘要是否保留 `A-1024`、第二次 compact（摘要的摘要）、連續兩則 user 訊息在 Claude API 上的行為。
  - `ChatAnthropic.get_num_tokens_from_messages` 與 `stop_reason` 的實際回傳。
- **第 3 階段沒實測到的部分**：
  - 直接跑 `LongContextReorder` + 模型（目前是用位置曲線推論，[01-context-ordering.md](03-content-selection/01-context-ordering.md) <u>Section 5.3</u>）。
  - 干擾數量與位置分開控制；更長的 context（20k+，Claude 官方建議的適用範圍）；Claude 上的位置曲線（需要 API key）。
- **第 1、2 階段沒實測到的部分**：
  - Claude `count_tokens` 的估計值 vs 實際 `usage.input_tokens`、Claude 的 TTFT 與 prompt caching 對 TTFT 的影響：需要 API key（[01-token-counting.md](02-api-cost-and-limits/01-token-counting.md) <u>Section 3.6</u>、[02-latency.md](02-api-cost-and-limits/02-latency.md) <u>Section 5</u>）。
  - NIAH 每格只有 3 次，60 次只錯 3 次，不足以畫 U 形曲線；要加次數、加更多相似干擾，或換多跳任務（[04-long-context-quality.md](01-fundamentals/04-long-context-quality.md) <u>Section 2.6</u>）。
  - Ollama 能保留幾份前綴 cache、多久清掉（[02-latency.md](02-api-cost-and-limits/02-latency.md) <u>Section 3.5</u>）。2026-10-21 只確認了「至少 2 份」（[01-context-ordering.md](03-content-selection/01-context-ordering.md) <u>Section 4.5</u>）。
- **既有筆記的缺口**（決定補進既有筆記或在本資料夾新開一篇）：
  - compaction 頻率與 prompt cache 失效的取捨：[00-prompt-cache-invalidation.md](../../claude-code/2_context-and-cost/00-prompt-cache-invalidation.md) 與 [01-compaction-threshold.md](../../claude-code/2_context-and-cost/01-compaction-threshold.md) 各講一半，沒有放在一起比較。
  - 長期 memory 的遺忘 / 淘汰策略：[agent/05-memory/](../agent/05-memory/) 只寫到存、取、更新。
  - Prompt caching 的實際 `cache_read` 數字：沿用 [rag_techniques/progress.md](../rag/concept/advanced/rag_techniques/progress.md) 的待辦，有 API key 時補實測。
