---
title: LangChain Callbacks
aliases: [callbacks, BaseCallbackHandler, callback lifecycle]
tags: [rag, langchain, callbacks, observability]
created: 2026-08-03
related: ["[[12-runnable-binding]]", "[[03-circuit-breaker]]"]
---

# callbacks

## Callbacks

Callback 是綁在執行 pipeline 上的 **event listener（同步或非同步）**。

它把兩種 code 分開：
- 維運用的 code：token 計數、logging、context 檢查、指標追蹤
- 主要的應用邏輯：prompt、chain、model

---
## Event Lifecycle

```text
[ Your App ]
  |
  1. Calls model.invoke()
  |
  ├──→ [LangChain Core Engine]
  |          |
  |          ├──→ Emits 'on_llm_start' event ──→ Executes Handler 1, Handler 2...
  |          |
  |          ├──→ Makes actual HTTP API call to Provider (e.g., OpenAI, Ollama)
  |          |
  |          ├──→ Emits 'on_llm_end' event ────→ Executes Handler 1, Handler 2...
  |          |     (or 'on_llm_error')
  |
  └── Returns LLM Response to Your App
```

| Lifecycle hook | 什麼時候觸發 | 常見用途 |
| :---- | :---- | :---- |
| on_llm_start | 把 prompt payload 送給 LLM **之前** | 執行前檢查 token、guardrail、記錄 prompt |
| on_llm_end | 成功收到 LLM 回應**之後** | 追蹤生成的 token 用量、記錄 latency、記錄回應 |
| on_llm_error | LLM 呼叫拋出 exception（例如 Context Limit Exceeded、401 Auth） | 追蹤錯誤、告警、觸發外部 fallback |
| on_chain_start / end | 進入 / 離開 LCEL chain 或 graph node | 追蹤 pipeline 各步驟與耗時 |
| on_tool_start / end | Agent 呼叫 tool，或收到 tool 的輸出 | 檢查 agent 的執行過程 |

---
## Code

```python
from langchain_core.callbacks import BaseCallbackHandler

class TokenAndLatencyTracker(BaseCallbackHandler):

    # 1. Runs BEFORE the call
    def on_llm_start(self, serialized, prompts, **kwargs):
        print("🚀 Sending prompt to model...")
        # Inspect the exact payload going out
        for p in prompts:
            print(f"Prompt preview: {p[:50]}...")

    # 2. Runs AFTER a successful call
    def on_llm_end(self, response, **kwargs):
        print("✅ Model returned a response.")
        # Extract token usage from response metadata
        token_usage = response.llm_output.get("token_usage", {})
        print(f"Tokens used: {token_usage}")

    # 3. Runs if the call FAILS
    def on_llm_error(self, error, **kwargs):
        print(f"❌ Error during execution: {error}")

# Option A: Attach the callback to the model directly
tracker = TokenAndLatencyTracker()
model = ChatOpenAI(model="gpt-4o", callbacks=[tracker])

# Option B: Propagates through the entire chain execution just for this invocation
chain.invoke(
    {"input": "Explain quantum computing"},
    config={"callbacks": [tracker]}
)

# Option C: Pseudo-code inside LangChain core
for handler in self.callback_manager.handlers:
    handler.on_llm_start(serialized, prompts, **kwargs)
```
