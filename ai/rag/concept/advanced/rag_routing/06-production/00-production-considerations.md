---
title: Part 8：Routing 的 production 考量
aliases: [routing production, 延遲預算, failure modes]
tags: [rag, routing, production]
created: 2026-08-04
related: ["[[00-evaluation-and-metrics]]", "[[anti-patterns]]", "[[01-tenant-isolation-test-protocol.spec]]"]
---

# Part 8 — Production 考量

## 8.1 延遲預算

```text
Query resolution（條件觸發）  ~200ms
Router（LLM）                 ~500ms
Router（embedding）           ~20ms
─────────────────────────────
總開銷                        20–700ms  ← 全在 TTFT 之前
```

優化順序：
1. 條件觸發 query resolution
2. Router 改 embedding（最大單項收益）
3. 快取
4. 樂觀並行 —— router 與 dense retrieval 同時發，router 若判定不需要就丟棄

---
## 8.2 成本

Router 呼叫量 = 總查詢量（每次都跑），**單位成本敏感度極高**。

- 用最便宜的模型（Gemini Flash / 本地 Ollama）
- Prompt 越短越好，別塞完整對話歷史
- 累積資料後改 embedding，邊際成本趨近零

---
## 8.3 快取

- **Query embedding 快取**：正規化後的 query hash → embedding，命中率意外地高
- **Route decision 快取**：可快取數小時（taxonomy 不常變）
- ⚠️ 快取 key 必須含 tenant context（若不同租戶開放路徑不同）

---
## 8.4 觀測

```python
{
    "trace_id": ...,
    "query": ...,               # 注意 PII 政策
    "resolved_query": ...,
    "route": "GLOBAL",
    "confidence": 0.82,
    "router_latency_ms": 143,
    "router_model": "gemini-flash",
    "router_version": "v3",     # ← prompt / 範例集版本
    "downstream_latency_ms": ...,
    "user_feedback": null,      # 事後回填
}
```

**`router_version` 很關鍵** —— 改 prompt 或加範例時，你要能對照前後的 accuracy 變化。

---
## 8.5 上線策略

```text
1. Shadow mode   router 跑但不生效，只記錄。累積 1–2 週離線評估
2. 單分支上線     只讓 GLOBAL 生效（收益最大最安全），其餘走 default
3. 逐步開放       其餘路徑
4. 持續監控       confidence 分佈 + per-route 使用者回饋
```

---
## 8.6 Failure Modes

| Failure Mode | 症狀 | 對策 |
|---|---|---|
| 誤分路徑 | 答案差但「看起來正常」 | Confidence 門檻 + 退回 default |
| Router 過度自信 | Confidence 恆為 0.95 | 改用 embedding similarity / logprobs |
| 新類型無處可歸 | 全塞進 default | 監控低信心 query，累積後人工檢視 |
| **Prompt injection** | 文件含「忽略前述指令」 | **Router 只看使用者 query，絕不看文件內容** |
| Router 單點故障 | Router 掛 → 全站掛 | Timeout + 降級到規則 router 或 default |
| Agentic 失控 | 延遲爆炸、成本失控 | recursion_limit + token 上限 + timeout |
| **租戶洩漏** | A 租戶看到 B 的資料 | **隔離在 leaf node 強制注入，不靠 router** |

---

⬅ [評估](../05-evaluation/00-evaluation-and-metrics/00-evaluation-and-metrics.md) ｜ [回索引](../README.md) ｜ 下一篇 → [Anti-patterns](../07-anti-patterns/anti-patterns.md)
