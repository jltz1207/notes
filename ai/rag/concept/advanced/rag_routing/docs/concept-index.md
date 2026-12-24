---
title: Concept Index — agentic_rag 詳細索引
aliases: [agentic_rag index, concept index]
tags: [rag, routing, index]
created: 2026-08-10
related: ["[[ai/rag/concept/advanced/rag_routing/gap-analysis]]", "[[01-query-taxonomy-design]]"]
---

# Concept Index — agentic_rag 詳細索引

> 非 eager-loaded。`CLAUDE.md` 只放「會改變行為的決策」，完整 concept 表、逐 note 摘要、folder↔concept 對照都在這裡。
> 本專案（agentic_rag）獨立於 AsistAi，但沿用 `ai/rag/advanced/rag_routing/` 筆記中針對 AsistAi 情境累積的 routing 設計作為藍圖。

---
## 〇、已拍板決策（原 Open Questions，2026 裁決）

| # | 問題 | 決定 |
|---|---|---|
| 1 | `META` 類別要不要實作成一條 route？ | **要**。taxonomy 定案 7 類。 |
| 2 | `NO_RETRIEVAL` 分支現在要不要加進 taxonomy？ | **要**，且與 `OUT_OF_SCOPE` 明確區分（見核心決策）。 |
| 3 | Eval set 目標樣本數怎麼算？ | 每類 **≥20 條**，非字面「50–100 條」總數；7 類至少 140 條。 |
| 4 | Model routing（Ollama vs Gemini）該不該併入同一 router？ | **不做動態 model routing，只用 Gemini**。 |
| 5 | CI 系統與掉幅門檻？ | 暫不處理，落地時再定。 |
| 6 | Embedding router 門檻 0.70 vs 0.75？ | 統一 **0.70**。 |
| 7 | OUTPUT 該寫進 AsistAi repo 還是筆記 repo？ | 先寫在筆記 repo（`ai/rag/advanced/rag_routing/`），專案更名為 **agentic_rag**，非 AsistAi 本身的程式碼。 |

---
## 一、逐 Note 摘要表（Phase 1）

| Path | 主題 | 類型 |
|---|---|---|
| README.md | 全書索引導覽 | 待分類 |
| gap-analysis.md | 20 個 canonical 概念 vs 現有筆記落差、依賴排序學習路徑 | 待分類(meta) |
| progress.md | 09-decision-layer 建置追蹤 + 16 條累積 VERIFY 清單 | 待分類(meta) |
| summary-notes/00-to-02-summary.md | 00–02 分段總結（衍生文件） | 待分類 |
| 00-foundations/00-mental-model.md | RAG 三層架構定位、參數調整 vs routing 判準 | architecture |
| 00-foundations/01-first-principles.md | 標準 RAG 四假設、五種崩潰形態 | constraint |
| 01-taxonomy/00-classification-dimensions.md | 五座標維度（時機/依據/次數/輸出/對象） | pattern |
| 01-taxonomy/01-query-taxonomy-design.md | Query Taxonomy 設計、from-log 歸納流程 | architecture |
| 02-implementation/routing-methods.md | 規則/embedding/LLM 三層 cascade，全庫最完整可執行程式碼 | pattern + tool |
| 03-advanced-techniques/README.md | 導覽 + 選擇指南 | 待分類 |
| 03-advanced-techniques/00~03（4 篇） | Adaptive-RAG／CRAG／Self-RAG／Agentic，**全部 STUB** | pattern |
| 04-engineering/langgraph-implementation.md | BaseRouter ABC、LangGraph 骨架、多租戶隔離，全庫工程面最完整 | architecture + tool |
| 05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md | 8 條評估指標總覽 | constraint |
| 05-evaluation/…/指標及例子/README.md + 01~08（9 篇） | 同一份 10 題 eval set 逐條算給你看每個指標看見/藏起什麼 | pattern（worked example） |
| 05-evaluation/01-eval-set-sample-size.model.md | Wilson score CI，決定每類樣本量 | tool |
| 05-evaluation/02-eval-set-construction.spec.md | eval set 建構協定（每類≥20/邊界案例≥20%/雙人標註>90%） | constraint |
| 05-evaluation/03-cascade-router-eval.log.md | Cascade router 實測記錄，**needs-data 空骨架** | 待分類 |
| 05-evaluation/04-embedding-router-threshold-curve.log.md | Threshold 曲線實測，**needs-data 空骨架，阻塞於上一篇** | 待分類 |
| 05-evaluation/05-router-eval-ci-pipeline.spec.md | Router eval CI pipeline，程式碼完整 | tool |
| 06-production/00-production-considerations.md | 延遲/成本/快取/觀測/上線策略/7 種 Failure Modes | constraint |
| 06-production/01-tenant-isolation-test-protocol.spec.md | 跨租戶注入 pytest 協定 | constraint |
| 06-production/02-router-fallback-chain.spec.md | LLM→embedding→規則→default 降級鏈 | pattern |
| 07-anti-patterns/anti-patterns.md | 11 條反模式對照表 | anti-pattern |
| 08-learning-path/00~02（3 篇） | 四週計畫／讀物清單／面試 Q&A | 待分類 |
| 09-decision-layer/00~08（9 篇） | 決策經濟學模型與 ADR | tool / constraint（ADR 另計） |
| appendix/00-decision-cards.md | 4 張速查決策卡 | constraint |
| appendix/01-glossary.md | 10 個術語定義 | 待分類 |
| appendix/02-summary.md | 一句話總結 | 待分類 |

