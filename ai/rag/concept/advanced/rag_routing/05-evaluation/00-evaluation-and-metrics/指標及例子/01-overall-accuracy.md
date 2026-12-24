---
title: Overall accuracy
aliases: [overall accuracy, router accuracy]
tags: [rag, routing, evaluation, metrics]
created: 2026-08-07
related: ["[[02-per-class-recall]]"]
---

# 1. Overall accuracy

資料見 [README 的 Eval Set 例子](README.md#eval-set-例子)。

```text
對的：#1 #3 #5 #8 #9 #10  = 6 題
錯的：#2 #4 #6 #7          = 4 題

accuracy = 6 / 10 = 60%
```

**它給你的**：這一個數字。

**它藏起來的**：4 題錯誤裡，有 3 題是完全不同性質的失敗（漏掉全庫摘要、漏掉 metadata 查詢、該拒答卻去檢索），但在 60% 這個數字裡它們完全等價。

如果你只看到 60%，最自然的反應是「router 不太行，換個大一點的模型吧」。往下看你會發現這個判斷是錯的。

---

⬅ [回索引](README.md) ｜ 下一篇 → [Per-class recall](02-per-class-recall.md)
