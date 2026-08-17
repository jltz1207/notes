# Code (LangChain)

## Example (Claude)

```python
import os
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

# Initialize the model
llm = ChatAnthropic(
    model="claude-3-5-sonnet-20241022",
    temperature=0
)

# Define a long system prompt with cache_control marked on the content block
system_prompt_text = "You are an enterprise support bot..." + (" long prompt context " * 500)

messages = [
    SystemMessage(
        content=[
            {
                "type": "text",
                "text": system_prompt_text,
                # Highlight: Tells Claude to cache everything up to this block
                "cache_control": {"type": "ephemeral"}
            }
        ]
    ),
    HumanMessage(content="What is my account status?")
]

# First Call: CACHE MISS (Computes prefill & caches GPU blocks)
response_1 = llm.invoke(messages)
print("Call 1 Token Usage:", response_1.usage_metadata)

# Second Call: CACHE HIT (Reuses the cached system prompt from Radix Tree)
response_2 = llm.invoke(messages)
print("Call 2 Token Usage:", response_2.usage_metadata)
```

---

OpenAI, DeepSeek: cache automatically (no `cache_control` block needed).
