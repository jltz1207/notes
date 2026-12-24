---
title: Router latency p50/p95
aliases: [router latency, p50, p95]
tags: [rag, routing, evaluation, latency]
created: 2026-08-07
related: ["[[04-cost-weighted-error]]", "[[06-confidence-distribution]]"]
---

# 5. Router latency p50/p95

```text
p50 = 190ms —> 一半的請求比它快，一半比它慢。也就是中位數
p95 = 1400ms —> 95% 的請求比它快，只有最慢的 5% 超過它
p99 = 4200ms —> 99% 比它快，只有最慢的 1% 超過它
```

**具體體感**：

```text
使用者按下送出
  ↓
[ 空白 ] query resolver 300ms (pre-router)
[ 空白 ] router  1400ms   ← p95 落在這
[ 空白 ] retrieve 400ms
[ 空白 ] rerank  300ms
  ↓
第一個字出現（TTFT = 2.4s）
```

純空白等待的體感約是有回饋等待的 1.5~2 倍，所以這 2.4 秒感覺像 4 秒。而且每 20 個使用者就有 1 個吃到。

**p50 為什麼不夠**：180ms 的 p50 會讓你在本機開發時完全感覺不到問題——你自己測十次都很快。尾巴只在線上流量才看得到，主要來自 provider 側排隊。

---
## 跟前四條指標的 Trade off

| 想做的事 | accuracy 影響 | latency 影響 |
|---|---|---|
| 補 GLOBAL 的 few-shot <br> ->「補」幾個Example | ↑ | ↑ prompt 變長 |
| 加 CoT (Chain of Thought) <br> -> 讓模型先推理再分類 | ↑↑ | ↑↑↑ 輸出 token 大增 |
| 換更小的模型 | ↓ | ↓↓ |

---
### ⭐ CoT（先推理再分類）
- 這是最貴的一格，而且貴得不成比例。
- 原因在於它動的是輸出token
```text
不用 CoT：直接輸出 {"route": "GLOBAL"}          ≈ 10 tokens
用 CoT：  先寫 100 字推理，再輸出結論            ≈ 150 tokens
```

---
### Example

> **Input**：我昨天刷卡扣款成功了，但到現在系統還顯示未付費，你們這什麼爛系統，再不處理我就去消基會檢舉！<br>
> **Prompt 需求**：請先分析用戶遇到的具體狀況與訴求，最後再給出分類。

<br/>

> **模型輸出**：
> **推理過程**：
> 1. 用戶提及「刷卡已扣款，但系統顯示未付費」，這涉及金流與系統狀態不同步，屬於系統功能異常或帳務確認問題。
> 2. 用戶雖然使用了激烈字眼（爛系統、檢舉），但其核心訴求是解決「付費狀態未更新」的問題，而非單純無理取鬧。
> 3. 綜合評估，核心問題需要技術或帳務人員後續排查。
>
>
> **最終分類**：`【帳務問題】`

---
## 修法順序

| | 做法 | 為什麼在這個位置 |
|---|---|---|
| **0** | **開 prompt caching** (provider的) | 影響 100% 呼叫，零 accuracy 代價，且會改變後面幾步的必要性 |
| **1** | **router 與 retrieve 平行跑** | LOOKUP 佔流量 60%+，先發檢索出去，router 判出來不是就丟掉。用浪費的 token 換掉整段 router 延遲，對 p95 的效果最大 |
| 2 | 限 `max_tokens` + structured output | 零代價，順便消除 JSON 解析失敗 |
| 3 | Semantic cache（router 專用，閾值可鬆）(application cache) | 有量，但要多一個向量索引 |
| 4 | 砍 prompt | 開了 prompt caching 之後收益有限，且可能傷 accuracy |
| 5 | 換小模型 / 微調小分類器 | 最後手段 |

---
### Application caching 

`cache[standalone_query] = 分類`

``` python
router_key   = f"router:{hash(standalone_query)}"
resolver_key = f"{kb_id}:resolver:{history_hash}:{raw_query_hash}"
```

- **standalone query**（resolver 的輸出）而不是原始輸入。
    - 改寫後的「reranker 的延遲」是穩定的，命中率高得多。
- **history_hash**
    - = 把這段對話歷史算成一個固定長度的字串
