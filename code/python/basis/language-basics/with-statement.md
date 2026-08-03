# "with" statement

## “with”

- often with **file handling** or **database sessions**  
- ensures that "Resources" (like a database connection) are **closed properly**

```python
# Manual session management
with SessionLocal() as db:
    user = db.get(User, 1)
    # Database connection closes automatically after this block!
```
