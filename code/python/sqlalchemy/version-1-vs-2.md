# Version 1.0 vs 2.0

## Version 1.0 vs 2.0

| Feature | Legacy 1.0 Style (`db.query`) | Modern 2.0 Style (`db.execute`) |
| :---- | :---- | :---- |
| Get All | `db.query(User).all()` | `db.execute(select(User)).scalars().all()` |
| Get One | `db.query(User).filter_by(id=1).first()` | `db.execute(select(User).filter_by(id=1)).scalar_one_or_none()` |
| Filter | `db.query(User).filter(User.id > 10).all()` | `db.execute(select(User).where(User.id > 10)).scalars().all()` |

In 2.0, the `Session` acts more like a runner that executes "Statement" objects you build with `select`, `update`, or `delete`.

**3. Why did they change it?**

You might wonder: *"If `db.query(User).all()` is shorter, why move to the 2.0 style?"*

1. **Uniformity:** In 2.0, whether you are using the ORM (Objects) or Core (Raw SQL), the syntax is the same: `db.execute(statement)`.
2. **Async Support:** The 1.0 `Query` object is "lazy" and uses "implicit loading," which is a nightmare for asynchronous programming (`async`/`await`). The 2.0 "Statement" style is required for modern async FastAPI apps.
3. **Clarity:** In 1.0, it wasn't always clear when the database was actually being hit. In 2.0, the database is *only* hit when you call `db.execute()`.

| Feature | SQLAlchemy 1.0 (Legacy) | SQLAlchemy 2.0 (Modern) |
| :---- | :---- | :---- |
| Primary Tool | The `Query` object. | The `Select`/`Update`/`Delete` statements. |
| Coupling | High: The query is tied to the session immediately. | Low: You can build a `select` statement anywhere without a database connection. |
| Execution | The `Query` object executes itself (e.g., `.all()`). | The Session executes the statement (`db.execute(stmt)`). |
| Result Type | Returns Model objects directly. | Returns a `Result` row object (requires `.scalars()`). |
