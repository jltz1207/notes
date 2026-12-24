---
title: Model Routing 是否併入同一層
aliases: [model routing ADR]
tags: [rag, routing, decision, adr]
created: 2026-08-07
related: ["[[06-router-tier-cost-tradeoff.model]]", "[[03-route-vs-no-route-expected-cost.model]]", "[[02-eval-set-construction.spec]]"]
type: architecture-decision
status: draft
concept_id: "2.6/6.1"
prerequisites: [03-route-vs-no-route-expected-cost.model, 02-eval-set-construction.spec]
last_reviewed: 2026-08-07
---

# Model Routing 是否併入同一層

## 背景與觸發

CURRENT_CONTEXT 明確指出:可用模型為 Ollama 本地模型與 Gemini,且「路由成本考量的關鍵變數」。`01-taxonomy/00-classification-dimensions.md` 維度五指出 model routing(RouteLLM 式)與 query routing 的決策框架同構——同一套「分類 → 分派」邏輯,既可以決定「這條 query 該走哪個子系統」,也可以決定「這條 query 該用哪個模型回答」。

需要拍板的問題:這兩個決策要合併成同一個 router,還是分開處理?

---
## 考慮的選項與 trade-off

| 選項 | 說明 | 優點 | 缺點 |
|---|---|---|---|
| A. 併入同一分類器 | router 輸出同時含 `route` 與 `model_tier`,例如 `{route: LOOKUP, model: ollama}` | 只需一次分類呼叫,省一次延遲/成本 | 輸出空間變成 route × model 的組合,taxonomy 複雜度上升,範例集需涵蓋交叉情況 |
| B. 獨立的 model router | query routing 與 model routing 是兩個依序執行的獨立分類器 | 各自簡單、可獨立評估 accuracy,一個改動不影響另一個 | 多一次分類呼叫的延遲/成本,若都用 LLM structured output,兩次呼叫可能比併入方案貴 |
| C. 不做動態 model routing,依 route 類型固定對應模型 | 例如 `LOOKUP` 固定用 Ollama、`MULTI_HOP` 固定用 Gemini | 零額外分類成本,邏輯最簡單,可以先上線 | 喪失「同類型 query 中簡單/複雜案例用不同模型」的精細度,可能是次優解 |

---
## 決定

> [VERIFY]:這個決定需要真實數據支持,目前 [03-route-vs-no-route-expected-cost.model.md](03-route-vs-no-route-expected-cost.model.md) 尚未代入真實資料,也還沒有 model routing 本身的 accuracy/成本實測——**這是一個尚待你依實際數據拍板的決定,Claude 不代為決定**。
>
> 建議判斷順序:
> 1. 先用選項 C(依 route 類型固定模型)上線,檢視目前系統上這個做法的成本是否已可接受
> 2. 若 Gemini 呼叫量占比高到成本顯著,才評估選項 A/B 能省多少錢,分析方式可比照 [06-router-tier-cost-tradeoff.model.md](06-router-tier-cost-tradeoff.model.md) 的損益平衡框架
> 3. 只有在有實際數字支持「多一次分類呼叫的成本 < 精細分派省下的模型成本」時,才選 B;若連一次額外呼叫的成本都划不來,直接排除 A/B,維持 C

---
## 重新檢視的觸發條件

- Gemini 或 Ollama 的定價/可用性有重大變動
- 整體查詢量成長到 model 呼叫成本變成顯著開銷項目(具體門檻待 `06-production/00-production-considerations.md` <u>Section 8.2</u> 的成本觀測數據支持)
- 若選了選項 C,但後續數據顯示某個 route 類型內部的模型需求高度分歧(例如 `LOOKUP` 內有一批查詢複雜到 Ollama 答不好),則觸發重新評估選項 A/B
