---
title: 線上 route 分佈漂移
aliases: [route distribution drift, drift]
tags: [rag, routing, evaluation, monitoring]
created: 2026-08-07
related: ["[[07-downstream-success-by-route]]"]
---

# 8. 線上 route 分佈漂移

```text
日期      LOOKUP  GLOBAL  METADATA  OUT_OF_SCOPE
07-28       64%     11%       8%          17%
07-29       65%     10%       8%          17%
07-30       63%     11%       9%          17%
07-31       66%     10%       8%          16%
08-01       58%      9%      16%          17%   ← 開始動
08-02       51%      9%      22%          18%   ←
```

同期 deploy 記錄：**無**。

METADATA 從 8% 跳到 22%，你什麼都沒改。排查順序：

| 假設 | 怎麼驗 | 這個案例 |
|---|---|---|
| provider 換了模型版本 | 對照 pin 的版本號、看 response 的 `model` 欄位 | ✅ 中了 |
| resolver 改寫行為變了 | 看改寫觸發率有無同步變化 | 觸發率持平 |
| 使用者行為真的變了 | 抽樣看 query 內容 | query 沒變 |
| 前端改版引導了不同問法 | 對照前端 deploy 時間 | 無 deploy |

**跳變 vs 漸變是關鍵判準**：兩天內 8%→22% 是異常；兩個月內 8%→12% 大概是真的行為變化。

**它獨有的價值**：這是唯一**零標註成本**的指標。前七條全部依賴 golden set，也就是全部只能反映你想像中的流量。這條反映真實流量，可以做成即時 dashboard，而且能抓到「你什麼都沒做但系統變了」這種前七條都要等到下次跑 eval 才發現的問題。

**要小心週期性**：工作日 vs 週末、上班時段 vs 深夜的 query 分佈本來就不同。基線要跟**上週同一時段**比。

---

⬅ [上一篇：Downstream success by route](07-downstream-success-by-route.md) ｜ [回索引](README.md)
