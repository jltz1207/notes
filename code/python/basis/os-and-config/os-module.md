# os & .env

## os

- interface between python code and the physical server

---
## what os can do?

1. Navigation (the current working directory)  
2. Path Manipulation  
3. File system Action (mkdir)  
4. Environment Management

---
## Environment Management

### os.environ

- A dictionary of system setting  
- A mapping of all environment variables  
- stored in RAM

**set and get**  
```python
import os, getpass

def _set_env(var: str):
    if not os.environ.get(var):
        os.environ[var] = getpass.getpass(f"{var}: ")

_set_env("GOOGLE_API_KEY")
```

---
### os.getenv

- a shortcut for looking up a secret or setting without risking a crash.  
- similar to what **os.environ** did

**1. The Syntax**

```python
import os

# Syntax: os.getenv(key, default=None)
api_key = os.getenv("GOOGLE_API_KEY", "missing_key")
```

- `key`: The name of the environment variable you're looking for (e.g., `PORT`, `DB_URL`).
- `default`: (Optional) What to return if the key isn't found. If you leave this out, it returns `None`.

---
### Difference (os.getenv() vs os.environ\[\])

| Syntax | Behavior | Use Case |
| :---- | :---- | :---- |
| `os.environ["KEY"]` | **Crashes** (Raises `KeyError`) | Use for **Required** items (e.g., DB Password). |
| `os.getenv("KEY")` | **Returns** `None` (No crash) | Use for **Optional** items (e.g., Log Level). |

---

