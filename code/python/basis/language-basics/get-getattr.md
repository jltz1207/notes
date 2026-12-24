---
title: dict.get() 與 getattr()
aliases: [getattr, dict.get]
tags: [python, syntax]
created: 2026-08-04
related: ["[[exceptions]]", "[[lambda]]"]
---

### 1. Dictionaries: `dict.get()`

Accesses a key in a dictionary. If the key doesn't exist, it returns `None` (or a custom default) instead of raising a `KeyError`.

```python
user_data = {"name": "Alice", "role": "Admin"}

# Standard access (Risky if key might be missing)
# print(user_data["age"])  # 💥 Raises KeyError!

# Safe access with .get()
age = user_data.get("age")  # Returns None
status = user_data.get("status", "active")  # Returns default "active"

```

---
### 2. Objects: `getattr()`

Accesses an attribute on a class instance or object. If the attribute doesn't exist, it returns a default value instead of raising an `AttributeError`.

```python
class User:

    def __init__(self, name):
        self.name = name


user = User("Bob")

# Standard access (Risky if attribute might be missing)
# print(user.role)  # 💥 Raises AttributeError!

# Safe access with getattr()
role = getattr(user, "role", "Guest")  # Returns default "Guest"

```