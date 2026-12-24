---
title: RAG Routing 知識缺口分析
aliases: [RAG routing gap analysis]
tags: [rag, routing, gap-analysis]
created: 2026-08-07
related: ["[[00-evaluation-and-metrics]]"]
---

# RAG Routing 知識缺口分析

> 分析對象：`advanced/rag_routing/`（19 篇筆記 + 1 個 README 索引）
> Canonical 拆解軸：**決策理論軸**（已與作者確認）
> ACTIVE_DELIVERABLE：AsistAi 的 routing 層 + 50–100 條標註 query 的 routing eval set，能跑出 routing accuracy 並與「不路由」baseline 對比（已與作者確認維持原樣）

---
## 步驟 A — 現況盤點

| 檔案 | 標題 | 字數 | 實際涵蓋概念 | 深度 |
|---|---|---|---|---|
| `README.md` | 總索引 | 233 | 全書導覽 + routing 之後的 RAG 全景路線圖 | 索引，不計深度 |
| `00-foundations/00-mental-model.md` | Part 0 心智模型 | 179 | RAG 三層架構、routing 在其中位置、「參數調整 vs routing」判準 | SHALLOW |
| `00-foundations/01-first-principles.md` | Part 1 第一性原理 | 217 | 標準 RAG 四假設、五種崩潰形態、崩潰→路徑對照表 | SHALLOW |
| `01-taxonomy/00-classification-dimensions.md` | Part 2 分類學 | 490 | 五座標維度（時機/依據/次數/輸出/對象）、static vs agentic 判準、座標總表 | SHALLOW |
| `01-taxonomy/01-query-taxonomy-design.md` | Part 3 Taxonomy 設計 | 230 | 通用類別（LOOKUP/GLOBAL/METADATA/MULTI_HOP/OUT_OF_SCOPE/META）、從 log 歸納流程、設計原則 | SHALLOW |
| `02-implementation/routing-methods.md` | Part 4 實作方法 | 520 | 方法比較表、規則/Embedding/LLM structured output/混合 cascade，皆附可執行程式碼 | SHALLOW（全庫最強） |
| `03-advanced-techniques/README.md` | Part 5 導覽 | 69 | 四技術一覽 + 選擇指南 | STUB |
| `03-advanced-techniques/00-adaptive-rag.md` | 5.1 Adaptive-RAG | 52 | 複雜度分級策略概念 | STUB |
| `03-advanced-techniques/01-crag.md` | 5.2 CRAG | 58 | Correct/Ambiguous/Incorrect 三分支概念 | STUB |
| `03-advanced-techniques/02-self-rag.md` | 5.3 Self-RAG | 56 | reflection token 概念 | STUB |
| `03-advanced-techniques/03-agentic-routing.md` | 5.4 Agentic Routing | 63 | ReAct 迴圈 + 護欄清單 | STUB |
| `04-engineering/langgraph-implementation.md` | Part 6 工程實作 | 452 | BaseRouter ABC、NoOpRouter、pre-router 對話處理、完整 LangGraph 骨架程式碼、各分支下游處理、多租戶隔離 | SHALLOW（全庫工程面最強） |
| [00-evaluation-and-metrics.md](05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md) | Part 7 評估 | 231 | golden set 格式、指標清單、confusion matrix、cost-weighted error、CI 回歸門檻 | SHALLOW |
| `06-production/00-production-considerations.md` | Part 8 Production | 270 | 延遲預算、成本、快取、觀測 schema、上線策略（shadow mode）、Failure Modes 表 | SHALLOW |
| `07-anti-patterns/anti-patterns.md` | Part 9 Anti-patterns | 148 | 11 條反模式對照表 | SHALLOW |
| `08-learning-path/00-four-week-plan.md` | 10.1 四週計畫 | 182 | 學習排程 | 計畫，不計深度 |
| `08-learning-path/02-interview-qa.md` | 10.3 面試 Q&A | 61 | 4 題面試問答 | STUB |
| `08-learning-path/01-reading-list.md` | 10.2 必讀清單 | 86 | 論文/原始碼/工具清單 | STUB |
| `appendix/00-decision-cards.md` | 附錄 A 決策卡 | 109 | 4 張速查決策卡 | 速查表 |
| `appendix/01-glossary.md` | 附錄 B 術語表 | 91 | 10 個術語定義 | 速查表 |
| `appendix/02-summary.md` | 附錄 C 總結 | 30 | 一句話總結 | 速查表 |

