---
title: Timeout：asyncio.timeout 與 with_config
aliases: [asyncio.timeout, step_timeout, request timeout]
tags: [rag, langchain, timeout, production]
created: 2026-08-03
related: ["[[performance-tuning]]"]
---

# Timeout

## asyncio.timeout vs with_fallbacks

| 項目 | asyncio.timeout | with_fallbacks（LCEL） |
| :---- | :---- | :---- |
| **抽象層級** | 低階，直接控制 Python event loop | 高階，LangChain / LCEL 的 Runnable pattern |
| **範圍** | 全域（取消*整個* async block / 步驟） | 只針對該 Runnable（換成備用的 model / tool） |
| **失敗時** | 直接中止 → 拋出 asyncio.TimeoutError | 平順恢復 → 接住錯誤，改跑備案 |
| **執行模式** | 只支援非同步（async/await） | 同步（invoke）和非同步（ainvoke）都支援 |

```text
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
### with_fallbacks()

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
## 在 production 同時使用兩者

Production 的 LangGraph 系統通常**兩個一起用**：

```text
[ Outer Guardrail: asyncio.timeout(15.0) ]
  └── [ LangGraph Step Execution ]
       └── [ LLM Call: GPT-4o (3s timeout) ]
            | (Fails / Times out)
            ▼ (Triggers with_fallbacks)
       [ Fallback LLM Call: Claude Sonnet ]
```

- **`with_fallbacks` 負責局部的容錯**：`GPT-4o` 3 秒 timeout 後，`with_fallbacks` 接住錯誤，改試 `Claude`，graph 繼續執行。
- **`asyncio.timeout` 負責整個系統的安全**：整個 graph（包括 fallback、tool、retry）超過 15 秒，`asyncio.timeout` 就中止它，釋放 server 資源。
