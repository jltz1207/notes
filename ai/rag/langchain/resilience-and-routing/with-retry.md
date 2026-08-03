# with\_retry

The `.with_retry()` method is an LCEL (LangChain Expression Language) utility that wraps any `Runnable`—including `BaseChatModel` instances—in a resilience wrapper (`RunnableRetry`) 

![][image67]

---

## Best Practice

- **Scope retries tightly:** Keep retry logic attached directly to the LLM node (model.with\_retry()) rather than wrapping an entire multi-step chain. If a downstream step fails after an LLM call succeeds, wrapping the entire chain forces unnecessary duplicate LLM calls.  
    
- **Context Window Caution:** Do **not** rely on .with\_retry() alone for context length errors (e.g., BadRequestError: context\_length\_exceeded). Retrying the exact same oversized prompt payload will simply fail again every time. Use .with\_fallbacks() or dynamic prompt trimming for context size issues.


## ---

Particle Examples

### (A) Selective Retries for Specific Errors

- retry on network errors, 5xx errors (No Bad request)

![][image68]

### (B) Combine with\_retry() and with\_fallbacks()

![][image69]

[image67]: ../images/image67.png
[image68]: ../images/image68.png
[image69]: ../images/image69.png
