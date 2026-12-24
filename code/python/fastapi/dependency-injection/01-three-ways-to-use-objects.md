---
title: 使用共用 object 的三種方式
aliases: [global singleton, static class, import vs Depends]
tags: [python, fastapi, dependency-injection]
created: 2026-08-03
related: ["[[03-simple-example]]"]
---

# Dependency Injection (DI)

## Three Ways to Use Objects from Other Files

### 方法 A：直接 import

- 用標準的 Python **`import`**，不需要 `Depends`。

```python
# app/api/users.py
from app.schemas.user import UserCreate  # Standard Import

@router.post("/")
def create(payload: UserCreate): # Use it directly as a type hint
    return payload
```

---
### 方法 B：Dependency injection

- Object 需要在 route 開始之前「做某件事」或「準備某些東西」時，用 **`Depends`**。
- **用於**：database session、auth 檢查、從 database 取得目前的 user。
- **對應的 C#**：controller 的 constructor injection。

---
### 方法 C：全域 singleton

- **用於**：不會隨 request 改變的共用 client，例如 OpenAI client 或 Redis cache。

```python
# app/core/ai_client.py
client = OpenAI(api_key="...")

# app/api/ai.py
from app.core.ai_client import client # Use the same instance everywhere
```

---
### 方法 D：Static class
