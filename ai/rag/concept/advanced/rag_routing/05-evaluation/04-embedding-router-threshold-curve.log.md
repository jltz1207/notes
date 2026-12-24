---
title: Embedding Router Threshold 曲線實測
aliases: [threshold curve, embedding router threshold]
tags: [rag, routing, evaluation, log]
created: 2026-08-07
related: ["[[06-router-tier-cost-tradeoff.model]]", "[[02-eval-set-construction.spec]]", "[[03-cascade-router-eval.log]]"]
type: evidence-log
status: needs-data
concept_id: "3.3"
prerequisites: [02-eval-set-construction.spec, 03-cascade-router-eval.log]
last_reviewed: 2026-08-07
evidence_status: pending
---

# Embedding Router Threshold 曲線實測

## 對應的 spec/model

本篇記錄用 `02-implementation/routing-methods.md` <u>Section 4.3</u> 的 `EmbeddingRouter`,對 [02-eval-set-construction.spec.md](02-eval-set-construction.spec.md) 產出的標註集掃描 threshold 0.5→0.9 的實際結果。

**目前阻塞**:需要 [03-cascade-router-eval.log.md](03-cascade-router-eval.log.md) 先有真實資料,確認 embedding 層本身跑得動且輸出合理,才適合花時間掃完整條 threshold 曲線。

---
## 執行日期與版本

> TODO: 填入執行日期、embedding 模型名稱與版本、`ROUTE_EXAMPLES` 範例集的版本(之後修改範例集需重新掃一次,並在這裡保留歷史記錄以便對照)。

---
## 數據結果

> TODO: 貼上實際掃描結果,建議格式:
>
> | threshold | accuracy | coverage(未落入 fallback 的比例) |
> |---|---|---|
> | 0.50 | ? | ? |
> | 0.60 | ? | ? |
> | 0.70 | ? | ? |
> | 0.75 | ? | ? |
> | 0.80 | ? | ? |
> | 0.90 | ? | ? |
>
> 並標出選定的拐點與理由(拐點通常是 accuracy 增幅開始明顯小於 coverage 損失的那個點)。

---
## 觀察到的誤判案例(至少 1 則)

> TODO: 記錄拐點附近的邊界誤判——即相似度分數剛好卡在 threshold 上下的案例。這類案例最能說明問題出在「範例集涵蓋不足」還是「threshold 設定不當」,兩者的修法不同(前者要補範例,後者只需調數字)。
