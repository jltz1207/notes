---
title: 「不路由」vs「路由」期望成本比較
aliases: [expected cost, route vs no route]
tags: [rag, routing, decision, cost]
created: 2026-08-07
related: ["[[04-route-vs-no-route-decision.log]]", "[[06-router-tier-cost-tradeoff.model]]", "[[05-model-routing-integration.adr]]", "[[02-misclassification-cost-matrix.model]]", "[[01-baseline-router-findings.log]]", "[[01-eval-set-sample-size.model]]"]
type: decision-model
status: draft
concept_id: "3.4"
prerequisites: [02-misclassification-cost-matrix.model, 01-baseline-router-findings.log, 01-eval-set-sample-size.model]
last_reviewed: 2026-08-07
---

# 「不路由」vs「路由」期望成本比較

## 決策邊界

回答:什麼時候 `E[cost | router] < E[cost | no_router]`。這裡的「router」指在現有 baseline(per-user collection + `knowledge_base_id` filter)之上,再加一層明確的 semantic/LLM/embedding router;「不路由」指維持現狀。

**前提**:必須已有(a) baseline 的失敗分佈([01-baseline-router-findings.log.md](01-baseline-router-findings.log.md))、(b) 誤判成本矩陣([02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md))、(c) 候選 router 自身的準確率/混淆分佈(來自 `05-evaluation/03-cascade-router-eval.log.md`)。這是拿兩個**已知**選項比較,不是憑空假設一個還沒實作的 router 有多好。

---
## 公式與輸入變數

```text
E[cost | no_router] = Σ_c  P(c) · (1 - baseline_accuracy(c)) · cost(c → LOOKUP)

E[cost | router]    = Σ_c  Σ_j  P(c) · P(predict=j | true=c) · C[c][j]
                       + router_overhead_per_query

決定:採用 router  若且唯若  E[cost | router] < E[cost | no_router]
```

- `P(c)`:eval set 中類別 c 的比例(用 [01-eval-set-sample-size.model.md](../05-evaluation/01-eval-set-sample-size.model.md) 的信賴區間評估這個比例本身有多可信)
- `baseline_accuracy(c)`:baseline 在類別 c 上的命中率,來自 [01-baseline-router-findings.log.md](01-baseline-router-findings.log.md)
- `C[c][j]`:誤判成本矩陣,來自 [02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md)
- `router_overhead_per_query`:router 自身開銷,可以是換算成同一單位的金額,也可以是獨立列出的延遲/成本硬約束(例如「p95 不得超過 700ms」),不一定要塞進同一個成本單位

```python
def expected_cost_no_router(
    class_probs: dict[str, float],
    baseline_fail_rate: dict[str, float],
    fail_cost: dict[str, float],
) -> float:
    return sum(
        class_probs[c] * baseline_fail_rate[c] * fail_cost[c]
        for c in class_probs
    )


def expected_cost_with_router(
    class_probs: dict[str, float],
    confusion_rate: dict[tuple[str, str], float],
    cost_matrix: dict[tuple[str, str], float],
) -> float:
    return sum(
        class_probs[c] * confusion_rate.get((c, j), 0) * cost_matrix.get((c, j), 0)
        for c in class_probs
        for j in class_probs
    )
```

---
## 計算範例

**下列數字為示範用途,尚未代入真實資料**(需等 [01-baseline-router-findings.log.md](01-baseline-router-findings.log.md) 與 `cascade-router-eval.log` 填入實際數字後,在 [04-route-vs-no-route-decision.log.md](04-route-vs-no-route-decision.log.md) 重新計算):

```python
class_probs = {"LOOKUP": 0.5, "GLOBAL": 0.2, "METADATA": 0.15, "MULTI_HOP": 0.1, "OUT_OF_SCOPE": 0.05}
baseline_fail_rate = {"LOOKUP": 0.1, "GLOBAL": 0.8, "METADATA": 0.9, "MULTI_HOP": 0.5, "OUT_OF_SCOPE": 0.3}
fail_cost = {"LOOKUP": 2, "GLOBAL": 10, "METADATA": 8, "MULTI_HOP": 6, "OUT_OF_SCOPE": 1}

>>> expected_cost_no_router(class_probs, baseline_fail_rate, fail_cost)
# 0.5*0.1*2 + 0.2*0.8*10 + 0.15*0.9*8 + 0.1*0.5*6 + 0.05*0.3*1 = 0.1+1.6+1.08+0.3+0.015 ≈ 3.10
```

> [VERIFY]: `baseline_fail_rate` 假設 `GLOBAL`/`METADATA` 失敗率極高(0.8/0.9),這是根據 `00-foundations/01-first-principles.md` 的理論推導(崩潰②③)所做的合理猜測,**不是**從 [01-baseline-router-findings.log.md](01-baseline-router-findings.log.md) 的真實數字取得——decision.log 必須用實測數字重跑這個計算,不可直接引用這裡的示範值。

---
## 與其他決策模型的關係

- 消費 [02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md) 與 [01-baseline-router-findings.log.md](01-baseline-router-findings.log.md)
- 用真實資料代入後的計算結果與最終決定,記錄在 [04-route-vs-no-route-decision.log.md](04-route-vs-no-route-decision.log.md)(本篇不記錄某一次的實際數字)
- 不處理「該選哪一層 router(規則/embedding/LLM)」的比較(屬 [06-router-tier-cost-tradeoff.model.md](06-router-tier-cost-tradeoff.model.md)),也不處理 model routing 該不該併入(屬 [05-model-routing-integration.adr.md](05-model-routing-integration.adr.md))——本篇只回答「要不要有 router 這一層」的最上層問題
