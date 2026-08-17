# RAG Techniques — 總結

整理本資料夾內所有筆記的橫向對照：各技巧怎麼比較、怎麼組合成一條完整 pipeline、哪些在原筆記裡被標記為 `[Good Practice]`，以及讓整條 pipeline 在正式環境（production）跑起來便宜又即時的相關 pattern。

各技巧的詳細說明請見 [README.md](README.md) 裡的連結。

---

## 1. 技巧比較表

| 技巧 | 所在階段 | 解決的問題 | 核心機制 | 成本 / 延遲取捨 |
| :---- | :---- | :---- | :---- | :---- |
| **Adaptive Splitter** | Ingestion — Chunking | 樸素的 `RecursiveCharacterTextSplitter` 會在 CJK 文字中間硬切、把 Markdown 標題跟內文段落拆開、把 Python function 從中間切斷。 | 依偵測到的格式/語言做路由（Markdown 先做結構性切分，再對每個 leaf 段落偵測語言 → 套用中文/Python/英文各自的策略）。且具遞迴性：格式在文件層級勝出，語言在段落層級勝出。 | Router 本身延遲可忽略；只發生在 ingestion 時。詳見 [chunking/adaptive-splitter.md](chunking/adaptive-splitter.md)。 |
| **Contextual Retrieval** | Ingestion — Context Injection | Chunk 一旦被切出來就失去文件層級的上下文（"the company"、"it" 這類代名詞），導致 embedding 與 BM25 都不知道這段在講什麼。 | 在 embedding/索引之前，先用 LLM 幫每個 raw chunk 生成 1–3 句摘要並 prepend 上去，讓 dense vector 與 BM25 postings 都吃到這串合併後的文字。 | 每個 chunk 在 ingestion 時多一次 LLM 呼叫——可以批次處理，但成本與延遲會隨語料庫（corpus）規模線性增加。詳見 [contextual-retrieval/concept.md](contextual-retrieval/concept.md)。 |
| **Hybrid Search** | Retrieval — Recall | Dense vector 抓不到精確 token、ID、錯誤代碼、料號；純 BM25 又抓不到改寫/意圖層面的語意。 | Dense（bi-encoder cosine similarity）與 sparse（BM25 inverted index + WAND）並行檢索，再用加權分數或 Reciprocal Rank Fusion 合併。 | 要維護兩套索引再加一個 fusion 步驟；但查詢速度仍是毫秒級。詳見 [hybrid-search/hybrid-search-concept.md](hybrid-search/hybrid-search-concept.md)。 |
| **Reranking (Retrieve-Then-Rerank)** | Retrieval — Precision | 初步 recall（dense/hybrid）回來的排序只是「大致」正確，因為 bi-encoder 從頭到尾沒讓 query 跟 document 互相關注（attend）過。 | Cross-encoder 把 `[Query + Document]` 一起餵進 transformer，對每個候選 pair 聯合計算分數並重新排序。 | 無法預先計算——每個 pair 都要在查詢當下跑一次完整 transformer；因此只對有界的候選集合（top ~30–50）執行。詳見 [reranking/cross-encoders-and-rerankers.md](reranking/cross-encoders-and-rerankers.md)。 |
| **HyDE** | Retrieval — Query Transformation | 使用者的問題通常短又模糊，跟長篇、細節豐富的 document chunk 做 embedding 比對時效果差（question-space 不等於 answer-space）。 | 先讓 LLM 生成一個假想的理想答案，再用這段「幻覺」出來的答案去做 embedding 與相似度搜尋，取代原始問題。 | 檢索前多一次 LLM 呼叫（約 300–800ms）；若查詢涉及高度私有/專屬知識，模型幻覺出來的細節可能把搜尋方向帶偏。詳見 [query-transformation/hyde.md](query-transformation/hyde.md)。 |
| **Sub-Query Decomposition** | Retrieval — Query Transformation | 一句話裡塞了多個比較/多面向的問題時，單一 embedding 會變成多個不相關概念的「平均值」，導致最近鄰搜尋抓不到每個子問題的細節。 | LLM router 先把查詢拆成多個原子化、已解析代名詞（coreference）的子查詢，平行檢索，再去重/rerank/合併（並用 per-sub-query 的 bucket allocation，避免某個子主題把其他子主題洗掉）。 | 多一次 LLM 呼叫做拆解，N 個子查詢平行檢索（總延遲取決於最慢的那個），外加一次合併/rerank 步驟。詳見 [query-transformation/sub-query-decomposition.md](query-transformation/sub-query-decomposition.md)。 |
| **Agentic Routing** | Pre-Retrieval — Orchestration | 不是每個查詢都需要跑同一套 pipeline；對一句問候語或單一小文件也硬跑完整 hybrid search + rerank 只是在浪費延遲。 | 用一個便宜又快的 LLM（前面先擋一層 regex guardrail）把查詢分類成某種策略（`DIRECT_LLM` / `SPARSE_ONLY` / `HYBRID_SEARCH` / `FULL_PIPELINE`），並強制輸出結構化格式。 | 每個 request 多一次 100–500ms 的 LLM 呼叫，除非先被前面的 deterministic 規則檢查短路掉。詳見 [query-transformation/agentic-routing.md](query-transformation/agentic-routing.md)。 |
| **Prompt Caching** | Generation — LLM 呼叫層 | 每一輪都重送一模一樣的 system prompt / tool schema / 對話歷史，逼模型對相同 token 重新算一次 attention。 | Inference server 把 token prefix 雜湊（hash）進 Radix Trie，對應到 GPU 上的 KV-cache blocks；prefix 命中時就直接跳過那些 token 的 Q/K/V 運算。 | 一旦實作完成，成本/延遲幾乎是零（只需在靜態內容區塊標上 `cache_control`）；且跟檢索無關——系統提示詞、對話歷史、RAG context 全都適用。詳見 [prompt-caching/radix-tries-and-caching.md](prompt-caching/radix-tries-and-caching.md)。 |
| **Context Window Management** | Generation — Prompt 組裝 | 檢索到的 context + 對話歷史 + system prompt + 輸出緩衝加總起來可能超過模型的 context 上限，導致請求失敗或被無聲截斷。 | Upstream（限制檢索的 token 預算、控制 chunk 大小、做壓縮）+ midstream（每個元件明確分配 token 預算）+ downstream（rerank 縮到 top-K、parent/child 階層式檢索、上線前用 tokenizer 做防護性計數）。 | 避免硬性失敗；取捨在於「先犧牲誰」——對話歷史、檢索 context，還是候選數量。詳見 [production-patterns/context-window-management.md](production-patterns/context-window-management.md)。 |
| **Asynchronous Verification Updates** | Post-Generation — 服務層 | 等事實查核（fact-checking）跑完才顯示任何東西，會讓整條 pipeline 感覺很慢，即便生成本身其實很快。 | LLM 答案立刻以「未驗證」狀態串流顯示；事實查核在背景任務跑，驗證完成後透過 SSE/WebSocket 即時把 citation 徽章更新上去。 | 把「感知延遲（perceived latency）」壓到只剩生成本身的時間；實際查核所需的運算量沒變，只是被移出關鍵路徑（critical path）。詳見 [production-patterns/asynchronous-verification-updates.md](production-patterns/asynchronous-verification-updates.md)。 |

