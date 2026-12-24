## JOIN (inner join)

- Relationship? Yes \=\> Default  
- Relationship? No \=\>"Manual" Join Syntax

**"Manual" Join Syntax**

- Only User object

```python
from sqlalchemy import select

# Manual Join: select(TableA).join(TableB, TableA.id == TableB.foreign_key)
stmt = (
    select(User)
    .join(Post, User.id == Post.user_id)  # You must provide the "ON" logic here
    .where(Post.title.contains("FastAPI"))
)

users = db.execute(stmt).scalars().all()
```

- Both User, Post, Department objects  
```python
stmt = (
    select(User, Post, Department)
    .join(Post, User.id == Post.user_id)
    .join(Department, User.dept_id == Department.id)
    .where(Post.title.contains("FastAPI"))
)

results = db.execute(stmt).all()
```

	access: results\[0\].user.username

**\*\*\*Returning object (list of rows)**  
```python
# results = [Row, Row, ...]
[
    (
        <User id=1, name="Jason">,
        <Post id=101, title="FastAPI Intro">,
        <Department id=5, name="Engineering">
    ),
    (
        <User id=1, name="Jason">,
        <Post id=102, title="SQLAlchemy 2.0">,
        <Department id=5, name="Engineering">
    ),
    (
        <User id=2, name="Marie">,
        <Post id=103, title="Python Tips">,
        <Department id=3, name="Marketing">
    )
]
```

---

## Grouping

| Function | SQLAlchemy Syntax | Purpose |
| :---- | :---- | :---- |
| Count | `func.count(Model.id)` | Total number of rows/items. |
| Sum | `func.sum(Model.price)` | The total addition of a numeric column. |
| Average | `func.avg(Model.age)` | The mean value. |
| Min/Max | `func.min()`, `func.max()` | The smallest or largest value. |

---
### Grouping \+ Count

```python
stmt = (
    select(Department.name, func.count(User.id).label("user_count"))
    .join(User)
    .group_by(Department.name)
)

results = db.execute(stmt).all()

for dept_name, count in results:
    print(f"{dept_name}: {count} users")
```

---
### having clause

```python
stmt = (
    select(Department.name, func.count(User.id))
    .join(User)
    .group_by(Department.name)
    .having(func.count(User.id) > 10)  # Filter the result of the count
)
```
