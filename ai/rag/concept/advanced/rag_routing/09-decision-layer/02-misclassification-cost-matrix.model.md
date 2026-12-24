---
title: 誤判成本矩陣
aliases: [misclassification cost matrix]
tags: [rag, routing, decision, cost]
created: 2026-08-07
related: ["[[03-route-vs-no-route-expected-cost.model]]", "[[07-refusal-cost-asymmetry-rule.model]]", "[[06-router-tier-cost-tradeoff.model]]", "[[02-eval-set-construction.spec]]", "[[01-baseline-router-findings.log]]"]
type: decision-model
status: draft
concept_id: "3.1"
prerequisites: [02-eval-set-construction.spec, 01-baseline-router-findings.log]
last_reviewed: 2026-08-07
---

# 誤判成本矩陣

## 決策邊界

這個模型回答:哪些 (真實類別, 預測類別) 混淆對需要不對稱代價權重,哪些可以當成一般錯誤處理。適用於已經有 taxonomy(≥2 類)、想從「overall accuracy」升級到「cost-weighted error」的階段。

**不適用**於 taxonomy 尚未定案時——先完成 [02-eval-set-construction.spec.md](../05-evaluation/02-eval-set-construction.spec.md) 依賴的類別定義,再回來標權重;也不適用於還沒有任何 baseline 或 router 實測數據時,因為權重需要對照真實失敗案例校準,不能憑空拍。

---
## 公式與輸入變數

定義成本矩陣 `C[i][j]` = 真實類別為 `i`、被預測成 `j` 時的代價(`C[i][i] = 0`)。

輸入來源:
- 定性排序:[00-evaluation-and-metrics.md](../05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md) <u>Section 7.4</u> 已有的方向性表格(`GLOBAL→LOOKUP` 代價高、`任何→OUT_OF_SCOPE` 代價極高等)
- 量化方法:把定性排序轉成數字權重,建議用「相對倍數法」——選一個最便宜的錯誤當基準(權重 = 1),其他錯誤依業務衝擊(客訴機率、重試成本、答案不完整被使用者察覺的機率)給出相對倍數,而非直接猜一個絕對數字

```python
def cost_weighted_error(
    confusion: dict[tuple[str, str], int],
    cost: dict[tuple[str, str], float],
) -> float:
    total = sum(confusion.values())
    if total == 0:
        return 0.0
    weighted = sum(confusion.get(pair, 0) * cost.get(pair, 1.0) for pair in cost)
    return weighted / total
```

---
## 計算範例

依 [00-evaluation-and-metrics.md](../05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md) <u>Section 7.4</u> 的排序,示範性地把四個混淆方向轉成數字(**下列權重僅為示範,未經 AsistAi 實際業務代價校準**):

```python
cost_matrix = {
    ("GLOBAL", "LOOKUP"): 10,       # 答案嚴重不完整,使用者不會察覺
    ("ANY", "OUT_OF_SCOPE"): 20,    # 明明能答卻拒答,體驗最差
    ("LOOKUP", "GLOBAL"): 5,        # 答案太籠統但方向對
    ("OUT_OF_SCOPE", "LOOKUP"): 1,  # 多花點錢,答案還算合理
}

confusion_counts = {
    ("GLOBAL", "LOOKUP"): 3,
    ("LOOKUP", "GLOBAL"): 1,
}

>>> cost_weighted_error(confusion_counts, cost_matrix)
# 假設 total=20 條 eval set: (3*10 + 1*5) / 20 = 1.75
```

> [VERIFY]: `cost_matrix` 中的數字(10/20/5/1)是為了示範計算方法而假設的相對倍數,**不是**從 AsistAi 實際業務代價推導出來的——正式使用前需要用真實客訴/重試成本資料重新校準,或至少找產品負責人一起評分。

---
## 與其他決策模型的關係

- 是 [03-route-vs-no-route-expected-cost.model.md](03-route-vs-no-route-expected-cost.model.md) 計算 E[cost] 的必要輸入
- [07-refusal-cost-asymmetry-rule.model.md](07-refusal-cost-asymmetry-rule.model.md) 是本篇在 `OUT_OF_SCOPE` 這個特例上的規則萃取,不重複本篇的一般方法論
- [06-router-tier-cost-tradeoff.model.md](06-router-tier-cost-tradeoff.model.md) 用本篇的成本矩陣去比較「值不值得升級 router 層級」