**Outbound links**：全部檔案間互連結均指向實際存在的檔案；`README.md` 對外連結的 `../rag_techniques/*` 子資料夾也確認存在。**沒有發現指向不存在筆記的連結。**

**系統性發現**：全庫沒有任何一篇達到 SOLID。最強的兩篇（`02-implementation/routing-methods.md`、`04-engineering/langgraph-implementation.md`）都有完整可執行程式碼，但都缺 EVIDENCE_TYPE 要求的「真實 query 跑出的路由結果，且含至少一個誤判案例」——這是全庫共同的缺口，不是單篇問題。`03-advanced-techniques/` 四篇技術筆記全部是作者自陳「深入學習待補」的 STUB。

---
## 步驟 B — Canonical 概念圖譜（決策理論軸）

獨立於現有筆記，圍繞「這個路由決策值不值得做、做得對不對、錯了怎麼辦」展開。

---
### 1. 問題可分性理論
- 1.1 Taxonomy 可分性驗證——inter-annotator agreement 作為 taxonomy 品質的必要條件（非模型能力上限）
- 1.2 類別粒度的過/欠擬合——「每類必須有獨立下游處理路徑」作為唯一合類/拆類判準
- 1.3 從非監督分群到監督 taxonomy 的轉換方法論——embedding clustering（KMeans/HDBSCAN）→ 人工合併 → taxonomy
- 1.4 複合/跨類 query 的正規化處理——single-label vs multi-label vs execution-plan 輸出型態的選擇準則
- 1.5 上下文依賴類別的消歧（FOLLOW_UP/指代消解）——為何不該是一個 route，而應是 router 前的獨立轉換步驟
- 1.6 Query 複雜度分類作為獨立決策軸——「要不要檢索」與「往哪裡檢索」的解耦（Adaptive-RAG 式）

---
### 2. 決策粒度與時機
- 2.1 Static vs Dynamic（Agentic）決策的形式化判準——「正確路徑是否可由 query 本身唯一決定」，及其對延遲/成本/可測試性的影響
- 2.2 Pre-retrieval / Post-retrieval / Iterative 三種決策時機的成本-效益比較
- 2.3 決策粒度的分層退火（Cascade）設計——規則→embedding→LLM 的漸進式升級觸發條件
- 2.4 Reflection/Internalized 決策 vs 外掛式決策的取捨（Self-RAG vs pipeline router）
- 2.5 路由對象的正交性——Data source / Index / Prompt / Model / Tool 五種對象共享同一決策框架，但成本結構與可觀測性不同
- 2.6 Model routing（RouteLLM 式）在 Ollama/Gemini 混用場景下的具體決策設計

---
### 3. 成本模型
- 3.1 誤判成本矩陣的建構方法——為每組（真實類別, 預測類別）標定不對稱代價，而非只看 overall accuracy
- 3.2 拒答（refuse/OUT_OF_SCOPE）在成本模型中的特殊地位
- 3.3 Threshold 選擇的 accuracy-coverage trade-off——用標註集掃描 threshold 畫 curve，找拐點
- 3.4 「不路由」在期望成本上何時優於「路由」的顯式運算——E[cost｜router] vs E[cost｜no router]
- 3.5 Router 自身邊際成本 vs 節省的下游成本的損益平衡點
- 3.6 隱性 router（既有 per-tenant/collection 隔離機制）的成本模型——新 router 必須在期望成本上顯著優於既有機制才值得上線

