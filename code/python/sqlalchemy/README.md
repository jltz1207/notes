# SQLAlchemy Notes — Index

> Split from a single `SQLAlchemy & Alembic.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/). Alembic-specific notes live in [../alembic/](../alembic/).

- [orm-vs-core.md](orm-vs-core.md) — ORM vs Core, Dapper/Entity-Framework comparison
- [version-1-vs-2.md](version-1-vs-2.md) — SQLAlchemy 1.0 vs 2.0, `Session` as statement runner
- [base.md](base.md) — Declarative `Base` class, `Base.metadata`
- [setup-and-session.md](setup-and-session.md) — `DBSession`, connection pool, open/run/close, `create_all`
- [column-vs-mapped-column.md](column-vs-mapped-column.md) — `Column` (legacy) vs `mapped_column` (2.0)
- [crud-operations.md](crud-operations.md) — Insert, Select/`scalars()`, Update, Delete
- [joins-and-grouping.md](joins-and-grouping.md) — Manual join syntax, `GROUP BY`, `HAVING`
- [enum.md](enum.md) — Python `Enum` mapped to native PostgreSQL enum type
- [async-operations.md](async-operations.md) — Async select/insert/update/delete/commit
- [flush-vs-commit.md](flush-vs-commit.md) — `flush()` vs `commit()`
- [uuid-vs-str.md](uuid-vs-str.md) — Native UUID column type vs `String`
- [default-vs-server-default.md](default-vs-server-default.md) — `default` vs `server_default`, hybrid approach
