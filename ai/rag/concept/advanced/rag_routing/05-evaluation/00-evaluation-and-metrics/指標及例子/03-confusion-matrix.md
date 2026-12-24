---
title: Confusion matrix
aliases: [confusion matrix, 混淆矩陣]
tags: [rag, routing, evaluation, metrics]
created: 2026-08-07
related: ["[[02-per-class-recall]]", "[[04-cost-weighted-error]]"]
---

# 3. Confusion matrix ⭐

資料見 [README 的 Eval Set 例子](README.md#eval-set-例子)。

---
## Step 1：先數成 count 矩陣

| 真實 ↓ ＼ 猜 → | LOOKUP | GLOBAL | METADATA | OUT_OF_SCOPE | **列總和** |
|---|---|---|---|---|---|
| **LOOKUP** | 3 | 0 | 0 | 0 | **3** |
| **GLOBAL** | 2 | 1 | 0 | 0 | **3** |
| **METADATA** | 1 | 0 | 1 | 0 | **2** |
| **OUT_OF_SCOPE** | 1 | 0 | 0 | 1 | **2** |

`-> Total of each row = total actual no. of each `

---
## Step 2：公式

```text
百分比 = 該格數字 ÷ 該格所在「列」的總和 × 100%
```

分母是**列總和，不是 10**。這是唯一要記的一件事。

一格一格代：

```text
LOOKUP 列（總和 3）
  3 ÷ 3 = 100%      0 ÷ 3 = 0%      0 ÷ 3 = 0%      0 ÷ 3 = 0%

GLOBAL 列（總和 3）
  2 ÷ 3 = 66.7%     1 ÷ 3 = 33.3%   0 ÷ 3 = 0%      0 ÷ 3 = 0%

METADATA 列（總和 2）
  1 ÷ 2 = 50%       0 ÷ 2 = 0%      1 ÷ 2 = 50%     0 ÷ 2 = 0%

OUT_OF_SCOPE 列（總和 2）
  1 ÷ 2 = 50%       0 ÷ 2 = 0%      0 ÷ 2 = 0%      1 ÷ 2 = 50%
```

---
## Step 3：結果

| 真實 ↓ | LOOKUP | GLOBAL | METADATA | OUT_OF_SCOPE |
|---|---|---|---|---|
| LOOKUP | **100%** | 0% | 0% | 0% |
| GLOBAL | 66.7% | **33.3%** | 0% | 0% |
| METADATA | 50% | 0% | **50%** | 0% |
| OUT_OF_SCOPE | 50% | 0% | 0% | **50%** |

---
## 三個指標的關係一次看清

**對角線 = per-class recall**（Step 3 表的粗體）
```text
LOOKUP       100%
GLOBAL        33.3%
METADATA      50%
OUT_OF_SCOPE  50%
```

**直行加總 → precision**（分母改成「行」總和）
```text
LOOKUP 行：  3+2+1+1 = 7 題被猜成 LOOKUP，只有 3 題真的是 → 3/7 = 42.9%
GLOBAL 行：  0+1+0+0 = 1 題，1 題對          → 1/1 = 100%
METADATA 行：0+0+1+0 = 1 題，1 題對          → 100%
OUT_OF_SCOPE 行：            1 題，1 題對     → 100%
```

**對角線總和 ÷ 全部 = accuracy**
```text
(3+1+1+1) ÷ 10 = 60%
```

---

⬅ [上一篇：Per-class recall](02-per-class-recall.md) ｜ [回索引](README.md) ｜ 下一篇 → [Cost-weighted error](04-cost-weighted-error.md)
