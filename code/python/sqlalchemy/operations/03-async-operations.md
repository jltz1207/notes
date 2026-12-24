---
title: SQLAlchemy async 操作
aliases: [AsyncSession, SQLAlchemy async]
tags: [python, sqlalchemy, asyncio]
created: 2026-08-03
related: ["[[code/python/basis/concurrency/03-asyncio-core/01-overview]]", "[[01-crud-operations]]"]
---

# await operations

## Select（和 join）

```python
from sqlalchemy import select

# Simple SELECT
stmt = select(User).where(User.id == 1)
result = await session.execute(stmt)
user = result.scalar_one_or_none()

# SELECT with JOIN
stmt_join = select(User).join(User.addresses).where(Address.email == "me@me.com")
result_join = await session.execute(stmt_join)
user_with_address = result_join.scalars().all()
```

---
## Insert

有兩種方式：執行明確的 `insert()` statement，或把 object 加進 session。

* *注意*：`session.add()` 是同步操作，不用 `await`。要等到用 `await session.flush()` 強制寫入 database 時，才需要 `await`。

```python
from sqlalchemy import insert

# Method A: Executing an insert statement directly (Awaited)
stmt = insert(User).values(name="Alice", role="Admin")
await session.execute(stmt)

# Method B: ORM Unit of Work (Awaited at the flush/commit stage)
new_user = User(name="Bob", role="User")
session.add(new_user)  # No await here!
await session.flush()  # Awaited here to send it to the DB
```

---
## Update

和 insert 一樣：批次更新用 `execute()`；個別 object 的修改由 session 追蹤，在 flush 時送出。

---
### 方法 A)

```python
# 1. Retrieve the object. This hits the DB, so it MUST be awaited.
user = await session.get(User, 1)

if user:
    # 2. Modify attributes in Python memory (No database network call yet!)
    user.email = "new_email@domain.com"
    user.role = "Premium"

    # 3. Save changes. This flushes the dirty data to the DB and closes the transaction.
    await session.commit()
```

---
### 方法 B)

```python
from sqlalchemy import update

# Bulk Update statement (Awaited)
stmt = update(User).where(User.role == "User").values(role="Standard User")
await session.execute(stmt)
```

---
## Delete

同步（synchronous）：

```python
# 1. Fetch the object first
user = session.get(User, 1)

# 2. Mark it for deletion (In-memory only, NO AWAIT)
session.delete(user)

# 3. Fired to the database network here (Awaited)
session.commit()
```

非同步（asynchronous）：

```python
from sqlalchemy import delete

# Bulk Delete statement (Awaited)
stmt = delete(User).where(User.id == 5)
await session.execute(stmt)
```

---
## Commit

Commit 會完成 transaction：把所有等待中的變更寫入 database，並結束 transaction block。過程需要網路來回，所以一定要 await。