---
## 二、Concept 表（Phase 2）

### Retrieval / Routing 核心層
| Concept | 類型 | 定義 | Implication | Source |
|---|---|---|---|---|
| Routing 位置與代價不對稱 | architecture | Routing 在 retrieval 層最上游；做錯代價（~80% 品質下降）遠高於 rerank/hybrid（~10%） | 任何 routing 相關 code review 要把它當系統層風險看 | `00-mental-model.md` |
| 參數 vs Routing 判準 | constraint | 差異可用參數表達（如 k 值）就不要做 router | 新增分支前先問「能不能用一個參數解決」 | `00-mental-model.md` |
| 標準 RAG 四假設與五種崩潰 | constraint | `get_relevant_documents` 隱含答案存在/集中/可語意檢索/單次夠用四假設；違反即崩潰 | 每個崩潰對應一條必須存在的獨立路徑 | `01-first-principles.md` |
| Routing 與其他技術的層級關係 | architecture | Routing=選路徑（系統層）；rewrite/hybrid/rerank=改善路徑內表現 | 不要把 routing 當 rerank 的替代品 | `01-first-principles.md` |
| 五個正交座標維度 | pattern | 時機/依據/次數/輸出/對象 | 用五維度定位任何 routing 設計 | `00-classification-dimensions.md` |
| Static vs Agentic 判準 | constraint | 正確路徑能否從 query 本身決定？能→static；需先看中間結果→agentic | 80%+ 流量用 static | `00-classification-dimensions.md` |
| Post-retrieval routing 性價比最高 | pattern | 檢索後加一個 if 判斷分數 | 優先於完整 pre-retrieval router | `00-classification-dimensions.md`, `01-crag.md` |
| Query Taxonomy 七類（**已拍板**） | architecture | LOOKUP(default)/GLOBAL/METADATA/MULTI_HOP/OUT_OF_SCOPE/NO_RETRIEVAL/META | 決定 router 輸出空間與各分支下游處理；已達 4–7 類上限 | `01-query-taxonomy-design.md`、`08-no-retrieval-branch-integration.adr.md`（已拍板） |
| NO_RETRIEVAL ≠ OUT_OF_SCOPE | constraint | 前者常識性問題不需檢索但正常作答；後者與知識庫無關該拒答 | 兩者範例集需刻意區分，避免誤判成拒答 | `08-no-retrieval-branch-integration.adr.md` |
| FOLLOW_UP 非類別 | constraint | 缺 context 無法分類，需在 router 前做對話歷史消歧 | Query Resolver 是獨立於 router 的必要前置步驟 | `01-query-taxonomy-design.md`, `langgraph-implementation.md` <u>Section 6.2</u> |
| Taxonomy 設計五原則 | constraint | 4–7 類／互斥／可判定(>90%)／有下游差異／有 default | Router accuracy 上限由 taxonomy 品質決定 | `01-query-taxonomy-design.md` <u>Section 3.1</u>、<u>Section 3.4</u> |
| 從 log 歸納 taxonomy 流程 | pattern | 收集 200–500 條真實 query → clustering → 人工合併「路徑相同」的群 | 不要憑空設計 taxonomy | `01-query-taxonomy-design.md` <u>Section 3.3</u> |
| 三層 Cascade Router | pattern+tool | 規則(<1ms,~30%)→embedding(~20ms,~60%)→LLM(~500ms,~10%) | 實作順序與程式碼骨架依據 | `routing-methods.md` <u>Section 4.5</u> |
| Embedding router 取 max 不取 centroid，threshold=0.70（**已拍板**） | constraint | 用範例 query embedding，取最相似單點 | 避免類別內多樣性稀釋判斷力 | `routing-methods.md` <u>Section 4.3</u> |
| Confidence 來源選擇 | constraint | 相似度分數/logprobs 可信；LLM 自報信心不可信 | 觀測與 threshold 設計不能用 LLM 自報信心 | `routing-methods.md` <u>Section 4.4</u> |

