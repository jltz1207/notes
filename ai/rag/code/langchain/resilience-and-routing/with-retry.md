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


## ---

Particle Examples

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

### (B) Combine with\_retry() and with\_fallbacks()

```python
primary_model = ChatOpenAI(model="gpt-4o").with_retry(stop_after_attempt=3)
backup_model = ChatOpenAI(model="gpt-4o-mini").with_retry(stop_after_attempt=2)

# If primary fails 3 times, failover to backup
production_llm = primary_model.with_fallbacks([backup_model])

response = production_llm.invoke("Summarize this document...")
```
