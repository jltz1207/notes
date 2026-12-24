---
title: 拒答代價的不對稱規則
aliases: [refusal cost asymmetry, OUT_OF_SCOPE threshold]
tags: [rag, routing, decision, cost]
created: 2026-08-07
related: ["[[03-route-vs-no-route-expected-cost.model]]", "[[04-embedding-router-threshold-curve.log]]", "[[02-misclassification-cost-matrix.model]]"]
type: decision-model
status: draft
concept_id: "3.2"
prerequisites: [02-misclassification-cost-matrix.model]
last_reviewed: 2026-08-07
---

# 拒答代價的不對稱規則

## 決策邊界

回答:threshold/信心門檻的設計方向該往哪裡偏。這是 [02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md) 一般方法論在 `OUT_OF_SCOPE`(拒答)這個特例上的規則萃取,適用於任何有拒答選項的 router 設計;不適用於沒有拒答分支的系統(所有 query 都強制走某個 route)。

---
## 公式與輸入變數

核心不對稱:多數系統中,「任何類別 → `OUT_OF_SCOPE`」(誤拒答,明明能答卻拒答)的代價,顯著高於「`OUT_OF_SCOPE` → 任何類別」(誤多做,不該答但答了)。

規則:`OUT_OF_SCOPE` 的判定門檻應該設得比其他類別的判定門檻更高:

```text
confidence(OUT_OF_SCOPE) > threshold_refuse   才真的拒答
threshold_refuse > threshold_normal_route     (拒答門檻 > 一般路由門檻)
```

用成本矩陣反推 `threshold_refuse` 的簡化下限:

```python
def min_refusal_threshold(cost_false_refuse: float, cost_false_serve: float) -> float:
    """
    簡化推導:粗略估計信心門檻下限,實際門檻仍需搭配真實資料的
    threshold curve(見 05-evaluation/embedding-router-threshold-curve.log)校準。
    """
    return cost_false_serve / (cost_false_serve + cost_false_refuse)
```

---
## 計算範例

用 [02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md) 範例中的權重(`任何→OUT_OF_SCOPE`=20,`OUT_OF_SCOPE→LOOKUP`=1):

```python
>>> min_refusal_threshold(cost_false_refuse=20, cost_false_serve=1)
0.047
```

用這組示範權重反推出來的下限很低(0.047),意味著在這個假設下拒答門檻理論上該設得很寬鬆(要非常確定才拒答)。這只是公式的簡化示範,不能直接套用,見下方 VERIFY。

> [VERIFY]: 這個公式把「模型信心分數」直接當成「P(真的是 `OUT_OF_SCOPE`)」的代理,兩者未必是同一件事(見 `02-implementation/routing-methods.md` <u>Section 4.4</u> 對 LLM 自報信心不可信的提醒)。正式使用前應該用 [02-eval-set-construction.spec.md](../05-evaluation/02-eval-set-construction.spec.md) 產出的標註集,對 `OUT_OF_SCOPE` 類別實際跑一次 threshold curve 校準,而非只信任這個公式算出的數字。

---
## 與其他決策模型的關係

- 是 [02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md) 在拒答這個特例上的規則萃取,不重複一般成本矩陣的建構方法
- 校準後的門檻數字應該回饋到 `02-implementation/routing-methods.md` <u>Section 4.3</u> `EmbeddingRouter` 的 `threshold` 參數,以及 [03-route-vs-no-route-expected-cost.model.md](03-route-vs-no-route-expected-cost.model.md) 計算 `E[cost|router]` 時的 confusion rate 假設
