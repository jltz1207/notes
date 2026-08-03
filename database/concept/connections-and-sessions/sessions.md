# Session

## Session

- session exists inside a connection  
- It stores your specific settings for that moment, such as your timezone, your current transaction state, temporary tables you've created, and your user permissions.

---

## Session vs Connection

- the Connection is the physical pipe, and the Session is the **conversation** happening inside that pipe.  
- 1 connection only has 1 session at a time

| Feature | Connection | Session |
| :---- | :---- | :---- |
| **Nature** | Physical / Network-based. | Logical / State-based. |
| **Resources** | Consumes OS file descriptors and RAM. | Consumes Database memory (buffers, locks). |
| **Identification** | Usually identified by an IP and Port. | Identified by a Backend Process ID (PID) in Postgres. |
| **Settings** | TCP/IP settings, timeouts. | Timezones, search paths, variables (`SET ...`). |

**Why is it strictly 1-to-1?**

Because **a session holds state**. If you try to run two different sessions through the same connection at the same time, the database wouldn't know which session's rules to follow. For example:

- Session A sets the timezone to **UTC**.
- Session B sets the timezone to **PST**.

  If they shared one connection, the "pipe" would be confused about which time to return.

---

## Implementation 

### without ORM (using Psycopg)

- create a session (Using Psycopg)

```python
import psycopg

DB_URL = "postgresql://user:pass@localhost:5432/dbname"

# THE CONNECTION: The physical pipe
with psycopg.connect(DB_URL) as conn:

    # THE SESSION: We set session-specific variables here
    # This only affects THIS connection, not others in the pool
    conn.execute("SET timezone = 'UTC';")

    # THE TRANSACTION: Managed by the session
    with conn.transaction():
        # The cursor is our 'mouthpiece' for the session
        cur = conn.execute("INSERT INTO logs (msg) VALUES (%s)", ("Agent started",))

    # When the 'with' block ends, the session is closed and connection dropped
```

### with ORM (SQLAlchemy)

- **create\_engine()**: initialise a connection pool

create_engine() properties:

```python
from sqlalchemy import create_engine

# This line initializes the pool (but doesn't open connections yet)
engine = create_engine(
    "postgresql://user:password@localhost/dbname",
    pool_size=5,        # Keeps 5 connections ready to go
    max_overflow=10,    # Allows up to 10 extra "emergency" connections
    pool_timeout=30,    # Wait 30 seconds for a connection before failing
    pool_recycle=3600   # Refresh connections every hour to avoid stale links
)
```

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 1. THE ENGINE: Manages the Connection Pool
engine = create_engine("postgresql://user:pass@localhost:5432/dbname")

# 2. THE SESSIONMAKER: A factory for creating Sessions
SessionLocal = sessionmaker(bind=engine)

# 3. THE SESSION: The logical interaction
def create_log_entry(message):
    session = SessionLocal() # Starts a new Session
    try:
        # Business logic happens inside the session
        new_log = Log(msg=message)
        session.add(new_log)

        session.commit() # The session pushes changes through the connection
    except:
        session.rollback() # The session tells the DB to undo changes
        raise
    finally:
        session.close() # The session ends, and the connection returns to the engine
```

```python
# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- every time get\_db() is called, generate a unique session

---

