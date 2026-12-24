---
title: Per-class recall 與 precision
aliases: [per-class recall, precision]
tags: [rag, routing, evaluation, metrics]
created: 2026-08-07
related: ["[[01-overall-accuracy]]", "[[03-confusion-matrix]]"]
---

# 2. Per-class recall（配 precision）

資料見 [README 的 Eval Set 例子](README.md#eval-set-例子)；recall / precision 的定義見 [README 的定義](README.md#定義)。

| 類別 | n | recall | precision |
|---|---|---|---|
| LOOKUP | 3 | **3/3 = 100%** | **3/7 = 42.9%** |
| GLOBAL | 3 | 1/3 = 33.3% | 1/1 = 100% |
| METADATA | 2 | 1/2 = 50% | 1/1 = 100% |
| OUT_OF_SCOPE | 2 | 1/2 = 50% | 1/1 = 100% |

**LOOKUP 那一列是整份資料最重要的訊息。**

`recall 100% / precision 42.9%` — 這個組合的意思是：LOOKUP 該抓的一題沒漏，但**被判成 LOOKUP 的 7 題裡，有 4 題根本不是 LOOKUP**。

| 被猜成 LOOKUP 的 7 題 | 真實類別 |
|---|---|
| #1 合約付款期限幾天 | LOOKUP ✅ |
| #5 違約金怎麼算 | LOOKUP ✅ |
| #8 保固期多長 | LOOKUP ✅ |
| #2 這幾份報告的共同結論 | GLOBAL ❌ |
| #6 整份文件在講什麼 | GLOBAL ❌ |
| #7 最新那份是何時傳的 | METADATA ❌ |
| #4 今天天氣如何 | OUT_OF_SCOPE ❌ |

其他三類的 precision 全是 100%——它們**從不誤判別人**，只會被別人吃掉。

這就推翻了第 1 條的直覺結論：問題不是「router 整體不行」，而是「LOOKUP 變成了 router 的預設答案」。修法不是換模型，是收緊 LOOKUP 的判準或加一個 `UNKNOWN` 逃生口。

---

⬅ [上一篇：Overall accuracy](01-overall-accuracy.md) ｜ [回索引](README.md) ｜ 下一篇 → [Confusion matrix](03-confusion-matrix.md)
