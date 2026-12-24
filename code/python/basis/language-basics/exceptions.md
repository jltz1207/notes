---
title: try 與 except
aliases: [try except, exception handling]
tags: [python, syntax, exception]
created: 2026-08-28
related: ["[[collections-and-builtins]]", "[[get-getattr]]"]
---

# try & except

- know the exact error message  
```python
except Exception as e:
    raise HTTPException(status_code=500, detail=f"Server Error: {e}")
```
