# Operations

## Operation (SQLAlchemy)

- db is a DBSession

---
### 1\. Insert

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

### 2\. Read (Select)

**Get All Rows**

```python
from sqlalchemy import select

# Returns a list of User objects
users = db.execute(select(User)).scalars().all()
```

**Get One by Primary Key (ID)**

```python
# This is a high-speed shortcut
user = db.get(User, 1)
```

**Filtering (The "Where" Clause)**

```python
# Get one specific user by email
statement = select(User).where(User.email == "jason@example.com")
user = db.execute(statement).scalar_one_or_none()

# Multiple conditions (AND)
statement = select(User).where(User.is_active == True, User.age >= 18)
```

\- \- \- \- \- 

#### scalars()

- "unwrapper", it tells SQLAlchemy: "I don't want a list of rows containing objects; I just want the objects themselves."  
    
* Before scalars, (is used for complex query)  
```python
stmt = select(User)
result = db.execute(stmt).all()

# result looks like this:
# [(<User object at 0x1>,), (<User object at 0x2>,)]
```
- Each item is a **Row** containing one **User**. This is annoying because to get the username, you'd have to type `result[0][0].username`

* After scalars,  
```python
stmt = select(User)
users = db.execute(stmt).scalars().all()

# users looks like this:
# [<User object at 0x1>, <User object at 0x2>]
```
- a clean list of Python objects. You can immediately do users\[0\].username

**Common Patterns**  

| Code Chain | What it's for |
| :---- | :---- |
| `.scalars().all()` | Getting a **List** of objects (like all Users). |
| `.scalar()` | Getting exactly **one** value (like a count or a single ID). |
| `.scalars().first()` | Getting the **first** object in a list (or `None`). |
| `.scalar_one_or_none()` | Getting one object safely (error if more than one exists). |

---

### 3\. Update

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
### 4\. Delete

```python
user = db.get(User, 1)
if user:
    db.delete(user)
    db.commit()
```

---
### Common Modifier

| Operation | Syntax Example |
| :---- | :---- |
| Ordering | `select(User).order_by(User.username.desc())` |
| Limit (Pagination) | `select(User).limit(10)` |
| Offset (Skip) | `select(User).offset(20)` |
| Search (LIKE) | `select(User).where(User.username.contains("jason"))` |
| Count | `from sqlalchemy import func;`<br>`db.execute(select(func.count(User.id))).scalar()` |

---

