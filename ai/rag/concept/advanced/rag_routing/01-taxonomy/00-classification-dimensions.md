---
title: Part 2：Routing 的分類維度
aliases: [routing taxonomy dimensions, static vs agentic]
tags: [rag, routing, taxonomy]
created: 2026-08-04
related: ["[[01-first-principles]]", "[[01-query-taxonomy-design]]"]
---

# Part 2 — 分類學

Routing 在文獻與工業實作中有多種形態。用五個正交的座標維度來理解，比記憶名詞有效得多。

---
## 維度一：決策時機

| 類型 | 時機 | 說明 | 代表 |
|---|---|---|---|
| **Pre-retrieval** | 檢索前 | 主要形態。依 query 分流 | LlamaIndex RouterQueryEngine |
| **Post-retrieval** | 檢索後 | 依結果品質決定下一步 | CRAG |
| **Iterative** | 迴圈中 | 每步都重新決策 | Self-RAG, ReAct agent |

---
### **Post-retrieval 是最被低估的一種。** 它只需要在檢索後加一個評分判斷：
- 這裡評的是檢索結果
- 它問的是「我撈到的這幾個 chunk，夠不夠回答這個問題？」
```python
if max(scores) < THRESHOLD:
    → 觸發 query rewrite 重試，或走拒答
else:
    → 正常生成
```

成本極低（一個 if），但能擋掉大量「撈到垃圾還硬答」的幻覺。**性價比通常高於做完整的 pre-retrieval router。**

---
## 維度二：決策依據

| 類型 | 判斷什麼 | 例子 |
|---|---|---|
| **Logical routing** | 這問題該用什麼**工具／資料源** | vector store vs SQL vs API |
| **Semantic routing** | 這問題屬於什麼**主題領域** | 法務文件 vs 技術文件 → 不同 prompt |

兩者可疊加：先 logical 決定走 RAG，再 semantic 決定用哪個 prompt / namespace。

初學時先只做 logical。Semantic routing 的收益通常較小，除非你的語料領域差異極大。

---
## 維度三：決策次數（★最重要）

| | Static | Dynamic / Agentic |
|---|---|---|
| 決策次數 | 1 次 | N 次（迴圈） |
| 依據 | query 本身 | query + 中間結果 |
| 延遲 | 50–500ms | 數秒起跳 |
| 可預測性 | 高（同 query 同路徑） | 低 |
| 可測試性 | 高（可寫回歸測試） | 低（需 trace 分析） |
| 成本 | 1 次小模型呼叫 | N 次 LLM 呼叫 |
| 除錯難度 | 低 | 高 |

**判準（背下來）：**
> **正確路徑能否從 query 本身決定？能 → static。必須先看到中間結果 → agentic。**

- 「總結這個 notebook」→ 看問句就知道 → static
- 「A 和 B 有沒有矛盾」→ 要先撈 A 才知道怎麼撈 B → agentic

**實務比例**：80%+ 的流量 static 就能正確分派。把 agentic 保留給少數真需要迭代的類別，p95 延遲會好看非常多。

---
## 維度四：輸出形態

| 形態 | 輸出 | 適用 |
|---|---|---|
| **Single-label** | `"GLOBAL"` | 多數情況，先從這個開始 |
| **Multi-label** | `["METADATA", "GLOBAL"]` | query 天然跨類 |
| **Execution plan** | `[{step: "sql", ...}, {step: "summarize", ...}]` | 複合查詢，接近 agentic |

複合查詢例：「總結我上週上傳的那三份文件」= METADATA（找出是哪三份）+ GLOBAL（摘要）。

處理方式二選一：定義複合類別 `METADATA_THEN_GLOBAL`（簡單），或讓 router 輸出小型 plan（通用）。**先用前者**，類別爆炸時再換後者。

---
## 維度五：不同routing的對象

Routing 不只用於資料源，這是很多人沒意識到的：

| 類型 | 路由對象 | 說明 |
|---|---|---|
| **Data source routing** | vector store / SQL / API | 最常見 |
| **Index routing** | summary index / chunk index / graph index | 同資料不同索引 |
| **Prompt routing** | 不同 system prompt | semantic routing 的產物 |
| **Model routing** | 大模型 vs 小模型 | ⭐ RouteLLM：簡單問題走便宜模型，省成本 |
| **Tool routing** | 各種 tool | agent 的本質就是 tool routing |

**Model routing 值得特別注意** —— 它是 LLM 產品降低成本最有效的手段之一，原理與 query routing 完全相同（分類 → 分派），面試很常聊。

---
## 座標維度總表

拿任何一篇 routing 相關論文，都可以用這五維度定位：

| 系統 | 時機 | 依據 | 次數 | 輸出 | routing的對象 |
|---|---|---|---|---|---|
| LlamaIndex Router | Pre | Logical | Static | Single | Data source |
| semantic-router | Pre | Semantic | Static | Single | Prompt/Tool |
| **Adaptive-RAG** | Pre | Logical | Static | Single | 策略（no/single/multi-step） |
| **CRAG** | Post | — | 1 次修正 | — | 修正動作 |
| **Self-RAG** | Iterative | — | N 次 | Reflection token | 檢索與否 |
| **RouteLLM** | Pre | Logical | Static | Single | Model |
| ReAct Agent | Iterative | Logical | N 次 | Action | Tool |

---

⬅ [第一性原理](../00-foundations/01-first-principles.md) ｜ [回索引](../README.md) ｜ 下一篇 → [Taxonomy 設計](01-query-taxonomy-design.md)
