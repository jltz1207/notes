---
title: Confidence 分佈
aliases: [confidence distribution, 信心分數分佈]
tags: [rag, routing, evaluation, metrics]
created: 2026-08-07
related: ["[[05-router-latency]]", "[[07-downstream-success-by-route]]"]
---

# 6. Confidence 分佈
`confidence` 就是前面例子裡 `{"route": "GLOBAL", "confidence": 0.87}` 的那個 `0.87`——**模型自己宣稱「我對這個路由決策有多大把握」**，範圍 0–1。

假設你收集了線上一週的資料：

```text
confidence   數量
0.9–1.0      3,200   ████████████████
0.8–0.9      1,100   █████
0.7–0.8        400   ██
0.6–0.7        180   █
< 0.6          320   █▌     ← 這條尾巴不該這麼胖
```

把 `< 0.6` 那 320 條撈出來聚類：

| 群 | 條數 | 樣本 |
|---|---|---|
| **群 A** | 138 | 「把這段翻成英文」「改寫得正式一點」「幫我簡化這段」 |
| **群 B** | 51 | 「上一題的答案再詳細一點」「重講一次」 |
| 零散 | 131 | 各種模糊或多意圖 query |

**群 A 是 taxonomy 缺口。** 這 138 條都是 `TRANSFORM`——輸入是使用者提供的文字，不需要檢索任何東西。你的 taxonomy 裡沒有這一類，所以它們被硬塞進 LOOKUP，然後跑去撈知識庫，撈到不相關的東西。這是**前五條指標永遠不可能發現的問題**，因為 eval set 是你自己寫的，你想不到的類別不會出現在裡面。

**群 B 是另一種問題**：這些是 resolver 該處理但漏掉的 follow-up。它跑錯層了——不是 taxonomy 缺類，是上游的改寫判準太嚴。

**零散那 131 條**：不要為它們新增類別。它們就是難例，該做的是確保 fallback 路徑（走檢索 + post-retrieval gate）不會出大錯。

**校準警告**：如果你用的是 LLM 自陳的數字（叫它輸出 `"confidence": 0.85`），那個數字跟真實正確率的對應很弱且系統性偏高。實測常見的情況是「模型說 0.9 的那批，實際準確率只有 0.72」。**只能看相對趨勢**——想要能用的絕對值，得取第一個 token 的 logprob，或用微調的小分類器。

---

| 來源 | 怎麼拿到 | 可靠度 |
|------|---------|--------|
| **Verbalized**(你例子裡的) | 叫模型在 JSON 裡自己填 | 最差,常灌水 |
| **Token logprobs** | 讀 route 那個 token 的 log-probability,轉成機率 | 較有根據,但仍需校準 |
| **Retrieval similarity** | 若用 embedding 路由,取 cosine similarity | 是另一回事,不是「信心」而是「相似度」 |

---

⬅ [上一篇：Router latency p50/p95](05-router-latency.md) ｜ [回索引](README.md) ｜ 下一篇 → [Downstream success by route](07-downstream-success-by-route.md)
