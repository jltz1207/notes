# RAG Query Routing — 從零開始的完整筆記

> **定位**：這份筆記假設你已能寫出基本的 LangChain RAG，目標是把 routing 從「聽過的技術」變成「能設計、能實作、能評估、能在面試中講清楚」的能力。
>
> **讀法**：[00-foundations](00-foundations/00-mental-model.md) 建立心智模型（必讀）→ [01-taxonomy](01-taxonomy/00-classification-dimensions.md)–[02-implementation](02-implementation/routing-methods.md) 動手實作 → [03-advanced-techniques](03-advanced-techniques/README.md) 進階研究方向 → [04-engineering](04-engineering/langgraph-implementation.md)–[06-production](06-production/00-production-considerations.md) 工程化 → [08-learning-path](08-learning-path/00-four-week-plan.md) 學習路徑與練習。
>
> 每個資料夾對應筆記的一個主題區塊，刻意拆開是為了之後可以在同一個資料夾裡持續加深筆記（讀論文原始碼、補實驗結果、記錄踩坑），而不必再回頭改一份巨大的檔案。

---
## 目錄

- **[00-foundations](00-foundations/)** — 心智模型與第一性原理
  - [心智模型：Routing 在 RAG 全景中的位置](00-foundations/00-mental-model.md)（Part 0）
  - [第一性原理：為什麼需要 Routing](00-foundations/01-first-principles.md)（Part 1）
- **[01-taxonomy](01-taxonomy/)** — 分類學與 Taxonomy 設計
  - [分類學：Routing 的五個座標維度](01-taxonomy/00-classification-dimensions.md)（Part 2）
  - [Query Taxonomy 設計](01-taxonomy/01-query-taxonomy-design.md)（Part 3）
- **[02-implementation](02-implementation/)** — [實作方法：由淺入深](02-implementation/routing-methods.md)（Part 4）
- **[03-advanced-techniques](03-advanced-techniques/)** — 進階：Adaptive / Self-reflective RAG（Part 5）
  - [Adaptive-RAG](03-advanced-techniques/00-adaptive-rag.md) · [CRAG](03-advanced-techniques/01-crag.md) · [Self-RAG](03-advanced-techniques/02-self-rag.md) · [Agentic Routing](03-advanced-techniques/03-agentic-routing.md)
- **[04-engineering](04-engineering/)** — [工程實作（LangGraph、多租戶安全）](04-engineering/langgraph-implementation.md)（Part 6）
- **[05-evaluation](05-evaluation/)** — [評估（confusion matrix、CI 回歸）](05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md)（Part 7）
  - [Eval set 樣本量決策模型](05-evaluation/01-eval-set-sample-size.model.md) — 每類要多少樣本，accuracy 的變動才有統計意義
  - [Eval set 建構協定](05-evaluation/02-eval-set-construction.spec.md) — 建立下游共用的標註 query 集
  - [Cascade router 實測記錄](05-evaluation/03-cascade-router-eval.log.md) — 三層 cascade 的真實誤判案例（待執行）
  - [Embedding router threshold 曲線](05-evaluation/04-embedding-router-threshold-curve.log.md) — threshold 0.5→0.9 的掃描結果（待執行）
  - [Router eval CI pipeline](05-evaluation/05-router-eval-ci-pipeline.spec.md) — 每次 commit 自動跑 router-only eval 和 drift 偵測
- **[06-production](06-production/)** — [Production 考量（延遲、成本、上線策略）](06-production/00-production-considerations.md)（Part 8）
  - [租戶隔離驗證協定](06-production/01-tenant-isolation-test-protocol.spec.md) — 驗證 leaf node 強制注入 `knowledge_base_id` filter
  - [Router 故障降級鏈](06-production/02-router-fallback-chain.spec.md) — router timeout 或故障時的降級實作與數值