---

## 2. 組合使用：完整 Pipeline

這些技巧彼此不互斥，而是疊加在不同階段上。由上往下讀，就是一個 request 實際的生命週期：

```text
════════════════════════ INGESTION（離線，每份文件跑一次）════════════════════════

[ Raw Document ]
        │
        ▼
  Adaptive Splitter          ── 依格式/語言做路由，避免在字詞或 function 中間硬切
        │
        ▼
  Contextual Retrieval       ── LLM 幫每個 raw chunk 補上文件層級的 context
        │
        ▼
  Dual Index Write           ── Dense Vector Store  +  BM25 / Sparse Index

════════════════════════ QUERY TIME（線上，每個 request 跑一次）════════════════════

[ User Query ]
        │
        ▼
  Agentic Routing            ── 先過一層 guardrail regex，再交給 LLM classifier
        │
        ├── DIRECT_LLM ──────────────────────────────────────► 直接跳到 Generation
        │
        ▼（需要檢索）
  Query Transformation        ── 視情況：HyDE（查詢模糊）或 Sub-Query Decomposition
        │                         （多面向查詢）；查詢已經很原子化就跳過這步
        ▼
  Hybrid Search (Recall)      ── Dense + BM25 平行執行，用 RRF 合併
        │
        ▼
  Reranking (Precision)       ── Cross-encoder 把 top ~50 候選收斂到 top 3–5
        │
        ▼
  Context Window Management   ── 對 system/歷史/context/輸出各自分配 token 預算，超過就截斷/壓縮
        │
        ▼
  Generation (LLM 呼叫)       ── Prompt Caching 重用靜態 system prompt 前綴的 KV-cache
        │
        ▼
  Asynchronous Verification   ── 答案立即串流顯示，事實查核與徽章更新在背景進行
```

**哪些是「一直開著成本也很低」、哪些是「要看情況才開」：**

