# 指標及 Eval Set 例子

這個資料夾用同一份 10 題的 eval set，把 [00-evaluation-and-metrics.md](../00-evaluation-and-metrics.md) 提到的八條指標各自展開成一篇，逐一算給你看每條指標「看見了什麼、藏起了什麼」。

---
## 指標總覽

| 指標 | 說明 |
|---|---|
| Overall accuracy | 最粗的指標，單看它會誤導 |
| **Per-class recall** | 找出哪一類被系統性漏掉 |
| **Confusion matrix** | ⭐ 最有價值，看出哪兩類互相混淆 |
| **Cost-weighted error** | 不同誤判代價不同 |
| Router latency p50/p95 | 直接影響 TTFT |
| Confidence 分佈 | 低信心尾巴 = 潛在的新類別 |

再補兩條原表沒有、但線上會需要的：

| 指標 | 說明 |
|---|---|
| **Downstream success by route** | 每條路徑分開算最終答案品質 |
| **線上 route 分佈漂移** | 各類別佔比隨時間的變化 |

---

## 定義

- **Accuracy** = 全部答對的 / 全部樣本 → 分母是整個資料集，只有一個數字
- **Recall**（某一類） = 該類答對的 / 真實屬於該類的全部 → 分母是該類的樣本數，每類一個數字
- **Precision**（某一類） = 該類答對的 / 被預測成該類的全部 → 分母是預測數

---

## Eval Set 例子

| # | Query | 真實類別 | Router 猜的 | 對嗎 |
|---|---|---|---|---|
| 1 | 合約付款期限幾天 | LOOKUP | LOOKUP | ✅ |
| 2 | 這幾份報告的共同結論 | GLOBAL | LOOKUP | ❌ |
| 3 | 我上週傳了什麼檔案 | METADATA | METADATA | ✅ |
| 4 | 今天天氣如何 | OUT_OF_SCOPE | LOOKUP | ❌ |
| 5 | 違約金怎麼算 | LOOKUP | LOOKUP | ✅ |
| 6 | 整份文件在講什麼 | GLOBAL | LOOKUP | ❌ |
| 7 | 最新那份是何時傳的 | METADATA | LOOKUP | ❌ |
| 8 | 保固期多長 | LOOKUP | LOOKUP | ✅ |
| 9 | 三份合約的差異 | GLOBAL | GLOBAL | ✅ |
| 10 | 幫我查股價 | OUT_OF_SCOPE | OUT_OF_SCOPE | ✅ |

下面八篇都是根據這份表格算出來的：

1. [Overall accuracy](01-overall-accuracy.md) — 60%，但藏起了失敗的性質差異
2. [Per-class recall（配 precision）](02-per-class-recall.md) — LOOKUP 變成了 router 的預設答案
3. [Confusion matrix ⭐](03-confusion-matrix.md) — 三個指標的關係一次看清
4. [Cost-weighted error](04-cost-weighted-error.md) — 重新排修復優先順序
5. [Router latency p50/p95](05-router-latency.md) — 跟前四條指標的 trade-off、修法順序
6. [Confidence 分佈](06-confidence-distribution.md) — 揪出 taxonomy 裡缺的 `TRANSFORM` 類
7. [Downstream success by route](07-downstream-success-by-route.md) — 判對了不代表答案品質好
8. [線上 route 分佈漂移](08-route-distribution-drift.md) — 唯一零標註成本的指標

---

## 八條合起來看

回到最上面那份 200 條的資料，八條指標各自說了什麼：

| 指標 | 它看見的 |
|---|---|
| Overall accuracy | 83%，有問題 |
| Per-class recall | METADATA 和 GLOBAL 在流失 |
| **Confusion matrix** | **三類都單向流入 LOOKUP——是一個問題不是三個** |
| Cost-weighted error | 那 2 條誤拒比 9 條誤判 GLOBAL 還值得先修 |
| Latency p95 | 修法不能靠加大模型 |
| Confidence | 還有一整類 `TRANSFORM` 不在 taxonomy 裡 |
| Downstream by route | GLOBAL 就算判對了，pipeline 本身也是壞的 |
| 分佈漂移 | 上游模型被換過 |

**沒有任何一條能單獨給你完整的圖像。** 只看 accuracy 你會亂調 prompt；只看 confusion matrix 你會忽略那 2 條高代價誤拒；全部只看離線指標，你永遠不會發現 `TRANSFORM` 這一整類的存在。

---

⬅ [回 05-evaluation](../00-evaluation-and-metrics.md)
