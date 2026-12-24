---
title: 共用的 Circuit Breaker class
aliases: [circuit breaker, 熔斷器]
tags: [rag, langchain, resilience]
created: 2026-08-03
related: ["[[04-callbacks]]", "[[02-with-fallbacks]]"]
---

# 共用的 Circuit Breaker class

---
# 共用的 Circuit Breaker class

## 問題

LangChain 的 `.with_fallbacks()` 預設是 **stateless**。每次有新的 request 進到 FastAPI server，或 LangGraph 跑新的一輪，都是從頭執行：
1. 先試主要 model（`GEMINI`），不記得它一分鐘前才失敗過。
2. 碰到錯誤。
3. *這時*才切換到 fallback model（`DEEPSEEK`）。

---
## 解法：共用的 Circuit Breaker class

在 `factory.py` 直接寫一個 in-memory 的 `CircuitBreaker`。發生嚴重的 exception 時，它把主要 provider 標記為「故障」一段時間（例如 5 分鐘）。

```python
import datetime
from typing import Optional, List
from langchain_core.language_models.chat_models import BaseChatModel

class LLMCircuitBreaker:
    """Tracks whether an LLM provider is down to prevent blind retries."""
    def __init__(self, cooldown_minutes: int = 5):
        self.cooldown_minutes = cooldown_minutes
        self.is_broken = False
        self.broken_until: Optional[datetime.datetime] = None

    def trip(self):
        """Trips the circuit breaker, routing traffic away from primary."""
        self.is_broken = True
        self.broken_until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=self.cooldown_minutes)

    def is_available(self) -> bool:
        """Checks if the primary provider can be tried."""
        if not self.is_broken:
            return True

        # Check if the cooldown time has elapsed
        if datetime.datetime.now(datetime.timezone.utc) > self.broken_until:
            self.is_broken = False  # Reset the circuit breaker
            return True

        return False

# Initialize a single, global circuit breaker instance for Gemini
gemini_breaker = LLMCircuitBreaker(cooldown_minutes=5)
```

```python
class LLMFactory:

    @classmethod
    def get_model(cls, tools: list = None) -> BaseChatModel:
        # 1. Build the fallback model first so it's ready
        fallback_model = cls.create_model(
            settings.FALLBACK_LLM_PROVIDER_TYPE,
            settings.FALLBACK_LLM_MODEL_NAME,
            settings.FALLBACK_LLM_API_KEY
        )
        if tools:
            fallback_model = fallback_model.bind_tools(tools)

        # 2. Check if Gemini is currently resting due to errors
        if not gemini_breaker.is_available():
            # SKIP PRIMARY: Route traffic directly to your backup model instantly
            return fallback_model

        # 3. If Gemini is available, build it normally
        primary_model = cls.create_model(
            settings.LLM_PROVIDER_TYPE,
            settings.LLM_MODEL_NAME,
            settings.LLM_API_KEY
        )
        if tools:
            primary_model = primary_model.bind_tools(tools)

        # 4. Attach a listener to trip the breaker if Gemini throws an error during
        def on_primary_error(exception: Exception):
            # Trip the circuit if Gemini returns a 429 or 503 error
            print(f"[CIRCUIT BREAKER] Primary LLM failed with: {exception}. Tripping breaker.")
            gemini_breaker.trip()

        # Wrap primary with the fallback and attach the error hook
        resilient_model = primary_model.with_fallbacks(
            [fallback_model]
        ).with_listeners(on_error=on_primary_error)

        return resilient_model
```

`with_listeners`：
- 把 lifecycle listener 綁到一個 Runnable，回傳新的 Runnable。
- Run object 包含這次執行的資訊：id、type、input、output、error、start_time、end_time，以及加在上面的 tags 或 metadata。

```python
with_listeners(
  self,
  *,
  on_start: Callable[[Run], None] | Callable[[Run, RunnableConfig], None] | None = None,
  on_end: Callable[[Run], None] | Callable[[Run, RunnableConfig], None] | None = None,
  on_error: Callable[[Run], None] | Callable[[Run, RunnableConfig], None] | None = None
) -> RunnableEach[Input, Output]
```
