---
title: Cost-weighted error
aliases: [cost-weighted error, 誤判代價]
tags: [rag, routing, evaluation, metrics]
created: 2026-08-07
related: ["[[03-confusion-matrix]]", "[[05-router-latency]]"]
---

# 4. Cost-weighted error

用這組權重（寫死在 repo 的那種）：

```python
COST = {
    ("LOOKUP",       "OUT_OF_SCOPE"): 10,   # 能答卻拒答
    ("GLOBAL",       "OUT_OF_SCOPE"): 10,
    ("METADATA",     "OUT_OF_SCOPE"): 10,
    ("GLOBAL",       "LOOKUP"):        5,   # 靜默的片面回答
    ("METADATA",     "LOOKUP"):        3,   # 答非所問，但看得出來
    ("LOOKUP",       "GLOBAL"):        2,   # 太籠統，可追問
    ("OUT_OF_SCOPE", "LOOKUP"):        1,   # 被 post-retrieval gate 接住
}
```

逐題算（資料見 [README 的 Eval Set 例子](README.md#eval-set-例子)）：

| # | Query | 混淆 | 權重 |
|---|---|---|---|
| 2 | 這幾份報告的共同結論 | GLOBAL→LOOKUP | 5 |
| 6 | 整份文件在講什麼 | GLOBAL→LOOKUP | 5 |
| 7 | 最新那份是何時傳的 | METADATA→LOOKUP | 3 |
| 4 | 今天天氣如何 | OUT_OF_SCOPE→LOOKUP | 1 |

```text
cost-weighted error = (5 + 5 + 3 + 1) / 10 = 1.40
```

**這條指標重新排了修復的優先順序**：

單純看錯誤數量，四題等價。加上代價之後，`GLOBAL→LOOKUP` 這一格獨佔總代價的 71%（10/14）——因為它是**靜默失敗**：

```text
使用者：「整份文件在講什麼？」
系統：  （撈 top-5 chunk）「本文件主要討論付款條件與違約責任...」
```

答案看起來完整、有引註、語氣自信，但它只根據 5 段內容寫成。使用者**沒有任何線索**知道這是以偏概全的，不會抱怨、不會重問，只會慢慢覺得這系統不太行。

相對地 #4「今天天氣如何」被判成 LOOKUP（權重 1）——系統跑去撈知識庫，撈到不相關的東西，post-retrieval gate 一擋就拒答了。使用者的體驗跟正確拒答幾乎沒差，只是慢了半秒。**router 的這個錯誤被下游修正了。**

**還有一個好消息藏在缺席的格子裡**：權重 10 的那三格（任何 → OUT_OF_SCOPE）**一題都沒有**。系統沒有亂拒答。這是最貴的失敗模式，目前是乾淨的——而 accuracy 60% 完全表達不出「至少最糟的事沒發生」這個訊息。

---

⬅ [上一篇：Confusion matrix](03-confusion-matrix.md) ｜ [回索引](README.md) ｜ 下一篇 → [Router latency p50/p95](05-router-latency.md)
