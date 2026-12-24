## 專案定位
**agentic_rag** —— 一個獨立的 RAG query routing 專案（不是 AsistAi 本身的程式碼；沿用 AsistAi 情境下累積的 routing 設計筆記作為藍圖）。目標是在 query 進 retrieval 前先分類再分派，把摘要、metadata 查詢、多跳比較、免檢索問題、超出範圍等問題導向各自對的處理路徑。
給要落地這套 routing 設計的開發者使用。
成功標準：在 7 類 taxonomy、每類 ≥20 條的標註 eval set 上量出 routing accuracy 與 confusion matrix，並證明 `E[cost｜router]` 顯著低於 `E[cost｜no_router]`。

## 技術棧
- **ChromaDB** — 向量儲存，per-user collection + `knowledge_base_id` metadata filter（沿用 notes 中既有系統的設計模式）
- **PostgreSQL** — 結構化資料（`document` / `document_chunk`），METADATA 分支查這裡，不查向量庫
- **LangGraph** — orchestration，`StateGraph` + `add_conditional_edges` 做 routing 分派
- **LangChain** — prompt 組裝、`.with_structured_output()`
- **Pydantic** — router 輸出 schema（`RouteDecision`）
- **Gemini（含 Gemini Flash 作省成本路徑）** — 唯一模型來源，**不做 Ollama/Gemini 動態 model routing**（已拍板，見核心決策）
- **Celery** — ingestion worker，生成 GLOBAL 分支用的 document summary index
- **pytest** — 測試，含租戶隔離協定
- CI 工具鏈與 eval/observability 工具（RAGAS 等）— 尚未定案，落地時再選

## 架構大綱
```
Query
  → Query Resolver          （對話歷史消歧，FOLLOW_UP 在此解決，不進 router）
  → Cascade Router           規則(<1ms) → Embedding(~20ms, threshold=0.70) → LLM(Gemini, ~500ms)
  → 依 confidence 分派（<0.70 一律保底走 LOOKUP）
      LOOKUP        → hybrid → rerank → 生成 + 引用
      GLOBAL        → document summary index / map-reduce
      METADATA      → 白名單參數化查詢（PostgreSQL）
      MULTI_HOP     → decompose → 迭代檢索 → synthesize（唯一 agentic 分支）
      NO_RETRIEVAL  → 常識性問題，LLM 直接作答，零檢索（≠拒答）
      OUT_OF_SCOPE  → 與知識庫無關，直接拒答
      META          → 系統性問題（"你能做什麼"），固定回覆或回傳 trace
  → 每個分支 leaf node 強制注入 knowledge_base_id（與 router 輸出無關）
  → 生成 + trace 記錄
Router 呼叫失敗 → 降級鏈：LLM router → embedding router → 規則 router → default(LOOKUP)
```

