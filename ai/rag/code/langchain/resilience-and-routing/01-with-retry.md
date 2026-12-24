---
title: with_retry
aliases: [with_retry, retry, exponential backoff]
tags: [rag, langchain, resilience]
created: 2026-08-03
related: ["[[12-runnable-binding]]", "[[02-with-fallbacks]]"]
---

# with\_retry

The `.with_retry()` method is an LCEL (LangChain Expression Language) utility that wraps any `Runnable`—including `BaseChatModel` instances—in a resilience wrapper (`RunnableRetry`) 

```python
model_with_retry = model.with_retry(
    stop_after_attempt=3,                     # Total attempts before giving up
    retry_if_exception_type=(Exception,),     # Specific exceptions to catch
    wait_exponential_jitter=True,             # Add random jitter to retry delays
    exponential_jitter_params={               # Exponential backoff tuning
        "initial": 1.0,  # First wait duration in seconds
        "max": 10.0,     # Ceiling cap on delay between retries
        "exp_base": 2,   # Multiplier base
        "jitter": 1      # Jitter factor
    }
)
```

---
## Best Practice

- **Scope retries tightly:** Keep retry logic attached directly to the LLM node (model.with\_retry()) rather than wrapping an entire multi-step chain. If a downstream step fails after an LLM call succeeds, wrapping the entire chain forces unnecessary duplicate LLM calls.  
    
- **Context Window Caution:** Do **not** rely on .with\_retry() alone for context length errors (e.g., BadRequestError: context\_length\_exceeded). Retrying the exact same oversized prompt payload will simply fail again every time. Use .with\_fallbacks() or dynamic prompt trimming for context size issues.


---

Particle Examples

---
### (A) Selective Retries for Specific Errors

- retry on network errors, 5xx errors (No Bad request)

```python
model_with_retry = model.with_retry(
    stop_after_attempt=3,                     # Total attempts before giving up
    retry_if_exception_type=(Exception,),     # Specific exceptions to catch
    wait_exponential_jitter=True,             # Add random jitter to retry delays
    exponential_jitter_params={               # Exponential backoff tuning
        "initial": 1.0,  # First wait duration in seconds
        "max": 10.0,     # Ceiling cap on delay between retries
        "exp_base": 2,   # Multiplier base
        "jitter": 1      # Jitter factor
    }
)
```

---
### (B) Combine with\_retry() and with\_fallbacks()

```python
primary_model = ChatOpenAI(model="gpt-4o").with_retry(stop_after_attempt=3)
backup_model = ChatOpenAI(model="gpt-4o-mini").with_retry(stop_after_attempt=2)

# If primary fails 3 times, failover to backup
production_llm = primary_model.with_fallbacks([backup_model])

response = production_llm.invoke("Summarize this document...")
```

---
### (C) `with_retry` 與 `with_fallbacks` 的**順序有語意差異**

兩者都是 `RunnableBinding`，套用順序決定誰包住誰：

```python
robust = (
    reranker_chain
    .with_retry(stop_after_attempt=3, wait_exponential_jitter=True)
    .with_fallbacks([passthrough_ranking])     # 重試耗盡才 fallback
)
```

| 寫法 | 語意 |
|---|---|
| `a.with_retry().with_fallbacks([b])` | a 重試 3 次全失敗 → 才跑 b ✅ 通常是想要的 |
| `a.with_fallbacks([b]).with_retry()` | `(a + b)` 當成一組整體重試 ⚠️ b 也會被重複呼叫 |

記法：**後套用的在外層**。想讓 fallback 是「最後手段」，就把 `with_fallbacks()` 寫在最後。

> `.with_retry()` 產生的型別是 `RunnableRetry`，`.with_fallbacks()` 是 `RunnableWithFallbacks`；兩者都屬於 Runnable 家族的修飾方法，總覽見 [core-runnables/12-runnable-binding.md](../core-runnables/12-runnable-binding.md)。
