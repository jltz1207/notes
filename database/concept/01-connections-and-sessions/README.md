# Connections and Sessions — Index

> How an app talks to PostgreSQL: connections, database sessions, transactions, pooling, and the SQLAlchemy `Session`. Files are numbered in dependency order: read 01 → 07. Demos in 01–05 were run against PostgreSQL 16.2 on 2026-09-18; 06 was not run against PostgreSQL (its `asyncio.gather` demo uses SQLite, 2026-11-06); 07 and 01 <u>Section 6</u> were written on 2026-11-06 from source code and docs, not measured.

- [01-connection-and-session.md](01-connection-and-session.md) — Connection = database session = backend process (1:1:1 in PostgreSQL), session state, how a connection is established; the original "Isolation Rule" and "Process Manager" notes checked against PostgreSQL (no undo log)
- [02-transactions-and-autocommit.md](02-transactions-and-autocommit.md) — `BEGIN`/`COMMIT`/`ROLLBACK`, autocommit as a driver behavior, savepoints, `idle in transaction`, `CREATE INDEX CONCURRENTLY` and LangGraph `PostgresSaver.setup()`
- [03-connection-pooling.md](03-connection-pooling.md) — Why pool, why not share one connection, session state leaking between borrowers, pool parameters, exhaustion and dead connections, closing the pool
- [04-sqlalchemy-session.md](04-sqlalchemy-session.md) — SQLAlchemy `Session` vs database session, lazy checkout, `with Session()` does not commit, `Session.begin()`, FastAPI `get_db()`
- [05-request-lifecycle.md](05-request-lifecycle.md) — End-to-end "place order" request: what starts and ends per request vs per app, with the actual SQL seen by the server
- [06-async-engine-and-pool.md](06-async-engine-and-pool.md) — Sync vs async under load, why async does not raise the pool limit, `create_async_engine` / `async_sessionmaker` setup, why `asyncio.gather` on one `AsyncSession` fails
- [07-sharing-db-with-langgraph.md](07-sharing-db-with-langgraph.md) — SQLAlchemy and LangGraph `PostgresSaver` in one database: separate pools (recommended) with the connection-count math, and why `PostgresSaver(engine.raw_connection())` fails

---
## Related notes elsewhere

- [../02-concurrency/](../02-concurrency/01-mvcc-and-snapshots.md) — What concurrent sessions see (MVCC, isolation levels) and when they block each other (row locks)
- [../../postgre/README.md](../../postgre/README.md) — PostgreSQL practical notes: connection URL, psql, drivers, enum types, stale singleton connection
- [../../../code/python/sqlalchemy/setup/setup-and-session.md](../../../code/python/sqlalchemy/setup/setup-and-session.md) — SQLAlchemy setup
- [../../../ai/agent/04-persistence/01-checkpointer-and-thread-id.md](../../../ai/agent/04-persistence/01-checkpointer-and-thread-id.md) — LangGraph Postgres checkpointer