---
### 4. 度量與驗證方法論
- 4.1 Router-only eval 與 end-to-end RAG eval 的解耦——「router 錯誤會偽裝成 retrieval 錯誤」
- 4.2 Confusion matrix 作為診斷工具——從混淆對反推 taxonomy 缺陷或訓練資料缺陷
- 4.3 標註資料集的建構與規模估計——每類最少樣本數、邊界案例注入比例
- 4.4 A/B 或 shadow 對照實驗設計——router-on vs router-off（NoOp）的答案品質對照
- 4.5 Router 的統計顯著性與樣本量——小樣本（50–100 條）多類別下 per-class accuracy 的可信度
- 4.6 CI 回歸與 drift 偵測——router_version 追蹤、accuracy 掉幅門檻的可歸因性
- 4.7 Confidence 校準與可信度來源的選擇——LLM 自報信心 vs embedding similarity vs logprobs

---
### 5. 系統性容錯與降級
- 5.1 Default route 的選擇邏輯——為何 fallback 該是標準 RAG 而非拒答
- 5.2 NoOp/直通模式作為架構強制項——讓「有 router」與「無 router」共用同一條程式碼路徑
- 5.3 租戶隔離與 router 決策的解耦原則——安全邊界必須是確定性強制注入，不可依賴機率性元件
- 5.4 Router 單點故障的降級鏈設計——timeout → 降級規則 router → 降級 default，各層延遲代價
- 5.5 Prompt injection 面在 router 層的防禦——router 只讀 user query 的邊界劃分
- 5.6 Agentic 分支失控的護欄設計——recursion limit、token/成本上限、去重、全域 timeout
- 5.7 上線策略作為風險遞增的階梯——shadow mode → 單分支 → 逐步開放，每階段的具體晉級指標

---
### 6. 決策同構性（跨路由對象）
- 6.1 Query routing 與 Model routing 的決策框架同構性
- 6.2 Tool routing/Agent 選工具與 RAG 選子系統的同一本質
- 6.3 Index routing（summary index vs chunk index vs graph index）作為資料結構層級的路由決策

---
## 步驟 C — 比對

