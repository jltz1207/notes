---
title: Context Window
aliases: [context window, context limit]
tags: [llm, token, context-window]
created: 2026-08-03
related: ["[[03-advanced-token-architectures]]", "[[05-misc-concepts]]"]
---

# context window

**Context window** 是模型在任何一刻能容納的 token 上限。

看到 **context window** 或「128k tokens」這類上限時，**token 指的都是 tokenizer 產生的片段 / ID**。

---
## Context window 的上限怎麼算

輸入（context）和輸出（模型的回答）共用同一個上限。每次 API 呼叫都要符合：

$$\text{Input Tokens} + \text{Output Tokens (including Reasoning)} \le \text{Context Window Limit}$$

使用 **128,000 tokens context window** 的模型（例如 GPT-4o）時，整段 prompt 歷史加上模型生成的內容，不能超過 128,000。

---
## 例子：cached tokens 也佔 context window

在 128,000 的 context window 裡放入 120,000 個 cached tokens 和 500 tokens 的新問題，就只剩 7,500 tokens 給最終輸出，超過就會出錯。

| Request 的組成 | Token 數 | 怎麼處理 |
| :---- | :---- | :---- |
| **舊的對話歷史** | **120,000 tokens** | ⚡ 直接從 **cache** 讀 |
| **你的新問題** | **500 tokens** | 🆕 當作**新輸入**處理 |
| **留給 AI 回答的空間** | **7,500 tokens** | 🏗️ 分給 **output 和 reasoning** |
| **Context 總上限** | **128,000 tokens** | **絕對的上限** 🛑 |

> 這 120,000 tokens 雖然「cached」（request 快很多、便宜很多），對模型來說仍然存在：模型要理解新問題時，還是要考慮這些資料。

---
## LLM vs 應用程式（context window）

### 1. LLM 的定義：「某一刻的容量」（stateless）

在純模型這一層，context window 指的是 **LLM 在一次執行裡，能同時處理多少文字**。

- LLM 本身完全是 **stateless**，沒有內建記憶。
- 送 request 給 OpenAI 或 Anthropic 時，模型看你給的這堆 token，生成答案，然後就忘掉你。
- 這堆 token 的大小不能超過 context window 上限。

> 從 LLM 的角度，**沒有任何東西會累積**，每個 request 都從零開始。

---
### 2. 應用程式的定義：「隨時間累積」（stateful）

因為 LLM 是 stateless，我們用 **LangGraph** 這類框架做出有記憶的*假象*。

- LangGraph 把對話記錄存在 database table。
- 每次輸入新訊息，LangGraph 先從歷史 database 取出之前所有的問答，接成一大段文字，再整段送給 LLM。

歷史每一輪都變長，所以 request 送出的 token 總數會**隨時間累積**。
