---
title: 進階的 token 架構
aliases: [reasoning tokens, advanced token architecture]
tags: [llm, token]
created: 2026-08-03
related: ["[[02-usage-metadata]]", "[[04-context-window]]"]
---

# 進階的 token 架構

---
### 4. 進階的 token 架構（Reasoning 與 Cache）

現在的 LLM provider 用進階的基礎設施來提升效能、降低 latency，這些會反映在 message 的 metadata 裡：

#### Prompt Caching（`cache_read` / `cache_creation`）

多次 API 呼叫都送出一模一樣的大段 system instruction 或歷史 context 時，Anthropic、OpenAI 等 provider 會把這些 token 存在記憶體層。

* **Cache read tokens**：直接從 cloud cache server 讀出的 token。幾乎立即處理完，費用通常比一般 input token **最多低 90%**。

#### Reasoning Tokens（`reasoning`）

擅長邏輯推理的模型（例如 OpenAI 的 `o1`、`o3-mini`）在輸出最終答案之前，會先在內部跑「Chain of Thought」。

* 這些思考步驟也會消耗 token。
* 思考的 token 不會出現在最終文字（`content`）裡，但一樣當作 **output tokens** 計費，並顯示在 `output_token_details`。

```json
"usage_metadata": {
  "input_tokens": 1000,
  "output_tokens": 850,
  "total_tokens": 1200,
  "input_token_details": {
    "cache_read": 800
  },
  "output_token_details": {
    "reasoning": 600
  }
}
```

Input Tokens (1000) = 從 cache 讀的 tokens (800) + 重新處理的 tokens (200)

- `output_tokens`（850）：生成的 token 總數。
- `reasoning`（600）：花在隱藏思考階段的 token 數。
- **看得到的內容（250）**：`output_tokens` − `reasoning` = 850 − 600 = 250。只有這 250 tokens 會寫進資料庫的 `content`。
