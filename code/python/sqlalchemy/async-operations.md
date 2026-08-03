# await operations

## Select (and Joins) 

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

\- \- \- \- \- \- \- \- \-

## Insert

You can insert data either by executing an explicit `insert()` statement or by adding an object to the session.

* *Note:* If you use `session.add()`, it is a synchronous operation. You don't `await` it until you force it to write to the database using `await session.flush()`.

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

\- \- \- \- \- \- \- \- \-

## Update

Like inserts, bulk updates use `execute()`, while individual object updates are tracked by the session and sent during a flush.

### Method A)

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

### Method B)

```python
from sqlalchemy import update

# Bulk Update statement (Awaited)
stmt = update(User).where(User.role == "User").values(role="Standard User")
await session.execute(stmt)
```

\- \- \- \- \- \- \- \- \-

## Delete

| synchronous
```python
# 1. Fetch the object first
user = session.get(User, 1)

# 2. Mark it for deletion (In-memory only, NO AWAIT)
session.delete(user)

# 3. Fired to the database network here (Awaited)
session.commit()
```
 asynchronous
```python
from sqlalchemy import delete

# Bulk Delete statement (Awaited)
stmt = delete(User).where(User.id == 5)
await session.execute(stmt)
```
  |
| :---- |

\- \- \- \- \- \- \- \- \-

## Commit

Committing finalizes the transaction, writes all pending changes to the database, and closes the transaction block. This involves network round-trips and must be awaited.

