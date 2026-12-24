---
title: Eval Set 樣本量決策模型
aliases: [eval set sample size, Wilson score interval]
tags: [rag, routing, evaluation, statistics]
created: 2026-08-07
related: ["[[02-eval-set-construction.spec]]", "[[05-router-eval-ci-pipeline.spec]]"]
type: decision-model
status: draft
concept_id: "4.5"
prerequisites: []
last_reviewed: 2026-08-07
---

# Eval Set 樣本量決策模型

## 決策邊界

這個模型回答:在 4–7 個 taxonomy 類別、每類樣本數為 n 的情況下,量出來的 per-class accuracy 有多寬的信賴區間;以及 n 要多大,才能讓「這一類的 accuracy 掉了 X%」這句話有統計意義,而不是雜訊。

適用於 static single-label router 的 eval。**不適用**於 agentic/多步驟決策的評估——那需要不同的統計框架(每一步的決策都可能影響下一步,不是獨立伯努利試驗),超出本篇範圍。

---
## 公式與輸入變數

用二項比例的 Wilson score 信賴區間(在小樣本、極端比例下比 normal approximation 穩定):

輸入變數:
- `n`:該類別的樣本數
- `p_hat`:該類別觀察到的 accuracy
- `z`:信賴水準對應的 z 值(95% 信心水準用 1.96)

```python
import math


def wilson_ci(p_hat: float, n: int, z: float = 1.96) -> tuple[float, float]:
    denom = 1 + z**2 / n
    center = (p_hat + z**2 / (2 * n)) / denom
    half_width = z * math.sqrt(p_hat * (1 - p_hat) / n + z**2 / (4 * n**2)) / denom
    return (center - half_width, center + half_width)
```

---
## 計算範例

若 5 類 taxonomy、eval set 共 75 條(每類約 15 條),某類觀察 accuracy = 80%(12/15 對):

```python
>>> wilson_ci(0.80, 15)
(0.5426, 0.9329)
```

信賴區間寬達約 39 個百分點——代表「這一類 accuracy 是 80%」這句話在 n=15 時幾乎沒有統計意義,80% 和 55% 目前無法被這份 eval set 區分。

若把每類樣本數拉到 30:

```python
>>> wilson_ci(0.80, 30)
(0.6237, 0.9070)
```

區間縮到約 28 個百分點,仍然寬,但已經能排除「這一類其實只有 50% 準」的可能性。

> [VERIFY]: 上面兩組數字是用 `wilson_ci()` 手動代入算出的近似值,未實際跑過程式驗證數值精度,套用前建議自己跑一次確認。

---
## 與其他決策模型的關係

- 本篇的樣本數估計是 [02-eval-set-construction.spec.md](02-eval-set-construction.spec.md) 決定「每類要標多少條」的直接輸入,順序上必須先讀本篇
- [05-router-eval-ci-pipeline.spec.md](05-router-eval-ci-pipeline.spec.md) 的 drift 門檻(例如「accuracy 掉 3% 擋 merge」)必須以本篇算出的信賴區間寬度為下限——門檻不能設得比信賴區間本身還窄,否則 CI 會對雜訊做出反應
- ACTIVE_DELIVERABLE 字面寫「50–100 條」是總數,不是每類數;若 taxonomy 有 6 類,每類只有 8–17 條,依上面的計算,這個規模下的 per-class accuracy 信賴區間會相當寬,需要在報告中如實揭露,而不是把點估計當成準確數字呈現
