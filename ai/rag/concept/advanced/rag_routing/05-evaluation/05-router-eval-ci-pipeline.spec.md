---
title: Router Eval CI Pipeline
aliases: [router eval CI, CI regression]
tags: [rag, routing, evaluation, ci]
created: 2026-08-07
related: ["[[03-cascade-router-eval.log]]", "[[04-embedding-router-threshold-curve.log]]", "[[01-eval-set-sample-size.model]]", "[[02-eval-set-construction.spec]]", "[[02-misclassification-cost-matrix.model]]"]
type: build-spec
status: draft
concept_id: "4.1/4.2/4.6"
prerequisites: [02-eval-set-construction.spec, 02-misclassification-cost-matrix.model]
last_reviewed: 2026-08-07
---

# Router Eval CI Pipeline

## 目的與觸發時機

讓 router-only eval、confusion matrix、accuracy drift 偵測能在每次 commit 自動跑,而不必每次人工重跑分析腳本。

觸發時機:每次 CI(PR/push),尤其是修改 router prompt、範例集(`ROUTE_EXAMPLES`)、或 taxonomy 定義時。

---
## 步驟/協定

1. 讀取 [02-eval-set-construction.spec.md](02-eval-set-construction.spec.md) 產出的標註集
2. 對每條 query 跑目前版本的 router,得到 `predicted_route`
3. 計算 overall accuracy、per-class recall、confusion matrix
4. 用 [02-misclassification-cost-matrix.model.md](../09-decision-layer/02-misclassification-cost-matrix.model.md) 算 cost-weighted error
5. 與上一個 baseline(通常是上一次 merge 到 main 的結果)比較;若 accuracy 掉幅超過門檻,CI fail
6. 門檻設定必須參考 [01-eval-set-sample-size.model.md](01-eval-set-sample-size.model.md) 算出的信賴區間寬度——不能設得比雜訊區間還窄

---
## 可執行程式碼

```python
import json
from collections import Counter


def run_router_eval(eval_set_path: str, router_fn) -> dict:
    confusion = Counter()
    per_class_total = Counter()
    with open(eval_set_path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            true_route = row["expected_route"]
            pred_route = router_fn(row["query"])
            confusion[(true_route, pred_route)] += 1
            per_class_total[true_route] += 1

    accuracy = sum(v for (i, j), v in confusion.items() if i == j) / sum(confusion.values())
    per_class_recall = {
        c: confusion.get((c, c), 0) / per_class_total[c]
        for c in per_class_total
    }
    return {
        "accuracy": accuracy,
        "per_class_recall": per_class_recall,
        "confusion": {f"{i}->{j}": v for (i, j), v in confusion.items()},
    }


def check_regression(current: dict, baseline: dict, max_drop: float = 0.03) -> bool:
    """回傳 True 代表通過(沒有顯著退步)"""
    return (baseline["accuracy"] - current["accuracy"]) <= max_drop
```

```yaml
# .github/workflows/router-eval.yml (示意)
name: router-eval
on: [pull_request]
jobs:
  eval:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python scripts/run_router_eval.py --eval-set eval/router_eval_set.jsonl --baseline eval/baseline_result.json
```

> [VERIFY]: `max_drop=0.03`(掉 3% 擋 merge)沿用 [00-evaluation-and-metrics.md](00-evaluation-and-metrics/00-evaluation-and-metrics.md) <u>Section 7.6</u> 的既有建議,但那個數字未經 [01-eval-set-sample-size.model.md](01-eval-set-sample-size.model.md) 的信賴區間驗證——若 eval set 每類只有 15–20 條,3% 的變動可能完全落在雜訊範圍內,門檻需要重新校準。
> [VERIFY]: 上面的 CI workflow yaml 只是示意結構,實際 CI 系統是否為 GitHub Actions、實際腳本路徑,需要核對 AsistAi 目前用的 CI 設定。

---
## 成功判準

- Pipeline 能在一次 CI run 內跑完整份 eval set(若 router 含 LLM 呼叫,需評估延遲/成本是否可接受,必要時只在 CI 跑 embedding 層而非完整 cascade)
- 每次 PR 都能看到 accuracy、per-class recall、confusion matrix 的產出報告,而不只是 pass/fail(方便人工判斷是否為誤報)
- `router_version` 隨每次 prompt/範例集修改遞增,並記錄在結果 artifact 中

---
## 已知限制

- 若 router 包含 LLM 呼叫,每個 PR 都跑完整 eval set 的成本與延遲可能不划算,需考慮條件式觸發(只在改動 router 相關檔案時跑)或取樣子集
- drift 門檻(3%)是否合理,取決於 eval set 實際規模與類別分佈,見上方 [VERIFY]
- 本篇不包含 cascade router 架構本身的設計(見既有 `02-implementation/routing-methods.md`),也不包含租戶隔離測試(見 [01-tenant-isolation-test-protocol.spec.md](../06-production/01-tenant-isolation-test-protocol.spec.md))
