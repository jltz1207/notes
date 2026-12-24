---
title: 「不路由」vs「路由」決策記錄
aliases: [route vs no route decision]
tags: [rag, routing, decision, log]
created: 2026-08-07
related: ["[[01-baseline-router-findings.log]]", "[[02-misclassification-cost-matrix.model]]", "[[03-cascade-router-eval.log]]", "[[03-route-vs-no-route-expected-cost.model]]"]
type: evidence-log
status: needs-data
concept_id: "3.4"
prerequisites: [03-route-vs-no-route-expected-cost.model]
last_reviewed: 2026-08-07
evidence_status: pending
---

# 「不路由」vs「路由」決策記錄

## 對應的 spec/model

本篇記錄用 [03-route-vs-no-route-expected-cost.model.md](03-route-vs-no-route-expected-cost.model.md) 的公式,代入真實資料算出的實際結果與最終決定。

**目前阻塞**:本篇需要 [01-baseline-router-findings.log.md](01-baseline-router-findings.log.md) 與 `05-evaluation/03-cascade-router-eval.log.md` 都先填入真實數字,才能算出有意義的結果。在那之前,以下欄位維持 TODO。

---
## 執行日期與版本

> TODO: 填入計算執行日期,以及所依賴的 baseline-router-findings.log / cascade-router-eval.log / misclassification-cost-matrix.model 各自的 `last_reviewed` 版本(確保三份輸入資料的時間點一致,不要混用不同時期的數字)。

---
## 數據結果

> TODO: 貼上實際代入 `expected_cost_no_router()` 與 `expected_cost_with_router()` 算出的兩個數字,並列出:
> - 每個 taxonomy 類別實際用的 `P(c)`、`baseline_accuracy(c)`、confusion rate 數字出處
> - `router_overhead_per_query` 的實際估計方式與數值
> - 最終結論:是否採用 router,以及決定生效的 threshold/前提條件

---
## 觀察到的誤判案例(至少 1 則)

> TODO: 從實際計算過程中,挑一個對結論影響最大的誤判案例(例如某類別的 confusion rate 特別高,直接決定了整體結果的方向),記錄:
> - query 原文
> - 真實類別 / 預測類別
> - 這個案例在成本矩陣中的權重,以及它對最終 E[cost] 的貢獻比例