---
### 工程實作層
| Concept | 類型 | 定義 | Implication | Source |
|---|---|---|---|---|
| BaseRouter ABC + NoOpRouter | architecture | 各 router 實作共用介面；NoOp 回傳固定 LOOKUP | 開/關 router 共用同一程式碼路徑 | `langgraph-implementation.md` <u>Section 6.1</u> |
| Pre-router 對話歷史處理 | pattern | Query Resolver 拆出 FOLLOW_UP 決策 | router taxonomy 回到乾淨狀態 | `langgraph-implementation.md` <u>Section 6.2</u> |
| LangGraph 骨架 | architecture | `RAGState` + `add_conditional_edges`，confidence<0.70 保底走 LOOKUP | 定義 graph 節點與分派邏輯 | `langgraph-implementation.md` <u>Section 6.3</u> |
| GLOBAL 用 document summary index | pattern | ingestion 階段預生成摘要存 DB | 需加版本追蹤欄位 | `langgraph-implementation.md` <u>Section 6.4</u> |
| METADATA 禁 text-to-SQL | constraint | 改用白名單參數化查詢字典 | 犧牲彈性換多租戶安全 | `langgraph-implementation.md` <u>Section 6.4</u>, `anti-patterns.md` |
| Router 落在 TTFT 之前 | pattern | 需 emit streaming status event | 前端需接 routing event | `langgraph-implementation.md` <u>Section 6.5</u> |
| 租戶隔離不依賴 router | constraint | leaf node 強制注入 `knowledge_base_id` | 安全邊界必須是確定性強制項 | `langgraph-implementation.md` <u>Section 6.6</u> |
| Gemini-only（**已拍板**，取代原 model routing ADR） | constraint | 不做 Ollama/Gemini 動態 model routing | LLM 層一律呼叫 Gemini，省一次額外分類呼叫 | `05-model-routing-integration.adr.md`（已拍板） |

---
### 評估層
| Concept | 類型 | 定義 | Implication | Source |
|---|---|---|---|---|
| Router 需獨立評估 | constraint | router 錯誤會偽裝成 retrieval 錯誤 | 必須有 `expected_route` + confusion matrix | `00-evaluation-and-metrics.md` <u>Section 7.1</u> |
| Eval set schema | tool | `query/expected_route/gt_chunks/source/is_boundary_case` | router-only eval 與完整 eval 共用同一批資料 | `00-evaluation-and-metrics.md` <u>Section 7.2</u> |
| 8 條評估指標 | pattern | accuracy/per-class recall/confusion matrix/cost-weighted error/latency/confidence 分佈/downstream success/route 分佈漂移 | 任何一條單獨看都會誤導 | `00-evaluation-and-metrics.md` <u>Section 7.3</u> |
| Cost-weighted error 偏誤方向 | constraint | 誤拒代價 > 誤答代價 | Threshold 設計方向的直接依據 | `00-evaluation-and-metrics.md` <u>Section 7.4</u> |
| CI 回歸機制 | constraint+tool | Router-only eval 每次 commit 跑，掉幅超門檻擋 merge | 具體 CI 工具未定案（見〇-5） | `05-router-eval-ci-pipeline.spec.md` |
| Wilson CI 樣本量模型（**已拍板，每類≥20**） | tool | 用 Wilson score CI 算 per-class accuracy 信賴區間 | n=15 時區間寬 ~39pp，不足以下結論 | `01-eval-set-sample-size.model.md` |
| Eval set 建構協定 | constraint | 每類≥20條、邊界案例≥20%、雙人標註一致率>90% | 一致率不達標要回頭修 taxonomy | `02-eval-set-construction.spec.md` |
| Cascade router 實測（待補） | tool | 拿真實 query 跑三層 cascade，記錄各層攔截率與≥1則誤判 | 目前是空骨架 | `05-evaluation/03-cascade-router-eval.log.md` |
| Threshold accuracy-coverage curve | tool | 掃 0.5→0.9 找拐點 | 阻塞於上一篇有真實資料；已暫定 0.70 作起點 | `05-evaluation/04-embedding-router-threshold-curve.log.md` |
| 沒有單一指標給完整圖像 | constraint | 8 指標互補案例 | 上線監控要並列多指標 | `指標及例子/README.md` |

