---
title: Depends 簡單例子
aliases: [Depends example]
tags: [python, fastapi, dependency-injection]
created: 2026-08-03
related: ["[[04-lifetime-scoped-vs-transient]]", "[[01-three-ways-to-use-objects]]"]
---

## Simple Example

**Step 1: Define the "Provider" function**

```python
from openai import OpenAI
from .config import get_settings

def get_ai_client():
    settings = get_settings()
    # Returns the initialized client
    return OpenAI(api_key=settings.openai_api_key.get_secret_value())
```

**Step 2: Inject into the Route**

```python
from fastapi import FastAPI, Depends

app = FastAPI()

@app.post("/ask-ai")
async def ask_question(
    prompt: str,
    ai_client: OpenAI = Depends(get_ai_client) # Injection happens here
):
    response = ai_client.chat.completions.create(...)
    return {"answer": response.choices[0].message.content}
```

- prompt (from request)  
- ai\_client (from di)

---
