# SQLAlchemy ORM

---
# ORM vs CORE

## SQLAlchemy (ORM/Core)

**2. The Two Layers of SQLAlchemy**

SQLAlchemy is actually "two libraries in one," which gives it more flexibility than EF Core:

1. **The Core (The "SQL Engine")**: Handles connection pooling, dialects (Postgres, MySQL, SQL Server), and raw SQL execution. It's similar to **Dapper**.
2. **The ORM (The "Entity Mapper")**: Sits on top of the Core. It allows you to map Python classes to tables and handle complex joins as object properties.

---
### ORM vs Core

| Feature | ORM (The "Entity" way) | Core (The "SQL" way) |
| :---- | :---- | :---- |
| Data Format | Python Classes / Objects | Rows / Dictionaries / Tuples |
| Best For | Business logic, complex relationships. | Bulk data, reporting, performance. |
| Development Speed | High (Very fast to write). | Medium (Requires more SQL knowledge). |
| Execution Speed | Slower (due to object mapping). | Extremely Fast (closest to raw SQL). |

- **Core**\~ Dapper  
- **ORM**\~ Entity framework

In 2026, most AI Engineering teams in Hong Kong follow this 80/20 rule:

**Use the ORM (80% of the time)**

- **Use for:** CRUD operations (Create, Read, Update, Delete).
- **Why:** It handles relationships (Joins) automatically. If a `User` has many `ChatHistories`, you just type `user.history` and SQLAlchemy does the work.
- **C# Mental Model:** This is your standard `_context.Users.Add(user)`.

**Use the Core (20% of the time)**

- **Use for:** High-performance AI tasks.
  - *Example:* You just parsed a 500-page PDF into 5,000 "chunks." Inserting 5,000 individual ORM objects is slow. Using a **Core Bulk Insert** is 10x faster.
  - *Example:* Complex Vector Similarity searches where the SQL is highly specialized.
- **C# Mental Model:** This is when you drop down to **Dapper** or `context.Database.ExecuteSqlRaw()`.

