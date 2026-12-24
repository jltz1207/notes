---
title: LangChain 效能調校
aliases: [performance tuning, LLM cache, model timeout, max_retries]
tags: [rag, langchain, performance, production]
created: 2026-08-03
related: ["[[timeout]]"]
---

# Practice

---
# llm（改善效能）

## 設定 timeout、retries

### 流程

```text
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
## Cache LLM model

- 不要每次都重新建立 model

---
### 錯誤範例

- 每次呼叫都重新初始化 model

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

- **並行**（concurrently）執行多個 task

---
### 同步 `batch` vs 非同步 `abatch`

**`batch()`（同步）**：背後用 thread pool（`ThreadPoolExecutor`）並行處理各個 item。

呼叫 `batch()` 時：
- LangChain 啟動一個 `ThreadPoolExecutor`，把 30 個 task 各分給一條 worker thread。
- 這 30 條 worker thread **平行**送出 request。
- 這段期間，30 條 thread 各自卡在 blocking I/O，等網路回應。

**`abatch()`（非同步）**：用 non-blocking 的 `asyncio` coroutine。
- 處理大量 I/O-bound 的 task（例如呼叫 LLM API）時，記憶體和系統資源的用量明顯較少。

```text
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
