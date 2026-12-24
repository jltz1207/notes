---
title: Type Hinting
aliases: [type hint, annotation]
tags: [python, typing]
created: 2026-08-03
related: ["[[pass-by-object-reference]]", "[[unpacking]]"]
---

# Type Hinting

- introduced in **Python version 3.5**   
- allows developers to add optional annotations to specify the expected data types of variables, function arguments, and return values.  
- better code completion, error checking

```python
# The syntax is: variable_name: type = value
username: str = "jason_codes"
user_id: int = 101
is_active: bool = True

# For lists, use the modern bracket syntax
tags: list[str] = ["admin", "developer", "vip"]

# In a function (FastAPI style)
def get_status(age: int) -> str:
    if age > 18:
        return "Adult"
    return "Minor"
```