## 核心設計決策
- Taxonomy 定案 7 類（`LOOKUP`/`GLOBAL`/`METADATA`/`MULTI_HOP`/`OUT_OF_SCOPE`/`NO_RETRIEVAL`/`META`）→ 已在「4–7 類」設計原則的上限，新增第 8 類前必須先驗證雙人標註一致率不因此跌破 90% → `01-taxonomy/01-query-taxonomy-design.md §3.4`（使用者拍板）
- `NO_RETRIEVAL` 與 `OUT_OF_SCOPE` 必須明確區分，不可合併 → 前者是「常識性問題，不需檢索但該正常作答」，後者是「與知識庫無關，該拒答」；混淆會讓常識問題被誤判成拒答，體驗最差 → `09-decision-layer/08-no-retrieval-branch-integration.adr.md`（選項 A，使用者拍板）
- 模型只用 Gemini，不做 Ollama/Gemini 動態 model routing → 先用最簡單方案上線，省掉一次額外分類呼叫的延遲/成本 → `09-decision-layer/05-model-routing-integration.adr.md`（使用者拍板，簡化自選項 C）
- Embedding router 與 cascade 判斷統一用 `threshold=0.70` → 消除筆記內部 0.70/0.75 不一致 → `02-implementation/routing-methods.md §4.3/§4.5`（使用者拍板）
- Eval set 每類至少 20 條（不是字面「50–100 條」總數），7 類至少 140 條 → Wilson CI 顯示 n=15 時信賴區間仍寬達 ~39 個百分點，不足以支撐 per-class accuracy 的結論 → `05-evaluation/01-eval-set-sample-size.model.md`（使用者拍板）
- Static 單次分類優先，agentic 只留給 `MULTI_HOP` → 80%+ 流量的正確路徑可從 query 本身決定，agentic 延遲/成本/可測試性都差一個量級 → `01-taxonomy/00-classification-dimensions.md`
- Router 用三層 cascade（規則→embedding→LLM），不要單壓 LLM → 平均延遲降到 ~70ms 同時保留 LLM 在難案例的準確率 → `02-implementation/routing-methods.md`
- 必須實作 `NoOpRouter`，讓「開 router」與「關 router」走同一條程式碼路徑 → 避免 `if router is not None` 污染 ablation 實驗 → `04-engineering/langgraph-implementation.md §6.1`
- `FOLLOW_UP` 不建 taxonomy 類別，改在 router 前設獨立的 Query Resolver → router 因此得到「永遠只收到完整問句」的不變式 → `01-taxonomy/01-query-taxonomy-design.md` + `langgraph-implementation.md §6.2`
- `METADATA` 分支禁止 text-to-SQL，一律用白名單參數化查詢 → 多租戶環境下犧牲彈性換安全與可預測性 → `langgraph-implementation.md §6.4`、`07-anti-patterns/anti-patterns.md`
- 租戶隔離一律在 leaf node 強制注入 `knowledge_base_id`，不得依賴 router 的 `filters` 輸出 → router 是機率性元件，安全邊界必須是確定性強制項 → `langgraph-implementation.md §6.6`
- Router 必須獨立於 end-to-end RAG 做評估（confusion matrix、per-class recall）→ router 錯誤會偽裝成 retrieval 錯誤 → `05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md §7.1`
- Confidence 一律用 embedding 相似度或 logprobs，不用 LLM 自報信心 → LLM 自報信心系統性過度自信 → `routing-methods.md §4.4`
- `OUT_OF_SCOPE`（拒答）判定門檻要設得比其他類別高 → 誤拒代價遠高於誤答，設計偏誤方向要「寧可多做」 → `09-decision-layer/07-refusal-cost-asymmetry-rule.model.md`
- Default route 固定為 `LOOKUP`，任何分支都不能把 default 改成拒答 → 誤判時拒答的使用者體感最差 → `07-anti-patterns/anti-patterns.md`
- Router 只讀使用者 query，不讀檢索到的文件內容做分類依據 → 避免文件內容夾帶 prompt injection 影響分類結果 → `00-production-considerations.md §8.6`
- 要不要加這層 router，由「baseline 失敗分佈 × 誤判成本矩陣」算出的期望成本比較決定，不是憑感覺 → 全庫唯一的「值不值得做」判準 → `09-decision-layer/03-route-vs-no-route-expected-cost.model.md`

### Router 延遲優化（使用者新增 3 項 practice）
- LLM router 呼叫用 **prompt caching**：固定的 taxonomy 分類 instructions/few-shot 範例與變動的 query 分開組裝，讓 Gemini 端的 prompt cache 命中 → cascade 第三層每次呼叫都重複貼相同的分類定義，是最容易省下的 TTFT/token 成本 → 使用者指定（呼應 `06-production/00-production-considerations.md §8.2` 成本優化方向）
- **Router 與（預設路徑）retrieval 投機並行**：不等 router 決策完成，先對最可能的路徑（default `LOOKUP`）發起檢索；router 判定結果一致就直接沿用，判定不同才丟棄重跑 → 把 router 決策時間藏在檢索延遲後面，直接省下序列等待 → `06-production/00-production-considerations.md §8.1`「樂觀並行」（使用者拍板落地）
- **Semantic cache**：route decision 快取從單純 normalize+hash 升級為語意相似度快取——用向量相似度找過去語意相近的 query，直接複用其 route decision → 命中率高於 exact-hash，尤其對同義改寫的重複問法 → 擴充自 `06-production/00-production-considerations.md §8.3`「Route decision 快取」（使用者指定）

