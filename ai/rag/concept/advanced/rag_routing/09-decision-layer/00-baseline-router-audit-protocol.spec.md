---
title: Baseline Router 稽核協定
aliases: [baseline router audit]
tags: [rag, routing, decision]
created: 2026-08-07
related: ["[[01-baseline-router-findings.log]]", "[[03-route-vs-no-route-expected-cost.model]]"]
type: build-spec
status: draft
concept_id: "3.6"
prerequisites: []
last_reviewed: 2026-08-07
---

# Baseline Router 稽核協定

## 目的與觸發時機

量測 AsistAi 現有的隱性路由層──per-user ChromaDB collection(`user_<id>`)+ `knowledge_base_id` metadata filter──在真實 query 上的行為,作為「要不要加一層 semantic router」的成本比較基準(見 [03-route-vs-no-route-expected-cost.model.md](03-route-vs-no-route-expected-cost.model.md))。

觸發時機:
- 著手設計新 router 之前,一次性執行,產出 [01-baseline-router-findings.log.md](01-baseline-router-findings.log.md)
- 之後每次現有 filter 邏輯(collection 命名規則、metadata schema)改動時重跑

---
## 步驟/協定

1. 從既有系統抽取一批真實 query(見「已知限制」——若沒有 query log,這一步需要另外設計)
2. 對每條 query 記錄:目前 baseline 實際檢索到的文件是否命中 ground truth
3. 用 `01-taxonomy/01-query-taxonomy-design.md` 的類別體系,為每條 query 標註 `expected_route`
4. 依類別分組統計:baseline 在哪些 taxonomy 類別上系統性失敗(例如 `GLOBAL` 類的 query 用 top-k 語意檢索天生撈不到全文)
5. 對每個失敗案例寫一句定性描述失敗的代價(量化留給 [02-misclassification-cost-matrix.model.md](02-misclassification-cost-matrix.model.md),本協定只負責蒐集原始觀察)

---
## 可執行程式碼

```python
from dataclasses import dataclass
import chromadb


@dataclass
class AuditQuery:
    query: str
    user_id: str
    knowledge_base_id: str
    expected_route: str  # 套用 01-taxonomy 的類別
    gt_chunks: list[str] | None


def audit_baseline(
    client: chromadb.Client,
    queries: list[AuditQuery],
    k: int = 5,
) -> list[dict]:
    results = []
    for q in queries:
        collection = client.get_collection(f"user_{q.user_id}")
        hits = collection.query(
            query_texts=[q.query],
            n_results=k,
            where={"knowledge_base_id": q.knowledge_base_id},
        )
        hit_ids = hits["ids"][0]
        satisfied = (
            q.gt_chunks is not None
            and any(c in hit_ids for c in q.gt_chunks)
        )
        results.append(
            {
                "query": q.query,
                "expected_route": q.expected_route,
                "satisfied_by_baseline": satisfied,
                "hit_ids": hit_ids,
            }
        )
    return results
```

> [VERIFY]: collection 命名規則假設為 `user_<id>`,需核對實際 ingestion 程式碼是否就是這個格式(可能還帶版本後綴或其他前綴)。
> [VERIFY]: `chromadb.Client.get_collection` / `.query()` 的參數簽名依安裝版本可能不同,需核對 AsistAi 目前 pin 的 `chromadb` 版本文件。

---
## 成功判準

- 至少涵蓋 taxonomy 6 個類別各有樣本(除非某類別在目前流量中確實掛零,需在結果中明確註記,而非略過)
- 每條 query 都有明確的 `satisfied_by_baseline` 判定,不可有「不確定」的灰色地帶超過 10%
- 產出一份可以直接餵給 [01-baseline-router-findings.log.md](01-baseline-router-findings.log.md) 的結構化結果(如上述 `list[dict]`)

---
## 已知限制

- 若 `gt_chunks` 大量缺失(沒有既有 golden set),`satisfied_by_baseline` 只能退化成人工目視判斷,主觀性高,需在結果中標記哪些是人工判斷、哪些是自動比對
- 本協定只測「retrieval 有沒有撈到對的 chunk」,不測「生成端有沒有正確使用撈到的內容」,兩者是不同的失敗面,不可混報
- [VERIFY]: AsistAi 目前是否已有可用的 query log 保留機制;若沒有,步驟 1「抽取真實 query」需要先另外設計蒐集管道,可能超出本協定範圍
