---
title: usage_metadata（LangChain）
aliases: [usage_metadata, input_tokens, output_tokens]
tags: [llm, token, langchain, cost]
created: 2026-08-03
related: ["[[01-token-basics]]", "[[03-advanced-token-architectures]]"]
---

# usage_metadata（Langchain）

## Token 用量的 3 個指標

在 LangGraph 的 LLM node 呼叫模型時，`usage_metadata` 會記錄三個指標，各有用途：

```json
"usage_metadata": {
  "input_tokens": 1420,
  "output_tokens": 435,
  "total_tokens": 1855
}
```

---
## 怎麼取得

### a) 直接讀 attribute

```python
# 2. Access the usage_metadata attribute directly
usage = ai_message.usage_metadata

print("Input Tokens:", usage["input_tokens"])
print("Output Tokens:", usage["output_tokens"])
print("Total Tokens:", usage["total_tokens"])
```

---
### b) response_metadata 裡的 OpenAI 格式

```python
token_usage = ai_message.response_metadata.get("token_usage", {})

input_tokens = token_usage.get("prompt_tokens")
output_tokens = token_usage.get("completion_tokens")
total_tokens = token_usage.get("total_tokens")
```

---
## 說明

#### A. Input Tokens（Prompt Tokens）

你送*進*模型的所有內容，包括：

* SystemMessage 的系統指令。
* 對話歷史（之前所有 HumanMessage 和 AIMessage 的文字）。
* 從外部 vector database 檢索來的 context（RAG）。
* graph 設定自動加入、看不見的內部指令。

#### B. Output Tokens（Completion Tokens）

模型*生成*的文字量。對 cloud provider 來說，生成 output token 比讀 input token 更花算力和時間，所以單價明顯較高。

#### C. Total Tokens

單純相加：INPUT + OUTPUT

- 這個指標用來檢查有沒有超過 context window（例如 GPT-4o 的上限是 128,000 tokens）。
- Total tokens 超過上限時，模型會拋出 runtime error。
