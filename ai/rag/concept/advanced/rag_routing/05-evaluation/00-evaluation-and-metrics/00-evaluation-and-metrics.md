---
title: Part 7：Routing 評估
aliases: [router evaluation, routing metrics]
tags: [rag, routing, evaluation]
created: 2026-08-04
related: ["[[langgraph-implementation]]", "[[00-production-considerations]]"]
---

# Part 7 — 評估

## 7.1 為什麼必須獨立評估 (Router Classify Result)

**Router 錯誤會偽裝成 retrieval 錯誤。**

你看到答案品質差 → 直覺去調 chunking 和 reranker → 花了三週 → 真正的問題是 30% 的 `GLOBAL` 問題被誤判成 `LOOKUP`。

這是 routing 最陰險的地方，也是必須獨立測量的唯一理由。

---
## 7.2 資料集建構

在既有 golden set 加一欄：
- 加一欄 ``expected_route`` 的好處是同一批資料同時服務兩種 eval：
    - router-only eval 只讀 query + expected_route（便宜、快）
    - 完整 eval 讀全部欄位。不用維護兩套資料。

```jsonl
{"query": "總結這個 notebook", "expected_route": "GLOBAL", "gt_chunks": null, "reference": "..."}
{"query": "合約付款期限", "expected_route": "LOOKUP", "gt_chunks": ["c_1023"], "reference": "..."}
{"query": "我上週傳了什麼", "expected_route": "METADATA", "gt_chunks": null, "reference": "..."}
{"query": "今天天氣", "expected_route": "OUT_OF_SCOPE", "gt_chunks": null, "reference": "拒答"}
```

**每類至少 20 條**，含邊界案例（刻意放介於兩類之間的問句）。

---
## 7.3 指標

---
## 指標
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
## 7.4 Cost-weighted error

誤判的代價不對稱：

```text
GLOBAL → LOOKUP         代價高   答案嚴重不完整，且使用者不會察覺
任何 → OUT_OF_SCOPE     代價極高  明明能答卻拒答，體驗最差
LOOKUP → GLOBAL         代價中   答案太籠統，但方向對
OUT_OF_SCOPE → LOOKUP   代價低   多花點錢，答案還算合理
```

**設計偏誤方向：讓 router 偏向「多做一點」而非「拒答」。** `OUT_OF_SCOPE` 的判定門檻應設得比其他類別高。

---
## 7.5 常見混淆對與對策

| 混淆對 | 原因 | 對策 |
|---|---|---|
| `LOOKUP` ↔ `MULTI_HOP` | 界線本來模糊 | 明確判準：「是否需先看到結果才知下一步」 |
| `LOOKUP` ↔ `GLOBAL` | 「這份文件關於什麼」介於兩者 | 加 scope 詞範例（所有／整份／共同 → GLOBAL） |
| `METADATA` ↔ `LOOKUP` | 「最新的財報說什麼」兩者都要 | 定義複合類別或改 execution plan |

---
## 7.6 CI 回歸

Router 是**行為會靜默漂移**的元件（換模型、改 prompt、加類別都會影響）。

**必做**：CI 跑 router-only eval，accuracy 掉超過 3% 就擋 merge。這比完整 RAG eval 便宜得多（不需檢索與生成），可以每次 commit 都跑。

---

⬅ [工程實作](../../04-engineering/langgraph-implementation.md) ｜ [回索引](../../README.md) ｜ 下一篇 → [Production 考量](../../06-production/00-production-considerations.md)