| # | Canonical 概念 | 狀態 | 缺什麼 / 在哪 |
|---|---|---|---|
| 1.1 | Taxonomy 可分性驗證 | COVERED_SHALLOW | `01-taxonomy/01-query-taxonomy-design.md` <u>Section 3.1</u>/<u>Section 3.4</u> 有一致率>90%判準，缺可運行程式碼與「一致率未達標時如何修正」的真實案例 |
| 1.2 | 類別粒度過/欠擬合 | COVERED_SHALLOW | `01-taxonomy/01-query-taxonomy-design.md` <u>Section 3.4</u> + `07-anti-patterns` 有規則，但「12 類 accuracy 崩潰」無真實數字佐證 |
| 1.3 | 分群→taxonomy 轉換方法論 | COVERED_SHALLOW | `01-taxonomy/01-query-taxonomy-design.md` <u>Section 3.3</u> 有步驟，缺 clustering 程式碼與真實 200–500 條 query 跑出的結果 |
| 1.4 | 複合/跨類輸出型態 | COVERED_SHALLOW | `01-taxonomy/00-classification-dimensions.md` 維度四僅描述，無 execution-plan 實作 |
| 1.5 | FOLLOW_UP 消歧步驟 | COVERED_SHALLOW | `04-engineering/langgraph-implementation.md` <u>Section 6.2</u> 只有文字描述的啟發式規則，無 code、無評估數據 |
| 1.6 | Query 複雜度獨立決策軸 | COVERED_SHALLOW | `03-advanced-techniques/00-adaptive-rag.md` 是 STUB（52字），自陳「深入學習待補」 |
| 2.1 | Static vs Dynamic 形式化判準 | COVERED_SHALLOW | `01-taxonomy/00-classification-dimensions.md` 維度三最完整，但缺誤判情境（選錯 static/agentic 的代價）與真實案例 |
| 2.2 | Pre/Post/Iterative 時機成本效益 | COVERED_SHALLOW | `01-taxonomy/00-classification-dimensions.md` 維度一 + `01-crag.md`（STUB） |
| 2.3 | Cascade 分層退火設計 | COVERED_SHALLOW | `02-implementation/routing-methods.md` <u>Section 4.5</u>，全庫最扎實一段（有完整 code + 延遲估計），僅缺 EVIDENCE_TYPE 要求的真實誤判案例 |
| 2.4 | Reflection vs 外掛決策取捨 | COVERED_SHALLOW | `03-advanced-techniques/02-self-rag.md` 是 STUB（56字） |
| 2.5 | 路由對象正交性 | COVERED_SHALLOW | `01-taxonomy/00-classification-dimensions.md` 維度五有表格，但 Index/Prompt/Tool routing 均只有一行帶過 |
| 2.6 | Model routing 在 Ollama/Gemini 場景的應用 | MISSING | 僅 `00-classification-dimensions.md` 維度五提及 RouteLLM「值得注意」，未連結到 AsistAi 實際的 Ollama+Gemini 混用場景，無成本模型、無 code |
| 3.1 | 誤判成本矩陣建構方法 | COVERED_SHALLOW | [00-evaluation-and-metrics.md](05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md) <u>Section 7.4</u> 有方向性排序表，缺量化權重公式 |
| 3.2 | 拒答代價特殊地位 | COVERED_SHALLOW | 散見 `00-evaluation-and-metrics.md` <u>Section 7.4</u> + `00-production-considerations.md` <u>Section 8.6</u> + `anti-patterns.md`，有共識但未整合成單一決策規則 |
| 3.3 | Threshold accuracy-coverage curve | MENTIONED_ONLY | `02-implementation/routing-methods.md` <u>Section 4.3</u> 與 `00-production-considerations.md` <u>Section 8.1</u> 各一句話提及方法，從未真正跑出一條 curve |
| 3.4 | 「不路由」期望成本顯式運算 | **MISSING** | 僅 `appendix/00-decision-cards.md` 的定性經驗法則（「佔比>15%→要」），沒有任何 E[cost] 公式或數值比較框架 |
| 3.5 | Router 邊際成本 vs 下游節省的損益平衡 | MISSING | `00-production-considerations.md` <u>Section 8.2</u> 只有「用最便宜模型」等定性建議，無損益平衡計算 |
| 3.6 | 既有隱性 router 的成本模型 | **MISSING** | 全庫完全未討論 AsistAi 現有的 per-user collection + `knowledge_base_id` filter 這個既有機制的準確率/成本/失敗模式 |
| 4.1 | Router-only eval 解耦 | COVERED_SHALLOW | `00-evaluation-and-metrics.md` <u>Section 7.1</u> 論述清楚，例子（「30% 的 GLOBAL 被誤判」）是假想而非真實觀測 |
| 4.2 | Confusion matrix 診斷工具 | COVERED_SHALLOW | `00-evaluation-and-metrics.md` <u>Section 7.3</u>/<u>Section 7.5</u>，全部是假想範例，無真實 confusion matrix |
| 4.3 | 標註資料集建構與規模估計 | COVERED_SHALLOW | `00-evaluation-and-metrics.md` <u>Section 7.2</u> + `00-four-week-plan.md` 有「每類 20 條」「100 條」等經驗數字，無統計依據 |
| 4.4 | A/B / shadow 對照實驗設計 | COVERED_SHALLOW | `00-production-considerations.md` <u>Section 8.5</u> + `00-four-week-plan.md` Week2 有流程，缺顯著性判斷方法 |
| 4.5 | 統計顯著性與樣本量 | **MISSING** | 全庫無任何討論；直接關係到 ACTIVE_DELIVERABLE 的 50–100 條 eval set 是否有統計意義 |
| 4.6 | CI 回歸與 drift 偵測 | COVERED_SHALLOW | `00-evaluation-and-metrics.md` <u>Section 7.6</u> + `00-production-considerations.md` <u>Section 8.4</u>，門檻「掉 3%」無依據來源，無 CI pipeline 程式碼 |
| 4.7 | Confidence 校準比較 | COVERED_SHALLOW | `routing-methods.md` <u>Section 4.4</u> 列舉三種方法，無比較實驗、無真實分佈數據 |
| 5.1 | Default route 選擇邏輯 | COVERED_SHALLOW | 散見多篇，一致但未整合成單一小節 |
| 5.2 | NoOp/直通模式架構強制 | COVERED_SHALLOW | `langgraph-implementation.md` <u>Section 6.1</u> 有具體 code，缺 ablation 實際怎麼跑的展開 |
| 5.3 | 租戶隔離與 router 解耦 | COVERED_SHALLOW | `langgraph-implementation.md` <u>Section 6.6</u> + `00-production-considerations.md` Failure Modes，決策邊界與誤判成本講得最好，但無可驗證測試方法（單元測試/pen-test）與端到端 code |
| 5.4 | Router 故障降級鏈 | MENTIONED_ONLY | `00-production-considerations.md` <u>Section 8.6</u> 僅一行「timeout+降級」，無具體數值、無 code |
| 5.5 | Prompt injection 防禦邊界 | COVERED_SHALLOW | `00-production-considerations.md` <u>Section 8.6</u> + `anti-patterns.md`，原則清楚，無攻擊測試案例 |
| 5.6 | Agentic 護欄五件套 | COVERED_SHALLOW | `03-agentic-routing.md` 是 STUB（63字），僅列清單無實作 |
| 5.7 | 上線階梯與晉級指標 | COVERED_SHALLOW | `00-production-considerations.md` <u>Section 8.5</u>，流程清楚但缺具體晉級門檻數字 |
| 6.1 | Query routing 與 Model routing 同構性 | MENTIONED_ONLY | `00-classification-dimensions.md` 維度五一句話 + `01-reading-list.md` 提及論文 |
| 6.2 | Tool routing/Agent 本質 | MENTIONED_ONLY | `00-classification-dimensions.md` 維度五一行 + `03-agentic-routing.md` 一句話 |
| 6.3 | Index routing 抽象概念 | MENTIONED_ONLY | 抽象概念本身只在維度五表格一行；具體案例（summary index）在 `langgraph-implementation.md` <u>Section 6.4</u> 有較好展開，但未連結回「這是一種 index routing」的抽象框架 |

