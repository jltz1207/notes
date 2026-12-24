---
title: NO_RETRIEVAL 分支是否併入 Taxonomy
aliases: [NO_RETRIEVAL ADR]
tags: [rag, routing, decision, adr]
created: 2026-08-07
related: ["[[03-route-vs-no-route-expected-cost.model]]", "[[04-route-vs-no-route-decision.log]]", "[[02-eval-set-construction.spec]]"]
type: architecture-decision
status: draft
concept_id: "1.6"
prerequisites: [04-route-vs-no-route-decision.log, 02-eval-set-construction.spec]
last_reviewed: 2026-08-07
---

# NO_RETRIEVAL 分支是否併入 Taxonomy

## 背景與觸發

`03-advanced-techniques/00-adaptive-rag.md` 提出:不同複雜度的問題該用不同檢索策略,簡單問題(常識性、與知識庫無關但也不完全等同 `OUT_OF_SCOPE` 的問題)理論上根本不需要檢索,直接讓 LLM 回答。

是否要在 taxonomy 新增獨立的 `NO_RETRIEVAL` 類別,取決於 [04-route-vs-no-route-decision.log.md](04-route-vs-no-route-decision.log.md) 的分析是否顯示:目前流量中有一批可觀比例的 query,經過檢索卻沒有真的用到檢索結果(換句話說,檢索是純浪費)。**該 log 目前仍是空骨架**,本篇的決定因此暫時無法拍板。

---
## 考慮的選項與 trade-off

| 選項 | 說明 | 優點 | 缺點 |
|---|---|---|---|
| A. 新增獨立 `NO_RETRIEVAL` 類別 | taxonomy 增加一類,router 多一個分類目標 | 語意清楚,能精準省下不必要的檢索呼叫成本 | 增加 taxonomy 複雜度(見 `01-taxonomy/01-query-taxonomy-design.md` <u>Section 3.4</u>「4–7 類」的粒度原則,超過會互相混淆);需要重新標註/驗證一致率 |
| B. 併入既有 `OUT_OF_SCOPE` | 不新增類別,把「不需檢索」的問題也歸進拒答/直接回覆的既有分支 | 零額外複雜度 | 語意混淆:`OUT_OF_SCOPE` 原意是「與知識庫無關」,`NO_RETRIEVAL` 可能是「與知識庫有關但常識性問題不需要檢索就能答對」,兩者下游處理其實不同(前者該拒答,後者該正常回答只是跳過檢索) |
| C. 不做,維持現狀 | 所有非 `OUT_OF_SCOPE` 的 query 都照常走檢索 | 最簡單,無需改動 | 若確實存在大量免檢索的 query,持續浪費檢索呼叫的延遲與成本 |

---
## 決定

> [VERIFY]:這個決定需要 [04-route-vs-no-route-decision.log.md](04-route-vs-no-route-decision.log.md) 的真實數據支持——目前該 log 尚未填入實測結果,**Claude 不代為拍板**。
>
> 判斷依據建議:
> 1. 先看 [04-route-vs-no-route-decision.log.md](04-route-vs-no-route-decision.log.md) 填入真實數據後,是否有一個 taxonomy 類別(或類別內的一個子群)呈現「檢索結果從未被生成端引用」的模式
> 2. 若該比例顯著(需要你自訂一個業務可接受的門檻,例如 >10% 流量),才值得投入選項 A 的 taxonomy 改動與重新標註成本
> 3. 若比例低或數據不足以下判斷,先選 C,把資源留給 P0 清單裡優先級更高的項目

---
## 重新檢視的觸發條件

- [04-route-vs-no-route-decision.log.md](04-route-vs-no-route-decision.log.md) 補上真實數據後,顯示免檢索 query 佔比達到判斷門檻
- 選了選項 C 之後,若 `06-production/00-production-considerations.md` 的成本觀測數據顯示檢索呼叫成本中有顯著比例來自「撈到的結果從未被使用」的 query,應重新評估
- 若選了選項 B,但下游發現「常識性問題」被錯誤地當成拒答處理(使用者體感變差),應重新評估拆成獨立類別(選項 A)
