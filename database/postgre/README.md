# PostgreSQL — Index

> Practical PostgreSQL notes: how to write the connection URL, how to poke at a database with psql, which Python driver to use, how to change enum types, and one production bug. Files are numbered in dependency order: read 00 → 05. Refactored on 2026-11-06 **without a PostgreSQL instance**: only offline checks (URL parsing via libpq, package source and signatures) were run; everything else is marked 未實測 in each note. Concepts (connection, session, transaction, pool) live in [../concept/01-connections-and-sessions/README.md](../concept/01-connections-and-sessions/README.md).

- [00-calling-async-drivers.md](00-calling-async-drivers.md) — Calling an async driver: coroutine without `await`, `asyncio.run()` in sync code vs inside a running loop (`RuntimeError`), sync drivers blocking the event loop
- [01-connection-url.md](01-connection-url.md) — URL anatomy, percent-encoding passwords (unencoded `@`/`#` silently mis-parse), which scheme SQLAlchemy vs psycopg/libpq accept, SQLAlchemy 2.1 defaulting `postgresql://` to psycopg, `sslmode` and the asyncpg `TypeError`
- [02-psql-and-pgadmin.md](02-psql-and-pgadmin.md) — `docker exec -it ... psql`, meta-commands (`\l` `\c` `\dt` `\d` `\dT+` `\x` `\timing`), post-migration check flow, `-c` / `-f` / `-At`, `ON_ERROR_STOP`, pgAdmin 4 (Docker host name, Register Server fields, Query Tool shortcuts, limits)
- [03-asyncpg-vs-psycopg.md](03-asyncpg-vs-psycopg.md) — Where the driver sits, psycopg 3 vs asyncpg (libpq, DB-API, `%s` vs `$1`, pools, statement cache and PgBouncer), SQLAlchemy extras, benchmark script (not yet run), decision flowchart
- [04-enum-types.md](04-enum-types.md) — SQLAlchemy `Enum` storing name vs value, listing enums and their values, `ADD VALUE` and transactions, `RENAME VALUE`, removing a value via the four-step type swap and its three failure cases, enum changes in Alembic migrations
- [05-stale-singleton-connection.md](05-stale-singleton-connection.md) — Why `AsyncPostgresSaver.from_conn_string()` in a lifespan fails after idle (`server closed the connection unexpectedly`), repro script, fix with `AsyncConnectionPool` (`check`, `max_idle`, required `kwargs`), retry and keepalive compared

- [progress.md](progress.md) — Refactor decisions, status and to-dos (e.g. running the 未實測 demos)

---

## Related notes elsewhere

- [../concept/01-connections-and-sessions/03-connection-pooling.md](../concept/01-connections-and-sessions/03-connection-pooling.md) — Pool parameters and dead connections (measured)
- [../concept/01-connections-and-sessions/06-async-engine-and-pool.md](../concept/01-connections-and-sessions/06-async-engine-and-pool.md) — Async engine and pool (moved here from `postgre/async/`)
- [../../code/python/sqlalchemy/models/enum.md](../../code/python/sqlalchemy/models/enum.md) — SQLAlchemy `Enum` column stores enum names
- [../../ai/agent/04-persistence/04-async-checkpointer.md](../../ai/agent/04-persistence/04-async-checkpointer.md) — Async LangGraph checkpointer
