---
title: 尚未掌握的概念
aliases: [misc LLM concepts, TTFT, throughput]
tags: [llm, token]
created: 2026-08-03
related: ["[[04-context-window]]", "[[02-latency]]"]
---

# 尚未掌握的概念

---
### 1. Tokenizer 與 ID 的差異

模型看到的不是單字，而是數字 ID。**Tokenizer**（例如 OpenAI 的 cl100k_base 或 o200k_base）負責把文字切成片段。

* **陷阱**：
  * 「1 token $\approx$ 0.75 個單字」只是英文的粗略估計。Code、特殊字元、非英文語言的 token 數可能多很多。
  * 不同的模型家族用不同的 tokenizer。用 GPT-4 的 library 算 token，卻把文字送給 Claude，結果就不準。
* **要學的**：在 backend 呼叫 API 之前，怎麼用 tiktoken（OpenAI）或 tokenizers（Hugging Face）準確計算 token。

---
### 2. Context 裁剪與 window 管理策略

LangGraph 的歷史會一直累積，所以要主動避免 agent 撞到 context window 上限。

* **要學的**：
  * **Sliding window / 固定上限**：歷史太長時，刪掉最舊的訊息。
  * **Summary memory**：用較便宜的模型把舊訊息壓縮成條列摘要，用 500 tokens 的核心 context 取代 50,000 tokens 的原始歷史。
  * **Semantic truncation**：用 vector database *只*取出和目前問題相關的過去訊息，不要盲目送出整段歷史。

---
### 3. Prompt caching 的觸發條件（5 分鐘規則）

Anthropic、OpenAI 等 provider 會自動 cache prompt，但**前綴必須一字不差**。

* **陷阱**：
  * 只要改了 system prompt *開頭*的一個字元，整個 cache 就失效。
  * 一般的 cache 通常在閒置 5 分鐘後過期。
* **要學的**：怎麼安排 prompt 的順序。固定的內容（system prompt、大型參考文件、RAG context）放最上面，變動大的內容（使用者最新訊息、目前時間）放最下面。

---
### 4. Time-to-First-Token（TTFT）vs Throughput

從軟體工程的角度，latency 很重要。Token 生成有兩個不同的速度指標：

* **TTFT（latency）**：使用者看著空白畫面，等第一個字出現的時間。很大的 input_tokens 和模型內部的 reasoning_tokens 影響最大。
* **Throughput（速度）**：開始之後，文字串流到畫面的速度（每秒幾個 token）。
