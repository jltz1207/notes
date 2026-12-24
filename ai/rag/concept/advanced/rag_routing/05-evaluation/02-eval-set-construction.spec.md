---
title: Eval Set 建構協定
aliases: [eval set construction, 標註協定]
tags: [rag, routing, evaluation]
created: 2026-08-07
related: ["[[02-misclassification-cost-matrix.model]]", "[[03-cascade-router-eval.log]]", "[[01-eval-set-sample-size.model]]"]
type: build-spec
status: draft
concept_id: "4.3"
prerequisites: [01-eval-set-sample-size.model]
last_reviewed: 2026-08-07
---

# Eval Set 建構協定

## 目的與觸發時機

建立 ACTIVE_DELIVERABLE 要求的標註 query eval set,作為所有下游 decision-model / evidence-log(誤判成本矩陣、不路由期望成本、cascade router 實測等)共用的量測基礎。

觸發時機:一次性建立;之後每次 taxonomy 定義變動(新增/合併類別)時要重新檢視是否需要補標。

---
## 步驟/協定

1. **先套用 [01-eval-set-sample-size.model.md](01-eval-set-sample-size.model.md)** 決定每類目標樣本數——建議以「每類 ≥ 20 條」為下限,而非直接套用 ACTIVE_DELIVERABLE 字面的「50–100 條」總數。若 taxonomy 有 6 類,每類只有 8–16 條,信賴區間過寬,見該篇的計算範例。
2. 來源分兩路,且必須在資料裡標記:
   - `source: real`——從既有系統 query log 抽樣(若有)
   - `source: simulated`——人工模擬 + 找同事/朋友提問
3. **刻意注入邊界案例**:每類至少 20% 的樣本是刻意選在兩類交界的問句(例如「這份文件關於什麼」介於 `LOOKUP`/`GLOBAL` 之間),並標記 `is_boundary_case: true`
4. 標註格式:
   ```jsonl
   {"query": "總結這份文件", "expected_route": "GLOBAL", "gt_chunks": null, "source": "simulated", "is_boundary_case": false}
   {"query": "這份文件關於什麼", "expected_route": "GLOBAL", "gt_chunks": null, "source": "simulated", "is_boundary_case": true}
   ```
5. **一致性檢驗**:至少抽 20 條讓兩個人獨立標註,計算一致率;低於 90% 代表 taxonomy 定義本身有問題,回頭修 `01-taxonomy/01-query-taxonomy-design.md` 的類別定義,不是重標同一份資料

---
## 可執行程式碼

```python
import json
from collections import Counter


def check_class_balance(path: str, min_per_class: int = 20) -> dict:
    counts = Counter()
    with open(path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            counts[row["expected_route"]] += 1
    under_target = {k: v for k, v in counts.items() if v < min_per_class}
    return {"counts": dict(counts), "under_target": under_target}


def inter_annotator_agreement(labels_a: list[str], labels_b: list[str]) -> float:
    assert len(labels_a) == len(labels_b)
    agree = sum(1 for a, b in zip(labels_a, labels_b) if a == b)
    return agree / len(labels_a)
```

> [VERIFY]: 本篇假設沿用 [00-evaluation-and-metrics.md](00-evaluation-and-metrics/00-evaluation-and-metrics.md) <u>Section 7.2</u> 給出的 JSONL 欄位格式(`query` / `expected_route` / `gt_chunks`)。那篇本身是 SHALLOW 且未曾實際跑過,建立前應先核對是否有其他既有 eval harness 已經在用不同的欄位命名。

---
## 成功判準

- 每類樣本數達到 [01-eval-set-sample-size.model.md](01-eval-set-sample-size.model.md) 算出的目標下限
- 邊界案例占比 ≥ 20%
- 雙人標註一致率 > 90%(未達標視為協定失敗,需回頭修 taxonomy,不是放寬標準)
- 資料集含 `source` 欄位,且 `simulated` 占比在任何後續報告中明確揭露

---
## 已知限制

- 若 AsistAi 尚無真實 query log,整份 eval set 可能高比例是 `simulated`,其反映的 query 分佈不等於真實使用者分佈——任何用這份 eval set 算出的 accuracy 都要註明這個前提
- 邊界案例的「刻意」注入會讓整體 accuracy 系統性低於真實流量下的 accuracy,不能拿這份 eval set 的數字直接跟未來線上監控的 accuracy 比較
- 本協定不涵蓋如何從真實 query log 做 embedding clustering 來歸納 taxonomy(那是 `01-taxonomy/01-query-taxonomy-design.md` <u>Section 3.3</u> 的既有範疇,本篇假設 taxonomy 類別已經定案)
