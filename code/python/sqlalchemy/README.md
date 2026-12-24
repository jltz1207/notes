# SQLAlchemy Notes — Index

> Split from a single `SQLAlchemy & Alembic.md` export into per-topic files. Images that were inline base64 now live as real files in an `images/` folder next to the note. Alembic-specific notes live in [../alembic/](../alembic/).

**fundamentals/**
- [orm-vs-core.md](fundamentals/orm-vs-core.md) — ORM vs Core, Dapper/Entity-Framework comparison
- [version-1-vs-2.md](fundamentals/version-1-vs-2.md) — SQLAlchemy 1.0 vs 2.0, `Session` as statement runner
- [base.md](fundamentals/base.md) — Declarative `Base` class, `Base.metadata`

**setup/**
- [setup-and-session.md](setup/setup-and-session.md) — `DBSession`, connection pool, open/run/close, `create_all`

**models/**
- [column-vs-mapped-column.md](models/column-vs-mapped-column.md) — `Column` (legacy) vs `mapped_column` (2.0)
- [enum.md](models/enum.md) — Python `Enum` mapped to native PostgreSQL enum type
- [uuid-vs-str.md](models/uuid-vs-str.md) — Native UUID column type vs `String`
- [default-vs-server-default.md](models/default-vs-server-default.md) — `default` vs `server_default`, hybrid approach

**operations/**
- [crud-operations.md](operations/crud-operations.md) — Insert, Select/`scalars()`, Update, Delete
- [joins-and-grouping.md](operations/joins-and-grouping.md) — Manual join syntax, `GROUP BY`, `HAVING`
- [async-operations.md](operations/async-operations.md) — Async select/insert/update/delete/commit
- [flush-vs-commit.md](operations/flush-vs-commit.md) — `flush()` vs `commit()`

**remark/**
- [await-precedence.md](remark/await-precedence.md) — `await` precedence: why `await db.execute(stmt).scalars().all()` fails
