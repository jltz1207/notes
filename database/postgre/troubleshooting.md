# Problem to fix

# shortcut

## pgAdmin4 

alt \+ shift \+ q \=\> open new query

# Problems

# stale singleton connection

**Root cause:** checkpointer lifespan() in `app/agent/persistance/client.py:14-22` calls `AsyncPostgresSaver.from_conn_string(...)`, which (per the langgraph source above) opens exactly one raw `AsyncConnection` via `AsyncConnection.connect(...)` and hands it back wrapped in the saver. That single connection is stashed in the module-level **`saver` global** and is then **reused for every `/chat` request** for the entire lifetime of the app process — there is no pool, no reconnect, no health check.

Because it's one long-lived TCP connection to Postgres:

- If the DB server (or a proxy/pooler in front of it — very common with managed Postgres like Supabase/Neon/RDS, which **kill idle backend connections after a few minutes**) closes that idle connection, or the network blips, or Postgres itself restarts/recycles, the client-side socket becomes dead.
- The next `/chat` call that reaches `graph.astream_events(...)` triggers `AsyncPregelLoop.__aenter__` → `checkpointer.aget_tuple(...)` → `cur.execute(...)`, which tries to send a query over that now-dead socket → psycopg raises exactly `OperationalError: consuming input failed: server closed the connection unexpectedly.`

This is a classic **"stale singleton connection" bug:** it works fine right after startup/first requests, then starts failing intermittently after periods of idleness (e.g. leaving the server running overnight, or DB restarts) — which matches an error surfacing at request time rather than at startup.

**Fix direction (not yet applied — want to confirm before changing):** don't hold a single bare connection for the app's lifetime. Options:

1. Use a `psycopg_pool.AsyncConnectionPool` (langgraph supports `AsyncPostgresSaver(conn=pool)`; there's `AsyncConnectionPool` guidance in langgraph-checkpoint-postgres docs) with `max_lifetime`/`max_idle` so dead connections get recycled automatically.
2. At minimum, wrap connection use with retry on `OperationalError` and reconnect logic.
3. Set the connection's keepalives options, and/or ensure whatever sits between the app and Postgres (pgbouncer, cloud proxy) isn't timing out idle connections faster than the app expects.

```python
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from app.core.config import settings

_saver: AsyncPostgresSaver | None = None

def get_checkpointer():
    if _saver is None:
        raise RuntimeError("Checkpointer not initialized — call setup_checkpointer() at startup")
    return _saver


@asynccontextmanager
async def checkpointer_lifespan():
    global _saver
    clean_url = settings.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")
    async with AsyncPostgresSaver.from_conn_string(clean_url) as saver:
        await saver.setup()
        _saver = saver
        yield
        _saver = None
```
