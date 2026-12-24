---
title: Baseline Router 實測記錄
aliases: [baseline router findings]
tags: [rag, routing, decision, log]
created: 2026-08-07
related: ["[[03-route-vs-no-route-expected-cost.model]]", "[[00-baseline-router-audit-protocol.spec]]"]
type: evidence-log
status: needs-data
concept_id: "3.6"
prerequisites: [00-baseline-router-audit-protocol.spec]
last_reviewed: 2026-08-07
evidence_status: pending
---

# Baseline Router 實測記錄

## 對應的 spec/model

本篇記錄 [00-baseline-router-audit-protocol.spec.md](00-baseline-router-audit-protocol.spec.md) 執行後的實際結果。

---
## 執行日期與版本

> TODO: 填入實際執行日期、資料來源(哪一批 query log 或哪次模擬)、涉及的模型版本(embedding model / ChromaDB 版本)。

---
## 數據結果

> TODO: 貼上 `audit_baseline()` 實際跑出的結果,依 taxonomy 類別分組(命中率、樣本數)。
>
> 這個欄位需要真實系統資料——Claude 不可代填。填入模擬數字會讓後續 [03-route-vs-no-route-expected-cost.model.md](03-route-vs-no-route-expected-cost.model.md) 的計算建立在假資料上,判斷會失真,這正是這份 evidence-log 存在的意義:區分「方法論」與「真的跑出來的數字」。

---
## 觀察到的誤判案例(至少 1 則)

> TODO: 至少貼一則 baseline 檢索失敗的真實 query,需包含:
> - query 原文
> - 預期應該撈到的內容(或應該走的路徑)
> - baseline 實際撈到什麼 / 實際行為
> - 為什麼不足,以及這個失敗對應 `00-foundations/01-first-principles.md` 哪一種崩潰形態
