---
title: SQLAlchemy CRUD 操作
aliases: [CRUD, scalars]
tags: [python, sqlalchemy, crud]
created: 2026-08-03
related: ["[[03-async-operations]]", "[[04-flush-vs-commit]]"]
---

# Operations

## Operation (SQLAlchemy)

- db 是 DBSession

---
### 1. Insert

```python
# 1. Instantiate the model
new_user = User(username="jason_codes", email="jason@example.com", full_name="Jason")

# 2. Add it to the pending session
db.add(new_user)

# 3. Save it to the disk
db.commit()

# 4. Refresh to get the ID created by the database
db.refresh(new_user)
```

---
### 2. Read (Select)

**取全部的 row**

```python
from sqlalchemy import select

# Returns a list of User objects
users = db.execute(select(User)).scalars().all()
```

**用 primary key（ID）取一筆**

```python
# This is a high-speed shortcut
user = db.get(User, 1)
```

**過濾（where）**

```python
# Get one specific user by email
statement = select(User).where(User.email == "jason@example.com")
user = db.execute(statement).scalar_one_or_none()

# Multiple conditions (AND)
statement = select(User).where(User.is_active == True, User.age >= 18)
```

#### scalars()

- 負責「拆開」結果，告訴 SQLAlchemy：「我不要一個 list 的 row 包著 object，我只要 object 本身。」

* 沒有用 scalars（用於複雜的 query）

```python
stmt = select(User)
result = db.execute(stmt).all()

# result looks like this:
# [(<User object at 0x1>,), (<User object at 0x2>,)]
```

- 每一項是一個 **Row**，裡面有一個 **User**。這樣很麻煩，要拿 username 得寫 `result[0][0].username`

* 用了 scalars

```python
stmt = select(User)
users = db.execute(stmt).scalars().all()

# users looks like this:
# [<User object at 0x1>, <User object at 0x2>]
```

- 乾淨的 Python object list，可以直接寫 users[0].username

**常用的 pattern**

| Code | 用途 |
| :---- | :---- |
| `.scalars().all()` | 取得 object 的 **list**（例如所有 User） |
| `.scalar()` | 只取**一個**值（例如數量或單一 ID） |
| `.scalars().first()` | 取 list 的**第一個** object（或 `None`） |
| `.scalar_one_or_none()` | 安全地取一個 object（超過一個就拋出錯誤） |

---
### 3. Update

```python
# 1. Find the user
user = db.get(User, 1)

if user:
    # 2. Update the attribute
    user.full_name = "Jason Updated"

    # 3. Commit the change
    db.commit()
```

---
### 4. Delete

```python
user = db.get(User, 1)
if user:
    db.delete(user)
    db.commit()
```

---
### 常用的 modifier

| 操作 | 語法範例 |
| :---- | :---- |
| 排序 | `select(User).order_by(User.username.desc())` |
| 限制筆數（分頁） | `select(User).limit(10)` |
| Offset（跳過） | `select(User).offset(20)` |
| 搜尋（LIKE） | `select(User).where(User.username.contains("jason"))` |
| 計數 | `from sqlalchemy import func;`<br>`db.execute(select(func.count(User.id))).scalar()` |