---
### Production / Ops 層
| Concept | 類型 | 定義 | Implication | Source |
|---|---|---|---|---|
| 延遲預算與優化順序 | constraint | 條件觸發 resolution→router 改 embedding→快取→樂觀並行 | 效能優化的優先順序不能顛倒 | `00-production-considerations.md` <u>Section 8.1</u> |
| 成本優化 | constraint | 用便宜模型/短 prompt/embedding 化 | Router 呼叫量=總查詢量，單位成本極敏感 | `00-production-considerations.md` <u>Section 8.2</u> |
| 快取策略 | pattern | query embedding 快取 + route decision 快取，key 含 tenant context | 快取 key 錯誤會跨租戶洩漏 | `00-production-considerations.md` <u>Section 8.3</u> |
| 觀測 schema | tool | `trace_id/route/confidence/router_latency_ms/router_version/...` | `router_version` 是歸因 accuracy 變化的關鍵欄位 | `00-production-considerations.md` <u>Section 8.4</u> |
| 上線階梯 | pattern | Shadow→單分支(GLOBAL)→逐步開放→持續監控 | 不可一次全開 | `00-production-considerations.md` <u>Section 8.5</u> |
| 7 種 Failure Modes | constraint | 含 prompt injection、租戶洩漏 | 每種都要有對應防禦設計 | `00-production-considerations.md` <u>Section 8.6</u> |
| 租戶隔離驗證協定 | constraint+tool | 用 A 租戶 session 夾帶 B 的 filter，斷言結果不含 B 內容 | 0 容忍測試 | `01-tenant-isolation-test-protocol.spec.md` |
| Router 故障降級鏈 | pattern+tool | LLM(0.8s)→embedding(0.1s)→規則(0.05s)→default | Router 掛不等於服務掛 | `02-router-fallback-chain.spec.md` |

---
### Router 延遲優化 Practices（使用者直接指定，擴充自 notes）
> 這 3 項不是從 notes 逐字萃取，而是使用者在既有「延遲預算」「快取策略」概念之上直接指定的具體落地技術，已寫入 `CLAUDE.md`「核心設計決策」。

| Concept | 類型 | 定義 | Implication | Source |
|---|---|---|---|---|
| Prompt caching | pattern | LLM router 呼叫時，把固定的 taxonomy instructions/few-shot 範例與逐請求變動的 query 分開組裝，讓 provider（Gemini）端的 prompt cache 命中，省下重複前綴的處理時間與 token 成本 | cascade 第三層每次呼叫都重複貼相同的分類定義，是目前骨架中最容易忽略的延遲/成本來源；`LLMRouter` 實作時 prompt 組裝順序（固定前綴在前、query 在後）要固定，否則快取失效 | 使用者新增；呼應 `00-production-considerations.md` <u>Section 8.2</u>（用便宜模型/短 prompt）的方向，但 prompt caching 本身未見於原 notes |
| Router + Retriever 投機並行 | pattern | 不等 router 決策完成，先對最可能路徑（default `LOOKUP`）發起檢索；router 判定路徑一致就沿用結果，判定不同才丟棄重跑 | 需要 asyncio 任務層級的取消/丟棄機制，且只對 default 路徑投機，不能對每個分支都預發（成本會爆） | 這是原 notes 已有概念的正式落地：`00-production-considerations.md` <u>Section 8.1</u>「樂觀並行 —— router 與 dense retrieval 同時發，router 若判定不需要就丟棄」 |
| Semantic cache | pattern | Route decision 快取從單純「normalize+hash 精確匹配」升級為「向量相似度找語意相近的歷史 query，直接複用其 route decision」 | 命中率高於 exact-hash，但需要獨立的相似度門檻（不可沿用 embedding router 的 threshold）與 tenant-scoped key，且要處理「快取命中但其實 taxonomy 已改版」的失效問題（可比照 `router_version`） | 使用者新增，擴充自 `00-production-considerations.md` <u>Section 8.3</u>「Route decision 快取（可快取數小時）」——原 notes 只提精確 key，未提語意相似度匹配 |

