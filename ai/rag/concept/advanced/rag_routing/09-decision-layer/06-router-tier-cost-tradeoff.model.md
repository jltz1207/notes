---
title: Router 分層損益平衡
aliases: [router tier trade-off, router break-even]
tags: [rag, routing, decision, cost]
created: 2026-08-07
related: ["[[03-route-vs-no-route-expected-cost.model]]", "[[05-model-routing-integration.adr]]", "[[02-misclassification-cost-matrix.model]]", "[[03-cascade-router-eval.log]]"]
type: decision-model
status: draft
concept_id: "3.5"
prerequisites: [02-misclassification-cost-matrix.model, 03-cascade-router-eval.log]
last_reviewed: 2026-08-07
---

# Router 分層損益平衡

## 決策邊界

回答:什麼時候該把 router 從便宜的一層(規則/embedding)升級到昂貴的一層(LLM),或反過來降級。這是「router 內部要用哪一種實作」的決策,不同於 [03-route-vs-no-route-expected-cost.model.md](03-route-vs-no-route-expected-cost.model.md) 回答的「要不要有 router」這個更上層問題。

適用於已經有至少兩種 router 實作可選、且各自有實測 accuracy/延遲數據時(見 [03-cascade-router-eval.log.md](../05-evaluation/03-cascade-router-eval.log.md))。不適用於只有一種實作、尚未有比較對象的階段。

---
## 公式與輸入變數

```text
router 自身邊際成本(升級到更貴的一層) = Δ延遲成本 + Δ金錢成本(呼叫次數 × 單價差)
下游節省(升級帶來的好處)           = Δaccuracy × 平均誤判代價(用 misclassification-cost-matrix 的權重)

值得升級  若且唯若  下游節省 > router 自身邊際成本
```

```python
def tier_upgrade_worth_it(
    delta_accuracy: float,
    avg_misroute_cost: float,
    calls_per_day: int,
    cost_per_call_delta: float,
) -> dict:
    downstream_saving = delta_accuracy * avg_misroute_cost
    marginal_cost = cost_per_call_delta
    return {
        "downstream_saving_per_query": downstream_saving,
        "marginal_cost_per_query": marginal_cost,
        "worth_it": downstream_saving > marginal_cost,
        "daily_net": (downstream_saving - marginal_cost) * calls_per_day,
    }
```

---
## 計算範例

假設從 embedding router(accuracy 82%)升級到 LLM router(accuracy 91%),平均誤判代價(依成本矩陣加權)是 5 個單位,LLM 呼叫比 embedding 貴 0.02 單位/次,每天 10,000 次呼叫:

```python
>>> tier_upgrade_worth_it(
...     delta_accuracy=0.09,
...     avg_misroute_cost=5,
...     calls_per_day=10_000,
...     cost_per_call_delta=0.02,
... )
{'downstream_saving_per_query': 0.45, 'marginal_cost_per_query': 0.02,
 'worth_it': True, 'daily_net': 4300.0}
```

> [VERIFY]: `delta_accuracy=0.09`(82%→91%)與 `avg_misroute_cost=5` 都是示範數字,需要用 [03-cascade-router-eval.log.md](../05-evaluation/03-cascade-router-eval.log.md) 與 [02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md) 的真實數字替換;若兩層 router 的 accuracy 差距其實很小(例如 1–2%),結論可能完全相反——這個公式對 `delta_accuracy` 高度敏感,不能只憑印象估計。

---
## 與其他決策模型的關係

- 消費 [02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md) 的權重與 [03-cascade-router-eval.log.md](../05-evaluation/03-cascade-router-eval.log.md) 的實測 accuracy/延遲
- 與 [03-route-vs-no-route-expected-cost.model.md](03-route-vs-no-route-expected-cost.model.md) 的差異:那篇回答「要不要有 router」,本篇回答「router 內部該多貴」——順序上先回答前者,值得做 router 之後才輪到本篇
- [05-model-routing-integration.adr.md](05-model-routing-integration.adr.md) 的成本評估可以套用同一套損益平衡框架,但物件是「模型層級」而非「router 實作層級」,兩者是同構但不同層的決策
