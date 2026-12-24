# callbacks

## Callbacks

Callbacks work as **asynchronous/synchronous event listeners** bound to the execution pipeline. They decouple operational code (token counting, logging, context checking, metrics tracking) from your primary application logic (prompts, chains, and models). 

---
## Event Lifecycle

```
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

| Lifecycle Hook | When It Triggers | Common Use Case |
| :---- | :---- | :---- |
| on\_llm\_start | Right **before** sending the prompt payload to the LLM. | Pre-execution token checks, guardrails, prompt logging. |
| on\_llm\_end | Right **after** receiving a successful response from the LLM. | Tracking generated token usage, recording latency, response logging. |
| on\_llm\_error | When the LLM call throws an exception (e.g., Context Limit Exceeded, 401 Auth). | Error tracking, alerting, triggering external fallbacks. |
| on\_chain\_start / end | When entering/exiting a LCEL chain or Graph node. | Pipeline step tracing and timing. |
| on\_tool\_start / end | When an Agent calls or receives output from a Tool. | Agent execution inspection. |

---
## Code

from langchain\_core.callbacks import BaseCallbackHandler

class TokenAndLatencyTracker(BaseCallbackHandler):  
     
    \# 1\. Runs BEFORE the call  
    def on\_llm\_start(self, serialized, prompts, \*\*kwargs):  
        print("🚀 Sending prompt to model...")  
        \# Inspect the exact payload going out  
        for p in prompts:  
            print(f"Prompt preview: {p\[:50\]}...")

    \# 2\. Runs AFTER a successful call  
    def on\_llm\_end(self, response, \*\*kwargs):  
        print("✅ Model returned a response.")  
        \# Extract token usage from response metadata  
        token\_usage \= response.llm\_output.get("token\_usage", {})  
        print(f"Tokens used: {token\_usage}")

    \# 3\. Runs if the call FAILS  
    def on\_llm\_error(self, error, \*\*kwargs):  
        print(f"❌ Error during execution: {error}")

\# Option A: Attach the callback to the model directly  
tracker \= TokenAndLatencyTracker()  
model \= ChatOpenAI(model\="gpt-4o", callbacks\=\[tracker\])

\# Option B: Propagates through the entire chain execution just for this invocation  
chain.invoke(  
    {"input": "Explain quantum computing"},  
    config\={"callbacks": \[tracker\]}  
)

\# Option C: Pseudo-code inside LangChain core  
for handler in self.callback\_manager.handlers:  
    handler.on\_llm\_start(serialized, prompts, \*\*kwargs)