- **可以一直開著、成本很低：** Prompt Caching（server 端處理，邊際成本幾乎為零）以及 Agentic Routing 裡的 deterministic guardrail 層（0ms 的 regex 檢查）。
- **Ingestion 時期一次性投資，之後每次查詢都受益：** Adaptive Splitter、Contextual Retrieval——成本是每份文件付一次，不是每次查詢都要付。
- **要在 runtime 動態判斷是否要跑：** Query Transformation、Hybrid Search、Reranking——見下方決策矩陣。連一句兩個字的問候語都跑完整這三步，純粹是在浪費延遲。

---

## 3. 原筆記標記的 Good Practice

以下是各自筆記裡明確標記 `[Good Practice]` 的技巧——也就是說，不是「進階的可有可無選項」，而是除非有特定限制擋著，否則預設就該優先考慮的做法：

- **Hybrid Search** — [hybrid-search/hybrid-search-concept.md](hybrid-search/hybrid-search-concept.md)
- **Contextual Retrieval** — [contextual-retrieval/concept.md](contextual-retrieval/concept.md)
- **Retrieve-Then-Rerank** — [reranking/cross-encoders-and-rerankers.md](reranking/cross-encoders-and-rerankers.md)
- **Adaptive Splitter** — [chunking/adaptive-splitter.md](chunking/adaptive-splitter.md)

**Contextual Retrieval + Hybrid Search** 的組合在 [contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md) 裡被明確稱為「Gold Standard」——留給那些同時「脫離上下文就沒意義」（大量用代名詞、chunk 裡沒有日期/名稱）且「需要精確比對詞彙」（料號、錯誤代碼、專有名詞）的文件使用。

### 決策矩陣濃縮版（完整版見 [contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md)）

| Chunk 脫離上下文就失去意義？ | 需要精確比對詞彙？ | 建議做法 |
| :---- | :---- | :---- |
| 是 | 是 | Contextual Retrieval + Hybrid Search（Gold Standard） |
| 是 | 否 | Contextual Retrieval + 純 Vector Search |
| 否 | 是 | 只用 Hybrid Search（Dense + BM25） |
| 否 | 否 | 只用標準 Vector Search |

### Runtime 動態開關（取自 [contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md)）

| 情境 | 要跑 Hybrid Search？ | 要跑 Rerank？ |
| :---- | :---- | :---- |
| 只選了 1 份小文件（放得進 context window） | ❌ 不用 | ❌ 不用——直接把原始文件餵給模型 |
| 只選了 1 份很大的文件/書籍 | ❌ 不用（只用 dense） | ✅ 要 |
| 同時選了多份文件（N > 3） | ✅ 要 | ✅ 要 |
| 查詢是精確詞彙/錯誤代碼 | ✅ 要 | 可選——若候選數量已經很少就跳過 |

---

## 4. Production Pattern

這些 pattern 關注的是怎麼讓上面那條 pipeline 在正式產品裡真的能跑——著重成本、延遲、與使用者感知到的即時性，而不是檢索準確度本身：

- **Token 預算紀律**（[production-patterns/context-window-management.md](production-patterns/context-window-management.md)）：把 context window 當成一個要嚴格分配的預算（system / 歷史 / 檢索 context / query / 輸出緩衝），而不是抱著「應該塞得下」的僥倖心態。務必明確幫 `max_tokens` 保留空間。
- **動態 pipeline 開關**（[contextual-retrieval/when-to-use.md](contextual-retrieval/when-to-use.md)）：是否要跑檢索、hybrid search、rerank，應該在 *request 當下* 依文件數量、token 大小、查詢型態動態判斷，而不是在設計階段就寫死。
- **Prompt Caching 當預設**（[prompt-caching/radix-tries-and-caching.md](prompt-caching/radix-tries-and-caching.md)）：長篇的靜態 system prompt、tool schema、多輪對話歷史是最值得快取的對象——這些內容在不同使用者/不同輪次之間的 cache hit rate 經常超過 90%。
- **把感知延遲跟實際運算解耦**（[production-patterns/asynchronous-verification-updates.md](production-patterns/asynchronous-verification-updates.md)）：任何不影響「現在顯示的內容是否正確」的東西（事實查核、citation 驗證），都應該放到背景非同步跑、再回頭更新 UI，而不是卡住第一個 token 的輸出。
- **Orchestration 用輕量模型**（[query-transformation/agentic-routing.md](query-transformation/agentic-routing.md)）：路由/分類這類決策絕對不該用主力生成模型——改用小而快的模型、強制結構化輸出，並把 deterministic 規則檢查放在 LLM 呼叫之前。
