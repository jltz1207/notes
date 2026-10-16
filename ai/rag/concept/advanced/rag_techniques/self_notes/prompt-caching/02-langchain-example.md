---
title: Prompt Caching — LangChain + Claude 範例
aliases: [cache_control LangChain, ChatAnthropic prompt caching]
tags: [llm, prompt-caching, langchain, claude, code]
created: 2026-08-17
related:
  - "[[01-radix-tries-and-caching]]"
  - "[[02-code-example]]"
---
# Prompt Caching — LangChain + Claude

> [!summary] TL;DR
> - 在 content block 上加 `"cache_control": {"type": "ephemeral"}`，Claude 會快取「到這個 block 為止」的整段 prefix。第一次呼叫寫入 cache，之後同樣 prefix 的呼叫讀 cache。
> - 原筆記的 `claude-3-5-sonnet-20241022` 是舊型號；改成 `claude-sonnet-5-5` 時**要拿掉 `temperature=0`**：Claude Sonnet 5.5 對非預設的 sampling 參數回 400。
> - 驗證 cache 有沒有生效：LangChain 把 Anthropic 的 `cache_read_input_tokens` / `cache_creation_input_tokens` 放在 `usage_metadata["input_token_details"]` 的 `cache_read` / `cache_creation`（**實測**原始碼）。注意 LangChain 的 `input_tokens` 已經把 cache 的 token **加回去**，和 Anthropic 原生的 `input_tokens`（只算未快取部分）意思不同。
> - prefix 太短不會快取，也不會報錯：Claude Sonnet 5.5 最少 512 tokens。預設 TTL 5 分鐘。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-anthropic 1.7.6、langchain-core 1.6.11。
> - **實測範圍**：用 `ChatAnthropic._get_request_payload()` 確認 `cache_control` 原封不動進了 request 的 `system`；讀 `_create_usage_metadata()` 原始碼確認 usage 欄位對應。**沒有實際呼叫 API**（環境沒有 API key），所以下面沒有 cache hit 的實際 token 數字。
> - Claude 的規格（最低 token 數、TTL、價格倍率、sampling 限制）引自 Anthropic 官方 API 文件，未實測。

---
## 1. Code

---
### 1.1 範例

```python
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

# 不要傳 temperature：Claude Sonnet 5.5 對非預設的 sampling 參數會回 400
llm = ChatAnthropic(model="claude-sonnet-5-5")

# 長 system prompt；要超過模型的最低可快取長度（Sonnet 5.5：512 tokens）
system_prompt_text = "You are an enterprise support bot..." + (" long prompt context " * 500)

messages = [
    SystemMessage(content=[{
        "type": "text",
        "text": system_prompt_text,
        "cache_control": {"type": "ephemeral"},   # 快取到這個 block 為止的 prefix
    }]),
    HumanMessage(content="What is my account status?"),
]

r1 = llm.invoke(messages)   # 第一次：cache miss，寫入 cache
r2 = llm.invoke(messages)   # 第二次（5 分鐘內）：cache hit
for r in (r1, r2):
    d = r.usage_metadata["input_token_details"]
    print("cache_creation:", d.get("cache_creation"), "cache_read:", d.get("cache_read"))
```

預期（**未實測**，依官方文件推論）：第一次 `cache_creation` > 0、`cache_read` = 0；第二次相反。如果兩次 `cache_read` 都是 0，代表 prefix 太短或 prefix 每次都不一樣（例如 system prompt 裡有時間戳）。

---
### 1.2 圖解：cache 的邊界和 usage 欄位

`cache_control` 放在 system 那個 block 上，快取到那裡為止：

```mermaid
flowchart LR
    subgraph REQ["Request（順序：tools → system → messages）"]
        SYS["system<br>You are an enterprise support bot …<br>+ long prompt context ×500<br>cache_control: ephemeral"]
        HUM["HumanMessage<br>What is my account status?"]
    end
    SYS -->|"到這個 block 為止的 prefix"| CACHE[("Claude prompt cache<br>TTL 5 分鐘")]
    HUM -->|"在 breakpoint 之後"| NEW["每次都算一般 input"]
```

