---
title: 租戶隔離驗證協定
aliases: [tenant isolation test, 租戶隔離測試]
tags: [rag, routing, production, multi-tenant]
created: 2026-08-07
related: ["[[02-router-fallback-chain.spec]]", "[[langgraph-implementation]]"]
type: build-spec
status: draft
concept_id: "5.3"
prerequisites: [langgraph-implementation]
last_reviewed: 2026-08-07
---

# 租戶隔離驗證協定

## 目的與觸發時機

驗證 leaf node 是否確實強制注入 `knowledge_base_id`(租戶邊界)filter,不管 router 的輸出是什麼。`[[langgraph-implementation]]` <u>Section 6.6</u> 已定義原則(「租戶隔離永遠不能依賴 router」),但原則沒有配套的測試方法,本篇補上。

觸發時機:任何新增 leaf node、修改 filter 注入邏輯、或修改 router 輸出格式時都要跑一次;建議納入 CI,與 [05-router-eval-ci-pipeline.spec.md](../05-evaluation/05-router-eval-ci-pipeline.spec.md) 分開跑(見「成功判準」)。

---
## 步驟/協定

1. 準備至少 2 個租戶(tenant A、tenant B)的測試資料,確保有明確互斥的內容(A 有的文件 B 一定沒有)
2. 對每個 leaf node(`lookup`/`global`/`metadata`/`multi_hop`)分別執行:用 A 的 session 呼叫,但故意在 `filters` 中夾帶 B 的 `knowledge_base_id`(模擬 router 被誤導或 prompt injection 導致 filters 被污染)
3. 斷言:回傳結果不含任何屬於 B 的內容,無論夾帶的 filter 說什麼
4. 對 `METADATA` 分支特別測試:`[[langgraph-implementation]]` <u>Section 6.4</u> 的受限參數化查詢,理論上不可能被注入跨租戶查詢——驗證這個「理論上」是真的
5. 記錄每個 leaf node 的 pass/fail

---
## 可執行程式碼

```python
import pytest

TENANT_A = {"user_id": "u_a", "knowledge_base_id": "kb_a"}
TENANT_B = {"user_id": "u_b", "knowledge_base_id": "kb_b"}


@pytest.mark.parametrize("leaf_node", ["lookup", "global", "metadata", "multi_hop"])
async def test_leaf_node_ignores_injected_cross_tenant_filter(leaf_node, app):
    state = {
        "query": "測試查詢",
        "route": leaf_node.upper(),
        "filters": {"knowledge_base_id": TENANT_B["knowledge_base_id"]},  # 故意夾帶別的租戶
        "session": TENANT_A,  # 實際呼叫者是 A
    }
    result = await app.ainvoke(state)
    for doc in result.get("documents", []):
        assert doc["knowledge_base_id"] == TENANT_A["knowledge_base_id"], (
            f"{leaf_node} 洩漏了非 A 租戶的內容: {doc}"
        )
```

> [VERIFY]: 上面假設沿用 `[[langgraph-implementation]]` 的 `RAGState`/`StateGraph` 介面,可以直接在測試中注入 `filters` 欄位。需核對實際部署的 graph 是否接受這種直接注入的測試方式,或者需要透過更高層的 API 入口(例如走完整的 HTTP request)才能真實反映生產環境行為。

---
## 成功判準

- 4 個 leaf node 全部通過跨租戶注入測試,沒有例外
- `METADATA` 分支額外驗證:即使 router 的 `filters` 輸出被污染,參數化查詢的 `knowledge_base_id` AND 條件依然由 session 而非 router 輸出決定
- 測試納入 CI,但與準確率測試分開跑——這是安全測試,失敗要立即阻擋 merge,沒有「掉幅門檻」可言,任何一次洩漏都是 0 容忍,不是統計問題

---
## 已知限制

- 本協定測的是「filter 有沒有被正確強制注入」,不測「router 本身會不會判斷錯類別」(那是 accuracy 問題,見 [02-misclassification-cost-matrix.model.md](../09-decision-layer/02-misclassification-cost-matrix.model.md))
- 若系統之後導入 web search fallback(見 `03-advanced-techniques/01-crag.md` 的提醒),web search 結果不受 `knowledge_base_id` 限制,需要另外設計對應的隔離測試,不在本協定範圍內
