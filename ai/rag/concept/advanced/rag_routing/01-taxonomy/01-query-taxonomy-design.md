---
title: Part 3：Query Taxonomy 設計
aliases: [query taxonomy, query classification]
tags: [rag, routing, taxonomy]
created: 2026-08-04
related: ["[[langgraph-implementation]]", "[[00-classification-dimensions]]", "[[routing-methods]]"]
---

# Part 3 — Query Taxonomy（分類） Design

## 3.1 Taxonomy 決定上限

**Router 的準確率上限由 taxonomy 的品質決定，不是由模型能力決定。**

如果兩個類別的界線連人類標註者都會分歧，模型不可能分對。所以設計 taxonomy 時，唯一的檢驗標準是：

> 給三個人同一份 50 條 query，獨立標註，一致率能否 > 90%？

達不到就是 taxonomy 有問題，不是模型有問題。

---
## 3.2 通用類別參考

以文件問答型系統為例：

---
### `LOOKUP` — 事實檢索 (一般rag)
- 例：「合約的付款期限是多久」「Q3 營收多少」
- 特徵：答案在少數幾個 chunk，scope 明確
- 下游：hybrid → rerank → generate with citations
- **這是 default route**

---
### `GLOBAL` — 全域／摘要
- 例：「總結這份文件」「共同主題是什麼」「列出所有風險點」
- 特徵：需涵蓋整份／整組文件，top-k 本質不足
- 下游：document summary index / map-reduce
- ⚠️ 最常見漏洞，收益最大的第一個分支

---
### `METADATA` — 結構化查詢
- 例：「我上週上傳了哪些檔案」「有幾份文件」
- 特徵：答案在 DB metadata，不在文件內容
- 下游：參數化 SQL

---
### `MULTI_HOP` — 需拆解
- 例：「A 的結論和 B 的數據有沒有矛盾」「比較三份提案」
- 特徵：需多次檢索，後續 query 依賴前次結果
- 下游：decomposition + 迭代（唯一需要 agentic 的分支）

---
### `OUT_OF_SCOPE` — 超出範圍
- 例：「今天天氣」「幫我寫詩」
- 下游：直接回覆，零檢索

---
### `META` — 系統性問題
- 例：「你能做什麼」「你怎麼找到這答案的」
- 下游：固定回覆或回傳 trace

---
### 額外提醒：`FOLLOW_UP` 不該是一個類別

- 因為缺 context。這是**雞生蛋問題**，解法不是加類別，而是在 router 前加一層（見 [Pre-router：對話歷史處理](../04-engineering/langgraph-implementation.md#62-pre-router對話歷史處理)）。

---
### `FOLLOW_UP`
- 指「無法獨立理解、必須依賴對話歷史才能解釋」的問句

| 使用者輸入 | 為何是 FOLLOW_UP |
|---|---|
| 「它的延遲多少?」 | 「它」指誰？只有前文知道 |
| 「那成本呢?」 | 省略了主語，靠上一輪補 |
| 「為什麼?」 | 完全沒有內容，純粹回指 |
| 「繼續」 | 連問題都不是 |

---
## 3.3 從 log 歸納 taxonomy 的實際步驟

不要憑空設計，照這個流程：

```text
1. 收集 200–500 條真實 query（沒有 production 就自己模擬 + 找朋友問）
2. 用 embedding 做 clustering（KMeans / HDBSCAN），看自然分成幾群
3. 人工檢視每群，寫下「這群的共同點」與「該用什麼路徑處理」
4. 合併「路徑相同」的群 ← 關鍵步驟
5. 檢驗：每一類都能講出「沒有這一類會怎樣」
6. 三人獨立標註 50 條，測一致率
```

第 4 步最重要：**分群是依語意，但 taxonomy 要依處理路徑。** 兩群語意不同但都走標準 RAG，就該合併。

---
## 3.4 設計原則

| 原則 | 說明 |
|---|---|
| **4–7 類** | 少於 4 通常不需要 router；多於 7 開始互相混淆 |
| **互斥** | 有重疊就是定義不清 |
| **可判定** | 人類標註一致率 > 90% |
| **有下游差異** | 講不出「沒有它會怎樣」就合併 |
| **有 default** | 通常是 `LOOKUP`，信心不足時退回 |

---

⬅ [分類維度](00-classification-dimensions.md) ｜ [回索引](../README.md) ｜ 下一篇 → [實作方法](../02-implementation/routing-methods.md)
