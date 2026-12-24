# Dependency Injection (DI)

## Three Ways to Use Objects from Other Files

### Method A: Simple Import

- use a standard Python **`import`**. You don't need `Depends` for this.

```python
# app/api/users.py
from app.schemas.user import UserCreate  # Standard Import

@router.post("/")
def create(payload: UserCreate): # Use it directly as a type hint
    return payload
```

---
### Method B: Dependency Injection

- use **`Depends`** when the object needs to "do something" or "setup something" before the route starts.  
- **Use for:** Database sessions, Auth checks, fetching a "Current User" from a database.  
- **C\# Equivalent:** Constructor Injection in a Controller.

---
### Method C: Global Singletons

- **Use for:** Shared clients like an OpenAI client or a Redis cache that doesn't change per request

```python
# app/core/ai_client.py
client = OpenAI(api_key="...")

# app/api/ai.py
from app.core.ai_client import client # Use the same instance everywhere
```

---
### Method D: Static class
