---
title: SQLAlchemy ORM 與 Core
aliases: [SQLAlchemy ORM, SQLAlchemy Core]
tags: [python, sqlalchemy, orm]
created: 2026-08-03
related: ["[[03-base]]", "[[02-version-1-vs-2]]"]
---

# SQLAlchemy ORM

---
# ORM vs CORE

## SQLAlchemy（ORM / Core）

**2. SQLAlchemy 的兩層**

SQLAlchemy 其實是「兩個 library 合成一個」，所以比 EF Core 更有彈性：

1. **Core（SQL 引擎）**：處理 connection pool、dialect（Postgres、MySQL、SQL Server）和 raw SQL 的執行。類似 **Dapper**。
2. **ORM（entity mapper）**：建在 Core 上面。把 Python class 對應到 table，複雜的 join 可以當成 object 的 property 使用。

---
### ORM vs Core

| 項目 | ORM（用 entity） | Core（用 SQL） |
| :---- | :---- | :---- |
| 資料格式 | Python class / object | Row / dictionary / tuple |
| 適合 | 業務邏輯、複雜的關聯 | 大量資料、報表、效能 |
| 開發速度 | 高（寫起來很快） | 中（需要更多 SQL 知識） |
| 執行速度 | 較慢（要做 object mapping） | 非常快（最接近 raw SQL） |

- **Core** ~ Dapper
- **ORM** ~ Entity Framework

2026 年，香港大多數 AI engineering 團隊遵循這個 80/20 規則（未查證）：

**用 ORM（80% 的時間）**

- **用於**：CRUD 操作（Create、Read、Update、Delete）。
- **為什麼**：它自動處理關聯（join）。一個 `User` 有很多 `ChatHistories` 時，寫 `user.history` 就好，SQLAlchemy 會處理。
- **對照 C#**：就是平常的 `_context.Users.Add(user)`。

**用 Core（20% 的時間）**

- **用於**：高效能的 AI 工作。
  - *例子*：剛把 500 頁的 PDF 解析成 5,000 個 chunk。逐個 insert 5,000 個 ORM object 很慢，用 **Core bulk insert** 快 10x。
  - *例子*：複雜的 vector similarity search，SQL 非常專門。
- **對照 C#**：相當於改用 **Dapper** 或 `context.Database.ExecuteSqlRaw()`。
