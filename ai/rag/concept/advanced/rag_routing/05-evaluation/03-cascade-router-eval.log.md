---
title: Cascade Router 實測記錄
aliases: [cascade router eval]
tags: [rag, routing, evaluation, log]
created: 2026-08-07
related: ["[[04-embedding-router-threshold-curve.log]]", "[[04-route-vs-no-route-decision.log]]", "[[02-eval-set-construction.spec]]", "[[02-misclassification-cost-matrix.model]]"]
type: evidence-log
status: needs-data
concept_id: "2.3"
prerequisites: [02-eval-set-construction.spec, 02-misclassification-cost-matrix.model]
last_reviewed: 2026-08-07
evidence_status: pending
---

# Cascade Router 實測記錄

## 對應的 spec/model

本篇記錄拿真實(或標註)query 跑 `02-implementation/routing-methods.md` <u>Section 4.5</u> 三層 cascade router(規則 → embedding → LLM)的結果,補上該篇原本缺少的「真實誤判案例」。

---
## 執行日期與版本

> TODO: 填入執行日期、`router_version`(對應 `06-production/00-production-considerations.md` <u>Section 8.4</u> 提到的版本追蹤欄位)、所用的 embedding 模型與 LLM 模型名稱。

---
## 數據結果

> TODO: 貼上這次執行的粗略統計(此處只需要初步的分層命中率,不必是完整 confusion matrix pipeline——完整自動化統計留給 `router-eval-ci-pipeline.spec`):
> - 各層(規則/embedding/LLM)實際攔截的比例,與 `02-implementation/routing-methods.md` <u>Section 4.5</u> 估計的 30%/60%/10% 比較
> - 整體 accuracy(相對於 [02-eval-set-construction.spec.md](02-eval-set-construction.spec.md) 產出的標註集)
> - 觀察到的平均延遲,與 `06-production/00-production-considerations.md` <u>Section 8.1</u> 的延遲預算比較

---
## 觀察到的誤判案例(至少 1 則)

> TODO: 記錄至少一則真實跑出來的誤判,需包含:
> - query 原文
> - `expected_route`(標註集裡的正確答案)
> - 實際被判成的 route,以及被哪一層(規則/embedding/LLM)攔下
> - 若是 embedding 層誤判:附上該 query 與各類別範例的相似度分數,判斷是 threshold 設太低還是範例集本身沒涵蓋這種問法
> - 這個誤判在 [02-misclassification-cost-matrix.model.md](../09-decision-layer/02-misclassification-cost-matrix.model.md) 中的代價評估