## Folder Structure
```
routing/
  taxonomy.py          # Route 定義：LOOKUP(default)/GLOBAL/METADATA/MULTI_HOP/OUT_OF_SCOPE/NO_RETRIEVAL/META（7類，已拍板）
  resolver.py           # Pre-router 對話歷史消歧（FOLLOW_UP）
  router/
    base.py              # BaseRouter ABC、RouteDecision schema、NoOpRouter
    rule.py               # 規則 fast path
    embedding.py          # EmbeddingRouter + ROUTE_EXAMPLES，threshold=0.70
    llm.py                # LLMRouter（Gemini structured output + prompt caching）
    cascade.py             # 三層組合
    fallback_chain.py       # 故障降級鏈
    speculative.py           # 投機並行：router 判定前先對 LOOKUP 發起檢索，判定不同才丟棄重跑
  cache/
    prompt_cache.py         # 固定 taxonomy instructions/範例與變動 query 分開組裝
    semantic_cache.py        # route decision 語意快取（相似度找近似歷史 query），非單純 exact-hash
  branches/
    lookup.py / global_summary.py / metadata.py / multi_hop.py
    no_retrieval.py        # 常識性問題直接作答，零檢索，非拒答
    refuse.py               # OUT_OF_SCOPE 拒答
    meta.py                  # 系統性問題固定回覆/回傳 trace
  graph.py               # LangGraph StateGraph 組裝（RAGState + conditional edges）
eval/
  eval_set/               # 標註 JSONL，7 類每類 ≥20 條（總數 ≥140）
  metrics.py               # 8 條指標（accuracy/recall/confusion/cost-weighted/latency/confidence/downstream/drift）
  sample_size.py            # Wilson CI 樣本量計算
  ci_pipeline/               # router-only eval 的 CI 腳本
decision/
  cost_matrix.py            # 誤判成本矩陣
  expected_cost.py           # 路由 vs 不路由期望成本
  tier_tradeoff.py            # router 分層損益平衡
  adrs/                       # 含已拍板的 model-routing、no-retrieval-branch 決策記錄
ops/
  observability.py           # trace/route/confidence/router_version 觀測 schema
  tenant_isolation_tests/      # 跨租戶注入測試
```
> 依 concept 分層推導（derive），非既有目錄反映；`routing/` `eval/` `decision/` `ops/` 對應筆記的 retrieval / evaluation / decision-economics / infra-ops 分層。

## 開發約定
- 新增或合併 taxonomy 類別前，先對 ≥20 條樣本做雙人獨立標註，一致率 < 90% 禁止 merge。
- 每個 leaf node 必須自行強制注入 `knowledge_base_id`；禁止信任 router 輸出的 `filters` 做租戶邊界判斷。
- `METADATA` 分支只能呼叫白名單參數化查詢函式；禁止任何形式的動態 SQL 拼接或 text-to-SQL。
- Router 的輸入只能是使用者 query（與已消歧後的對話歷史）；禁止把檢索到的文件內容餵給 router 做分類。
- `NO_RETRIEVAL` 分支的回答不得附引用來源（零檢索）；`META` 分支回覆走固定模板，不即時生成。
- 修改 router prompt 或 `ROUTE_EXAMPLES` 範例集時，遞增 `router_version` 並寫入觀測 log。
- Router-only eval 跑在 CI；accuracy 掉幅門檻須先用 Wilson CI 驗證信賴區間寬度再設定。
- Agentic 分支僅限 `MULTI_HOP`，且必須同時具備 `recursion_limit`、token/成本上限、sub-query 去重、全域 timeout 四項護欄，缺一不可上線。
- 任何 cost-weighted error 的權重，若未經真實業務代價校準，一律標記為示範值，不得當最終結論引用。
- Default route 固定 `LOOKUP`；新分支不得把 default 改成拒答。
- Router 呼叫失敗必須走降級鏈（LLM → embedding → 規則 → default），並把每次降級記錄進 `trace`。
- Prompt caching 的固定前綴（taxonomy instructions/範例）不得混入任何逐請求變動內容（如對話歷史），否則快取會失效。
- 投機並行發起的檢索若與 router 最終判定的路徑不同，必須確實丟棄該結果，不可回傳給下游；不得因為「已經跑出來了」就將就使用。
- Semantic cache 的 key 必須含 tenant context，相似度門檻需用真實資料校準，不可直接沿用 embedding router 的 threshold。

## Open Questions
上一輪 7 項已全數由你裁決（見上方各節），目前無阻塞性 open question。以下 2 項是裁決後衍生的小任務，記錄備查：
1. `NO_RETRIEVAL` 與 `OUT_OF_SCOPE` 的 `ROUTE_EXAMPLES` 範例集尚未寫，建 eval set 時需一併草擬，並用雙人標註驗證一致率（這兩類語意上最容易混淆）。
2. `09-decision-layer` 各成本模型原本比較 Ollama vs Gemini 的示範數字，改成只用 Gemini 後需要重新抓 Gemini 實際定價校準，不能沿用舊示範值。

@docs/concept-index.md