- **[07-anti-patterns](07-anti-patterns/)** — [Anti-patterns](07-anti-patterns/anti-patterns.md)（Part 9）
- **[08-learning-path](08-learning-path/)** — 學習路徑與練習（Part 10）
  - [四週動手計畫](08-learning-path/00-four-week-plan.md) · [必讀清單](08-learning-path/01-reading-list.md) · [面試 Q&A](08-learning-path/02-interview-qa.md)
- **[09-decision-layer](09-decision-layer/)** — 決策層：要不要 routing、誤判成本、分層與拒答規則
  - [Baseline router 稽核協定](09-decision-layer/00-baseline-router-audit-protocol.spec.md) · [Baseline 實測記錄](09-decision-layer/01-baseline-router-findings.log.md)（待執行）
  - [誤判成本矩陣](09-decision-layer/02-misclassification-cost-matrix.model.md) — 哪些混淆對要給不對稱的代價權重
  - [「不路由」vs「路由」期望成本比較](09-decision-layer/03-route-vs-no-route-expected-cost.model.md) · [決策記錄](09-decision-layer/04-route-vs-no-route-decision.log.md)（待執行）
  - [Model routing 是否併入同一層](09-decision-layer/05-model-routing-integration.adr.md) — 和 query routing 合併或分開
  - [Router 分層損益平衡](09-decision-layer/06-router-tier-cost-tradeoff.model.md) — 何時由規則 / embedding 升級到 LLM
  - [拒答代價的不對稱規則](09-decision-layer/07-refusal-cost-asymmetry-rule.model.md) — `OUT_OF_SCOPE` 的門檻該往哪裡偏
  - [NO_RETRIEVAL 分支是否併入 taxonomy](09-decision-layer/08-no-retrieval-branch-integration.adr.md)
- **[appendix](appendix/)** — [快速決策卡](appendix/00-decision-cards.md) · [術語表](appendix/01-glossary.md) · [一句話總結](appendix/02-summary.md)
- **[summary-notes](summary-notes/)** — [00–02 總結](summary-notes/00-to-02-summary.md) · [Static vs agentic](summary-notes/static-vs-agentic.md)
- **追蹤與索引** — [知識缺口分析](gap-analysis.md) · [決策層建置進度](progress.md) · [Concept index](docs/concept-index.md)

---
## Routing 之後：RAG 全景圖的下一站

按依賴關係排序，routing 之後值得依序攻克。本專案的 `rag_techniques` 已經開了其中幾個主題的資料夾，可以直接接著寫；沒有資料夾的（生成端、索引結構、進階）代表還沒開始，需要的話再新建。

```text
[已完成] Eval harness → Routing
    ↓
1. Retrieval 品質      hybrid + fusion (RRF) + rerank + contextual retrieval
2. Chunking 深化       semantic chunking、late chunking、parent-child
3. Query 端            rewriting、HyDE、decomposition、step-back prompting
4. 生成端              citation grounding、faithfulness 自檢、結構化輸出
5. 索引結構            summary index、GraphRAG、多向量檢索
6. 生產化              incremental reindex、embedding 版本遷移、成本與延遲預算
7. 進階                fine-tune embedding、多模態 RAG、long-context vs RAG 的取捨
```

**建議順序**：1 → 3 → 4 → 2 → 5 → 6 → 7。
理由：1 和 3 的投入產出比最高，4 是產品可信度的關鍵，2 最耗時且要重建索引，5 之後屬於進階選修。

**現有對應資料夾**（`ai/rag/advanced/rag_techniques/`）：
- 1 → [`hybrid-search/`](../rag_techniques/hybrid-search/)、[`reranking/`](../rag_techniques/reranking/)、[`contextual-retrieval/`](../rag_techniques/contextual-retrieval/)
- 2 → [`chunking/`](../rag_techniques/chunking/)
- 3 → [`query-transformation/`](../rag_techniques/query-transformation/)
- 6 → [`production-patterns/`](../rag_techniques/production-patterns/)
- 4、5、7 → 尚無專屬資料夾，開始深入研究時再建立

> 一句話總結見 [appendix/02-summary.md](appendix/02-summary.md)。
