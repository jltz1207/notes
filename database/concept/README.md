# Database Concepts — Index

> Database concepts that don't depend on one driver or library, using PostgreSQL as the reference. Folders are numbered in reading order. PostgreSQL-specific commands, drivers and troubleshooting live in [../postgre/](../postgre/README.md).

---
## [01-connections-and-sessions/](01-connections-and-sessions/README.md) — read 01 → 07

How an app talks to the database. Measured on PostgreSQL 16.2 (01–05); 06 measured on SQLite only; 07 not measured.

- [01-connection-and-session.md](01-connections-and-sessions/01-connection-and-session.md) — Connection = session = backend process, session state, the original "Process Manager" notes checked against PostgreSQL
- [02-transactions-and-autocommit.md](01-connections-and-sessions/02-transactions-and-autocommit.md) — Transaction blocks, autocommit as a driver behavior, `CREATE INDEX CONCURRENTLY`
- [03-connection-pooling.md](01-connections-and-sessions/03-connection-pooling.md) — Why pool, leaking session state, pool parameters and failure modes
- [04-sqlalchemy-session.md](01-connections-and-sessions/04-sqlalchemy-session.md) — SQLAlchemy `Session` ≠ database session, commit patterns, FastAPI `get_db()`
- [05-request-lifecycle.md](01-connections-and-sessions/05-request-lifecycle.md) — One "place order" request end to end, with the SQL the server saw
- [06-async-engine-and-pool.md](01-connections-and-sessions/06-async-engine-and-pool.md) — `create_async_engine` / `async_sessionmaker`, why async does not raise the pool limit, `asyncio.gather` on one `AsyncSession`
- [07-sharing-db-with-langgraph.md](01-connections-and-sessions/07-sharing-db-with-langgraph.md) — SQLAlchemy + LangGraph checkpointer in one database (not measured)

---
## 02-concurrency/ — read 01 → 02

What happens when several sessions touch the same rows. Not measured; derived from the PostgreSQL 16 docs. Builds on 01–02 in `01-connections-and-sessions/`.

- [01-mvcc-and-snapshots.md](02-concurrency/01-mvcc-and-snapshots.md) — MVCC row versions (`xmin`/`xmax`, no undo log), snapshots, `read committed` vs `repeatable read`
- [02-row-locking.md](02-concurrency/02-row-locking.md) — Who blocks whom, `SELECT ... FOR UPDATE`, re-evaluation after a lock wait, lost updates, table locks that block `SELECT`

---
## 03-indexing/

- [01-btree-index.md](03-indexing/01-btree-index.md) — Seq Scan vs B-Tree on 1,000,000 rows, where "about 20 jumps" comes from and why only ~4 pages are read, `CREATE INDEX`, `EXPLAIN`, costs

---
## Not written yet

- concurrency: deadlocks; `serializable` and serialization failures in depth; `NOWAIT` / `SKIP LOCKED` (job-queue pattern)
- indexing: composite and partial indexes, other index types (GIN, BRIN, HNSW for pgvector), measuring with `EXPLAIN (ANALYZE, BUFFERS)`
- connections-and-sessions: PgBouncer and transaction pooling
