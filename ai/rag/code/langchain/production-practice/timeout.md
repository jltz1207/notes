# Timeout

## asyncio.timeout vs with\_fallbacks

| Feature | asyncio.timeout | with\_fallbacks (LCEL) |
| :---- | :---- | :---- |
| **Abstraction Level** | Low-level Python event loop control | High-level LangChain / LCEL Runnable pattern |
| **Scope** | Global (Cancels the *entire* async block/step) | Runnable-specific (Switches to a backup Model/Tool) |
| **Failure Behavior** | Hard Stop $\\rightarrow$ Raises asyncio.TimeoutError | Soft Recover $\\rightarrow$ Catches error and executes alternative |
| **Execution Mode** | Strictly Asynchronous (async/await) | Supports both Sync (invoke) and Async (ainvoke) |

```
[ Outer Guardrail: asyncio.timeout(15.0) ]
  └── [ LangGraph Step Execution ]
       └── [ LLM Call: GPT-4o (3s timeout) ]
            | (Fails / Times out)
            ▼ (Triggers with_fallbacks)
       [ Fallback LLM Call: Claude Sonnet ]
```


---

## Code

### asyncio.timeout()

```python
import asyncio

# Hard limit across the entire invocation block
try:
    async with asyncio.timeout(5.0):  # 5-second max cap
        # If this takes 6 seconds, the ENTIRE invocation cancels immediately!
        result = await app.ainvoke({"messages": ["Hello"]}, config=config)
except TimeoutError:
    print("⏱️ The entire graph execution exceeded 5 seconds and was killed.")
```

---
### with\_fallbacks()

```python
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

# Primary model: GPT-4o with a 3-second model-level HTTP timeout
primary_model = ChatOpenAI(model="gpt-4o", timeout=3.0, max_retries=0)

# Fallback model: Claude Sonnet
fallback_model = ChatAnthropic(model="claude-3-5-sonnet-20240620")

# Attach fallback pattern
smart_model = primary_model.with_fallbacks([fallback_model])

# If OpenAI takes longer than 3 seconds or fails, it seamlessly switches to Anthropic
response = smart_model.invoke("Synthesize this document.")
```

---

## Combining Both Patterns in Production 

In a production LangGraph system, you usually use **both** together:

```
[ Outer Guardrail: asyncio.timeout(15.0) ]
  └── [ LangGraph Step Execution ]
       └── [ LLM Call: GPT-4o (3s timeout) ]
            | (Fails / Times out)
            ▼ (Triggers with_fallbacks)
       [ Fallback LLM Call: Claude Sonnet ]
```

- **`with_fallbacks` handles localized resilience:** If `GPT-4o` times out after 3 seconds, `with_fallbacks` catches it and tries `Claude`. The graph continues running.  
    
- **`asyncio.timeout` handles total system safety:** If the entire graph (including fallbacks, tools, and retries) takes more than 15 seconds, `asyncio.timeout` kills the process to free up server resources.