**COVERED_SOLID：0 項。**

---
## 步驟 D — 優先次序與學習路徑

| # | 概念 | 優先級 | 前置概念 | 理由 |
|---|---|---|---|---|
| 3.6 | 既有隱性 router 的成本模型 | **P0** | 無 | 這是 AsistAi 的真實 baseline（CURRENT_CONTEXT 明示），不先量出它的準確率/成本，就無法對比新 router 是否值得上線 |
| 4.3+4.5 | 標註資料集建構 + 統計顯著性 | **P0** | 1.1 | ACTIVE_DELIVERABLE 明訂 50–100 條 eval set，若樣本量不足以支撐 per-class accuracy 的結論，整份 deliverable 會站不住腳 |
| 3.1 | 誤判成本矩陣量化 | **P0** | 3.6, 4.3 | 沒有量化的誤判代價，就無法把「router accuracy」轉成「值不值得上線」的商業判斷 |
| 3.4 | 「不路由」期望成本顯式運算 | **P0** | 3.1, 3.6 | 這是 ACTIVE_DELIVERABLE 要求的核心對比框架，也是 GOAL 中「為何選這種路由方式而非不路由」的直接答案；目前全庫僅有定性經驗法則，完全缺失 |
| 2.6 / 6.1 | Model routing 在 Ollama/Gemini 場景的應用 | **P0** | 2.5 | CURRENT_CONTEXT 明確標記這是「路由成本考量的關鍵變數」；若不在設計 routing 層時一併決定要不要做 model routing，之後會是昂貴的返工 |
| 2.3 補完 | Cascade 設計的真實誤判案例 | **P0** | 2.3（已有雛形）, 4.2 | 現有 `routing-methods.md` 的 cascade 設計已是全庫最完整的實作，唯一缺口是拿真實 query 跑出來、記錄至少一個誤判——這是 EVIDENCE_TYPE 硬性要求，也是 eval set 上線前最後一步 |
| 3.3 | Threshold accuracy-coverage curve | P1 | 4.3 | 目前只是一句話提及方法，需要用真實標註集跑一次才能定出實際門檻 |
| 4.1+4.2+4.6 | Router eval 與 CI pipeline 化 | P1 | 4.3, 3.1 | 把方法論（confusion matrix、drift 門檻）變成可重跑的腳本，供上線後持續監控 |
| 5.3 | 租戶隔離可驗證測試 | P1 | 5.2 | 原則已清楚，但沒有測試方法就無法在 CI 中防止未來的回歸 |
| 5.4 | 故障降級鏈具體化 | P1 | 5.1 | 目前只有一行原則，上線前需要具體 timeout 數值與演練 |
| 1.6 | Adaptive-RAG NO_RETRIEVAL 分支整合 | P1 | 1.2, 3.4 | 只有在「不路由」分析（3.4）顯示有一批查詢連檢索都不需要時，才值得投入這個分支 |
| 3.5 | Router 邊際成本/下游節省損益平衡 | P1 | 3.1 | 決定要不要做 embedding router 取代 LLM router 時的量化依據 |
| 3.2 | 拒答代價整合成單一規則 | P1 | 3.1 | 目前散落三處，需整合成一條可直接套用的 threshold 設計規則 |
| 4.7 | Confidence 校準比較實驗 | P2 | 2.3 | 除非現有 heuristic confidence 明顯失準，否則非急迫 |
| 5.6 | Agentic 護欄實測 | P2 | 1.6, 5.4 | 只有當 MULTI_HOP 佔比數據顯示 >10% 才需要投入 |
| 2.4 | Self-RAG 深化 | P2 | 2.1 | 需要 fine-tune 能力，AsistAi 現況不具備，優先級最低 |
| 6.2 / 6.3 | Tool/Index routing 抽象化 | P2 | 6.1 | 面試/概念完整性用途，非上線阻塞項 |

