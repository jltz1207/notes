# Connections and Sessions — Index

> How an app talks to PostgreSQL: connections, database sessions, transactions, pooling, and the SQLAlchemy `Session`. Files are numbered in dependency order: read 01 → 05. All demos were run against PostgreSQL 16.2 on 2026-09-18.

- [01-connection-and-session.md](01-connection-and-session.md) — Connection = database session = backend process (1:1:1 in PostgreSQL), session state, how a connection is established
- [02-transactions-and-autocommit.md](02-transactions-and-autocommit.md) — `BEGIN`/`COMMIT`/`ROLLBACK`, autocommit as a driver behavior, savepoints, `idle in transaction`, `CREATE INDEX CONCURRENTLY` and LangGraph `PostgresSaver.setup()`
- [03-connection-pooling.md](03-connection-pooling.md) — Why pool, why not share one connection, session state leaking between borrowers, pool parameters, exhaustion and dead connections, closing the pool
- [04-sqlalchemy-session.md](04-sqlalchemy-session.md) — SQLAlchemy `Session` vs database session, lazy checkout, `with Session()` does not commit, `Session.begin()`, FastAPI `get_db()`
- [05-request-lifecycle.md](05-request-lifecycle.md) — End-to-end "place order" request: what starts and ends per request vs per app, with the actual SQL seen by the server

## Related notes elsewhere

- [../../postgre/async/async-connection-pools.md](../../postgre/async/async-connection-pools.md) — Async engine and async connection pools
- [../../../code/python/sqlalchemy/setup/setup-and-session.md](../../../code/python/sqlalchemy/setup/setup-and-session.md) — SQLAlchemy setup
- [../../../ai/agent/04-persistence/01-checkpointer-and-thread-id.md](../../../ai/agent/04-persistence/01-checkpointer-and-thread-id.md) — LangGraph Postgres checkpointer
