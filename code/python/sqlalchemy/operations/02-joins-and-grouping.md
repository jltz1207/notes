---
title: SQLAlchemy join 與 grouping
aliases: [join, GROUP BY, HAVING]
tags: [python, sqlalchemy, query]
created: 2026-08-03
related: ["[[04-flush-vs-commit]]"]
---

## JOIN（inner join）

- 有定義 relationship → 用預設寫法
- 沒有 relationship → 自己寫 join 條件

**自己寫 join 條件**

- 只要 User object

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

- User、Post、Department object 都要

```python
stmt = (
    select(User, Post, Department)
    .join(Post, User.id == Post.user_id)
    .join(Department, User.dept_id == Department.id)
    .where(Post.title.contains("FastAPI"))
)

results = db.execute(stmt).all()
```

- 存取方式：results[0].user.username

**回傳的 object（一個 list 的 row）**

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

| Function | SQLAlchemy 語法 | 用途 |
| :---- | :---- | :---- |
| Count | `func.count(Model.id)` | row / 項目的總數 |
| Sum | `func.sum(Model.price)` | 數字欄位的總和 |
| Average | `func.avg(Model.age)` | 平均值 |
| Min/Max | `func.min()`, `func.max()` | 最小值或最大值 |

---
### Grouping + Count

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
