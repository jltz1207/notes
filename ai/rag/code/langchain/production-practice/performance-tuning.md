# Practice

---
# llm (improve performance)

## Set Timeout, retries

### Flow

```
[ Your App ] ─( 1. Primary Model Call )──→ [ API Server ]
      ▲                                            |
      |                                    (Takes too long / 429 Error)
      |                                            ▼
      ├─( 2. Retry Max X Times )◄────────────────────
      |                                            ▼ (All Retries Fail)
      └──────────────────────────────( 3. Trigger Fallback Model )
```

---
### Code

```python
    elif provider_type_upper == "DEEPSEEK":
        return ChatDeepSeek(
            model=model_name,
            api_key=api_key,
            timeout=timeout,
            max_retries=max_retries,
        )
    elif provider_type_upper == "OLLAMA":
        return ChatOllama(
            model=model_name,          # e.g., "llama3.1"
            temperature=0.0,           # Set to 0 for strict grading/routing tasks
            client_kwargs={"timeout": timeout} if timeout else {},
            # base_url="http://localhost:11434"  -> Default, usually omitted
        )
    raise ValueError(f"Unsupported LLM_PROVIDER_TYPE: {settings.LLM_PROVIDER_TYPE!r}")
```

---

## Cache LLM Model 

- instead of create in every time

---
### Wrong Example

- init model again in every calls

```python
class LLMFactory():
    @staticmethod
    def get_model() -> BaseChatModel:
        if settings.LLM_PROVIDER_TYPE == "GEMINI":
            return ChatGoogleGenerativeAI(
                model=settings.LLM_MODEL_NAME,
                api_key=settings.LLM_API_KEY
            )
        elif settings.LLM_PROVIDER_TYPE == "OPENAI":
            return ChatOpenAI(
                model=settings.LLM_MODEL_NAME,
                api_key=settings.LLM_API_KEY
            )
        raise ValueError(f"Unsupported LLM_PROVIDER_TYPE: {settings.LLM_PROVIDER_TYPE!r}")
```

---
# batch

\- executes tasks **concurrently** 

---

### **Sync `batch` vs. Async `abatch`**

* **`batch()` (Synchronous):** Uses a thread pool (`ThreadPoolExecutor`) behind the scenes to run items concurrently.

When you call `batch()`:

- LangChain spins up a `ThreadPoolExecutor` and assigns each of the 30 tasks to a separate worker thread.
- Those 30 worker threads fire off their requests **in parallel**.
- During this time, those 30 threads are individual blocking I/O calls waiting on network responses.

* **`abatch()` (Asynchronous):** Uses non-blocking `asyncio` coroutines, making it significantly lighter on memory and system resources when handling high-volume I/O-bound tasks like calling LLM APIs.

```
Thread Timeline (Single Event Loop Thread)
--------------------------------------------------------------
[Task 1: Send Request] → [Yield Control]
      |
      ├─→ [Task 2: Send Request] → [Yield Control]
      |        |
      |        ├─→ ... [Tasks 3-30: Send Requests] → [Yield Control]
      |        |                                              |
      |        |                                              ▼
      |        |                                     (Event loop polls OS)
      |        |                                     "Who has data ready?"
      |        |                                              |
      |        ▼                                              ▼
      |   [Task 2 Response Arrives: Parse Data]     [Task 1 Response Arrives: Parse Data]
--------------------------------------------------------------
```

---

## Code

```python
# Await abatch on the event loop
results = await chain.abatch(
    items,                              # list of state
    config={"max_concurrency": 3}       # default: unlimited
)
```

---