---
### 學習路徑（依 dependency 排序，涵蓋所有 P0 與 P1）

1. **量出 baseline**：分析既有 per-user collection + `knowledge_base_id` filter 的實際行為，抓一批真實 query 觀察它「不路由」時答錯在哪（3.6）
2. **設計 eval set 規模**：決定 50–100 條在 4–7 類別下是否足夠，若不夠先擴大或調整分層抽樣（4.3 + 4.5）
3. **標出誤判成本矩陣**：對每個混淆對標定量化代價（3.1），此時應同步跑一次現有 `02-implementation/routing-methods.md` 的 cascade router，故意收集至少一個真實誤判案例（2.3 補完）
4. **算出「不路由」的期望成本**：用步驟 1–3 的數字，顯式對比 E[cost｜router] vs E[cost｜no router]（3.4）——這一步的產出就是 ACTIVE_DELIVERABLE 要求的核心論證
5. **決定 model routing 是否併入同一層**：依 CURRENT_CONTEXT 的 Ollama/Gemini 成本結構，判斷要不要在同一個 router 決策中順便做 model routing（2.6/6.1）
6. **把方法論落成可重跑的 pipeline**：threshold curve（3.3）、confusion matrix + CI 回歸腳本（4.1/4.2/4.6）
7. **補齊上線前的容錯**：租戶隔離測試（5.3）、故障降級鏈的具體 timeout（5.4）、拒答代價規則整合（3.2）、router 邊際成本分析（3.5）
8. **視數據決定是否需要進階分支**：只有當步驟 4 的分析顯示有值得獨立處理的查詢類型，才進入 Adaptive-RAG NO_RETRIEVAL（1.6）或更複雜的技術（P2 項目）