r1 寫入 cache、r2 讀 cache 時，數字落在哪些欄位（對照 `_create_usage_metadata()` 原始碼，**實測**原始碼、未實測 API）：

```mermaid
flowchart LR
    subgraph ANT["Anthropic response.usage"]
        a1["input_tokens<br>只算未快取的部分"]
        a2["cache_creation_input_tokens<br>r1 時大於 0"]
        a3["cache_read_input_tokens<br>r2 時大於 0"]
    end
    subgraph LC["LangChain usage_metadata"]
        l1["input_tokens<br>= 三個加總"]
        l2["input_token_details.cache_creation"]
        l3["input_token_details.cache_read"]
    end
    a1 --> l1
    a2 --> l1
    a3 --> l1
    a2 --> l2
    a3 --> l3
```

- 要判斷有沒有命中，看 `cache_read`，不要看 `input_tokens`：LangChain 的 `input_tokens` 把三者加總，同一個 prompt 命中前後幾乎一樣（**推論**，依上面的加總方式）。

---
### 1.3 實測：`cache_control` 有沒有被送出去

```python
llm = ChatAnthropic(model="claude-sonnet-5-5", api_key="sk-dummy")
msgs = [SystemMessage(content=[{"type": "text", "text": "x" * 10, "cache_control": {"type": "ephemeral"}}]),
        HumanMessage(content="hi")]
p = llm._get_request_payload(msgs)
print({k: v for k, v in p.items() if k != "messages"})
```

```text
{'model': 'claude-sonnet-5-5', 'max_tokens': 128000, 'system': [{'type': 'text', 'text': 'xxxxxxxxxx', 'cache_control': {'type': 'ephemeral'}}]}
```

- `SystemMessage` 被轉成 Anthropic 的 top-level `system`，`cache_control` 原封不動保留。
- 這個版本的 `ChatAnthropic` 沒指定時把 `max_tokens` 設成 128000（**實測**）。

---
## 2. 細節

---
### 2.1 Claude prompt caching 的規則（引自官方文件，未實測）

- **TTL**：`{"type": "ephemeral"}` 預設 5 分鐘；`{"type": "ephemeral", "ttl": "1h"}` 是 1 小時。每次 cache read 會把計時重設。
- **價格**：寫入 5 分鐘 cache 約 1.25× input 價格、1 小時約 2×；讀取約 0.1×（部分新模型更低）。所以 5 分鐘 TTL 只要第二次就回本。
- **最低長度**：依模型不同，例如 Claude Opus 5.5 / Sonnet 5.5 / Haiku 5.5 為 512 tokens，Haiku 4.5 為 4096 tokens。不到門檻**靜默不快取**，只會看到 `cache_creation_input_tokens: 0`。
- **隔離範圍**：Claude API 上 cache 依 workspace 隔離，從不跨 organization 共用。
- 一個 request 最多 4 個 breakpoint。

---
### 2.2 其他廠商

原筆記：OpenAI、DeepSeek 會**自動**快取，不需要 `cache_control`（**未查證**各自的最低長度與 TTL）。

---
## Self-Test

1. `cache_control` 快取的是那一個 block，還是到那個 block 為止的整段 prefix？
2. 把這個範例換成 `claude-sonnet-5-5` 時，原筆記哪個參數要拿掉？為什麼？
3. 在 LangChain 裡要看哪個欄位判斷 cache hit？LangChain 的 `input_tokens` 和 Anthropic 原生的有什麼不同？
4. system prompt 只有 300 tokens 時，加了 `cache_control` 會怎樣？

<details>
<summary>答案</summary>

1. 到那個 block 為止的整段 prefix（tools → system → messages 的順序）。
2. `temperature=0`。Claude Sonnet 5.5 對非預設的 sampling 參數回 400。
3. `usage_metadata["input_token_details"]["cache_read"]`（> 0 代表 hit）。LangChain 的 `input_tokens` = 未快取 + cache_read + cache_creation；Anthropic 原生的 `input_tokens` 只有未快取的部分。
4. 低於最低長度（Sonnet 5.5 為 512），不會快取也不會報錯，`cache_creation` 為 0。

</details>
