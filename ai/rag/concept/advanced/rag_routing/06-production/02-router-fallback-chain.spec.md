---
title: Router 故障降級鏈
aliases: [router fallback chain, 降級鏈]
tags: [rag, routing, production, resilience]
created: 2026-08-07
related: ["[[01-tenant-isolation-test-protocol.spec]]", "[[00-production-considerations]]", "[[02-eval-set-construction.spec]]"]
type: build-spec
status: draft
concept_id: "5.4"
prerequisites: [00-production-considerations, 02-eval-set-construction.spec]
last_reviewed: 2026-08-07
---

# Router 故障降級鏈

## 目的與觸發時機

把 `[[00-production-considerations]]` <u>Section 8.6</u> Failure Modes 表中「Router 單點故障 → timeout+降級到規則router或default」這一行,從一句話原則變成具體的降級鏈實作與數值。

觸發時機:router 上線前必須完成並演練過;之後每次改變 router 呼叫的模型/服務供應商時重新演練一次。

---
## 步驟/協定

1. 定義降級鏈順序:LLM router(逾時 T1)→ embedding router(逾時 T2)→ 規則 router(逾時 T3,幾乎不會逾時,因為是本地計算)→ default(`LOOKUP`)
2. 為每一層設定具體 timeout 數值,依 `[[00-production-considerations]]` <u>Section 8.1</u> 的延遲預算反推(LLM router 目標 p95 500ms,timeout 建議設在 p99 附近如 800ms;embedding router 目標 20ms,timeout 可設 100ms 留緩衝)
3. 每次降級都要記錄到 trace(沿用 `[[langgraph-implementation]]` 的 `trace` 累積機制),標明「原本要走哪一層,因為什麼原因降級到哪一層」
4. 設計演練腳本:故意讓 LLM router 逾時/丟例外,驗證系統會自動降級而不是整體掛掉
5. 監控降級率:若降級率持續偏高,代表上游服務不穩,需要告警,而不是默默 fallback 掩蓋問題

---
## 可執行程式碼

```python
import asyncio


class RouterFallbackChain:
    def __init__(self, llm_router, embedding_router, rule_router, timeouts=(0.8, 0.1, 0.05)):
        self.chain = [llm_router, embedding_router, rule_router]
        self.timeouts = timeouts

    async def route(self, query: str, ctx) -> dict:
        trace = []
        for router, timeout in zip(self.chain, self.timeouts):
            try:
                decision = await asyncio.wait_for(router.route(query, ctx), timeout=timeout)
                trace.append(f"{router.__class__.__name__} 成功")
                decision["trace"] = trace
                return decision
            except (asyncio.TimeoutError, Exception) as e:
                trace.append(f"{router.__class__.__name__} 失敗({type(e).__name__}),降級下一層")
        trace.append("全部降級失敗,回退 default=LOOKUP")
        return {"route": "LOOKUP", "confidence": 0.0, "trace": trace}
```

> [VERIFY]: timeout 數值(0.8s/0.1s/0.05s)是依 `[[00-production-considerations]]` <u>Section 8.1</u> 的延遲預算表反推的建議值,未經真實流量下的 p99 分佈驗證,上線前應該用真實延遲監控數字重新校準。
> [VERIFY]: `except Exception` 廣義捕捉所有例外並降級,需核對是否有些例外類型(例如程式邏輯錯誤而非外部服務問題)應該直接拋出而非靜默降級,避免真正的 bug 被 fallback 機制掩蓋。

---
## 成功判準

- 演練腳本能驗證:LLM router 逾時 → 自動降級到 embedding router,且降級全程被記錄在 trace 裡
- 全鏈路都失敗時,系統回傳 default route 而非丟出未處理的例外(router 掛掉不等於服務掛掉)
- 降級事件有獨立的監控指標(降級率、降級到哪一層的分佈),不是淹沒在一般 log 裡

---
## 已知限制

- 本篇只處理 router 本身的故障降級,不處理下游(retrieval/generation)的故障,那是另一個獨立的容錯層
- 若規則 router 也失敗(理論上不太可能,因為是本地計算),鏈路直接跳到 default,沒有更下層的 fallback——這代表規則 router 的穩定性要求最高,不能加入任何可能拋例外的外部依賴