---
### 決策經濟學層（09-decision-layer）
| Concept | 類型 | 定義 | Implication | Source |
|---|---|---|---|---|
| 既有隱性 baseline router | constraint | per-user ChromaDB collection + `knowledge_base_id` filter | 新 router 要打敗的對象 | `00-baseline-router-audit-protocol.spec.md` |
| 誤判成本矩陣 | tool | 相對倍數法把定性代價排序轉成量化權重 | 示範權重(10/20/5/1)未經校準，需真實資料 | `02-misclassification-cost-matrix.model.md` |
| 路由 vs 不路由期望成本 | tool | `E[cost｜router]` vs `E[cost｜no_router]` 顯式公式 | 決定要不要上線 router 的核心論證 | `03-route-vs-no-route-expected-cost.model.md` |
| Model routing ADR（**已拍板：只用 Gemini**） | constraint | 原三選項(A併入/B獨立/C固定對應)，實際拍板為更簡化的「不做動態 model routing」 | 移除選 Ollama 的路徑，全部走 Gemini | `05-model-routing-integration.adr.md` |
| Router 分層損益平衡 | tool | 升級便宜層→昂貴層需 `下游節省 > 邊際成本` | 對 delta_accuracy 高度敏感 | `06-router-tier-cost-tradeoff.model.md` |
| 拒答代價不對稱規則 | constraint | `OUT_OF_SCOPE` 門檻應設得比其他類別高 | cost-weighted error 偏誤方向在拒答上的規則萃取 | `07-refusal-cost-asymmetry-rule.model.md` |
| NO_RETRIEVAL 分支整合 ADR（**已拍板：加入**） | constraint | 選項 A（獨立類別）已選定 | taxonomy 定案 7 類 | `08-no-retrieval-branch-integration.adr.md` |
| 決策卡經驗法則 | constraint | 非標準 RAG 佔比>15%才做 router | 全庫唯一不依賴真實數據可直接套用的定性判準 | `appendix/00-decision-cards.md` |

---
### 反模式（11 條，單獨列表不重複計入 constraint）
見 `07-anti-patterns/anti-patterns.md`：沒有 eval set 就加 router／一上來就做 agentic／taxonomy 12 類／參數差異當分類理由／text-to-SQL／租戶隔離靠 router／router 讀文件內容／default=拒答／不做獨立 eval／改 prompt 不記版本／因流行做 agentic。

---
### 進階技術（STUB，未列入正式 concept，僅記錄方向）
Adaptive-RAG（NO_RETRIEVAL 的理論來源，已落地）／CRAG（post-retrieval evaluator）／Self-RAG（reflection token，不建議實作）／Agentic Routing（護欄五件套）。見 `03-advanced-techniques/`。

---
## 三、Folder Structure ↔ Concept 對照

| 目錄 | 責任邊界 | 對應 concept |
|---|---|---|
| `routing/taxonomy.py` | 定義 7 類 route 與 default | Query Taxonomy 七類、Taxonomy 設計五原則 |
| `routing/resolver.py` | FOLLOW_UP 消歧 | Pre-router 對話歷史處理 |
| `routing/router/*` | 三層 cascade 各自實作 + 組合 + 降級鏈 + 投機並行 | 三層 Cascade Router、BaseRouter ABC、故障降級鏈、Router+Retriever 投機並行 |
| `routing/cache/*` | Prompt caching 與 semantic cache | Prompt caching、Semantic cache |
| `routing/branches/*` | 7 個 leaf node 的下游處理（含 `no_retrieval.py`、`meta.py`） | NO_RETRIEVAL≠OUT_OF_SCOPE、GLOBAL summary index、METADATA 白名單查詢 |
| `routing/graph.py` | LangGraph 組裝與分派 | LangGraph 骨架 |
| `eval/eval_set/` | 標註資料，7 類每類 ≥20 條 | Eval set schema、Wilson CI 樣本量模型 |
| `eval/metrics.py` | 8 指標計算 | 8 條評估指標、Cost-weighted error 偏誤方向 |
| `eval/sample_size.py` | 統計驗證 | Wilson CI 樣本量模型 |
| `eval/ci_pipeline/` | 自動化回歸 | CI 回歸機制（工具未定案） |
| `decision/*` | 成本模型與 ADR | 誤判成本矩陣、期望成本、tier 損益平衡、已拍板的 model-routing/no-retrieval ADR |
| `ops/observability.py` | 觀測 schema | 觀測 schema、`router_version` |
| `ops/tenant_isolation_tests/` | 安全測試 | 租戶隔離不依賴 router |

> derive 模式產出，獨立於筆記 repo 現有的 `00-foundations/…/09-decision-layer/` 目錄——那是知識組織方式，這是實作組織方式。

---
## 四、狀態總帳（可信度）

不重複列，見 [progress.md](../progress.md) 的「累積 VERIFY 標記清單」（16 條待查證項目，包括哪些數字是示範值）。**新增提醒**：`09-decision-layer` 筆記裡的 Ollama/Gemini 成本比較示範數字，因本專案已拍板只用 Gemini，套用前需重新用 Gemini 實際定價校準，不能直接沿用。