```text
第 1 輪：history = []              → hash_0
第 2 輪：history = [Q1, A1]        → hash_1
第 3 輪：history = [Q1,A1,Q2,A2]   → hash_2
```

**但這個 key 有個租戶安全問題**：如果不同租戶問了同樣的問題，命中的是同一筆 cache。對 router 來說還好（分類結果不含資料），但如果你之後把 cache 擴大到檢索結果或答案，**key 必須包含 kb_id**，否則就是跨租戶資料洩漏。這是前面 6.6 節提到的坑，很容易在加 cache 時無意中踩到。

---
### semantic cache
把 query 的 embedding 拿去比對，相似度超過閾值就命中。「合約付款期限幾天」和「付款期限是多久」exact match 撈不到，semantic cache 可以。代價是多一次 embedding 呼叫（但那很便宜），以及要小心閾值設太鬆會命中錯誤的 cache。

```text
新 query「付款期限是多久」
   ↓
[Embedding model]  →  [0.23, -0.11, 0.87, ...]   ← 一個向量，不是文字
   ↓
拿去跟 cache 裡存過的向量算相似度
   ↓
最高相似度 0.94 ≥ 閾值 0.90？
   ├─ 是 → 直接回傳那筆存好的結果（router 判過的 "LOOKUP"）
   └─ 否 → 跑真正的 router，跑完把 (向量, 結果) 存進 cache

```
Cache 裡存的是一堆 (向量, router 輸出) 的配對。查詢就是一次向量搜尋——沒有任何生成，沒有任何推理。

---
### 砍 prompt (前提：沒有prompt caching)

「從 20 條精簡到 8 條高品質的」——這條的 accuracy 可能反而變好，原因就是前面說的注意力稀釋。

怎麼選那 8 條？**用 confusion matrix 挑**。你的資料顯示所有錯誤單向流入 LOOKUP，那 8 條就應該優先放「容易被誤判成 LOOKUP 的 GLOBAL / METADATA / OUT_OF_SCOPE 案例」，而不是每類平均分配 2 條。

**表格漏掉的一項：prompt caching。** 如果你的 provider 支援（Anthropic、OpenAI、Gemini 都有），router 的固定 prompt 部分可以被 cache 住，重複呼叫時 prefill 幾乎免費。這會讓「砍 prompt」的收益大幅下降——因為長 prompt 的成本本來就被 cache 吃掉了。**所以第 2 步之前應該先確認有沒有開 prompt caching**，開了的話這步可能根本不用做。

---
### 限 max_tokens/structured output (output token)

「設 32 就夠」——前提是**沒有用 CoT**。如果輸出格式是 `{"route": "GLOBAL", "confidence": 0.87}`，32 綽綽有餘。

但要小心一個 failure mode：**截斷會產生無效 JSON**。`{"route": "GLOB` 這種輸出解析失敗，你的 fallback 邏輯會把它丟給預設類別——於是延遲省下來了，但錯誤率悄悄上升，而且是**單向流入預設類別**（正好是你資料裡已經有的病）。

所以限 max_tokens 之後要監控 **parse failure rate**，這是一個表格沒提但必須有的指標。

更穩的做法是用 **structured output / constrained decoding**（`response_format` 或 function calling），讓輸出格式在解碼層面就被約束住，不可能產生無效 JSON，也自然限制了長度。

---
### 4. 換小模型

「最後手段」是對的。補充幾點：

- **先試同系列的小版本**（例如 Gemini Pro → Flash），行為模式較接近，遷移風險低於換 provider
- **微調的小分類器是被忽略的選項**。分類是最適合微調的任務之一，一個微調過的小模型在**你的 taxonomy 上**常常勝過通用大模型，延遲低一個數量級，而且信心分數是真正校準過的（解決了前面說的「LLM 自陳 confidence 不可信」問題）。代價是需要訓練資料——但你的 eval set 加上線上 log 本來就在累積這個
- **換完之後要重新設定所有閾值**。confidence 的分佈會完全改變，`OUT_OF_SCOPE` 的判定門檻、post-retrieval 的分數 gate 全部要重調

---

⬅ [上一篇：Cost-weighted error](04-cost-weighted-error.md) ｜ [回索引](README.md) ｜ 下一篇 → [Confidence 分佈](06-confidence-distribution.md)
