---
title: Unpacking（* 與 **）
aliases: [unpacking, star operator]
tags: [python, syntax]
created: 2026-08-03
related: ["[[type-hinting]]", "[[with-statement]]"]
---

# unpacking（`*` 和 `**`）

## Unpacking

### `**`

- 把 dictionary 展開成 Python object 的參數

| Dictionary | 變成 | Class 的參數 |
| :---- | :---- | :---- |
| `"username": "jason"` | → | `username="jason"` |
| `"email": "j@test.com"` | → | `email="j@test.com"` |
| `"age": 25` | → | `age=25` |

**例子**

```python
user_dict = {"username": "jason", "email": "j@test.com", "age": 25}

# Instead of: User(username=user_dict["username"],
email=user_dict["email"]...)
# Use the double star to unpack the whole dictionary:
new_user = User(**user_dict)
```

---

`*`

- 依位置展開（positional unpacking）
- **把 list / tuple 展開成參數**
- 依**順序**（index）對應

```python
point = [10, 20, 30]

def set_coordinates(x, y, z):
    print(f"X: {x}, Y: {y}, Z: {z}")

# The manual way:
set_coordinates(point[0], point[1], point[2])

# The unpacking way:
set_coordinates(*point)
```

```python
results = ["Success", "200 OK", "User1", "User2", "User3"]

status, message, *data = results

print(status)  # "Success"
print(message) # "200 OK"
print(data)    # ["User1", "User2", "User3"] -> It put the rest in a new list!
```

```python
admins = ["Alice", "Bob"]
users = ["Jason", "Marie"]

# Combine them into one list
all_staff = [*admins, *users, "Guest"]

# Result: ["Alice", "Bob", "Jason", "Marie", "Guest"]
```

---
# `*`

---
# `*`

- 意思是 **「這個位置之後的參數，都必須用 keyword argument 傳入」**
- 強制使用 keyword-only argument

---
## 例子

- 強制 keyword-only

```python
def setup_retriever(kb_id, *, limit):
    print(f"ID: {kb_id}, Limit: {limit}")

# This works fine (kb_id is positional, limit is explicitly named):
setup_retriever("finance_db", limit=5)

# This will CRASH with a TypeError:
setup_retriever("finance_db", 5)
```
