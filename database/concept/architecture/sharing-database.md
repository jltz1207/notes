# Sharing Database

## Sharing Database

- LangGraph's checkpointer \+ Application Layer

### (A) Shared Database, Separate Pools (Easiest)

- SQLAlchemy handles your User/Product/Order tables.  
- LangGraph handles the checkpoints tables.

```python
from sqlalchemy import create_engine
from psycopg_pool import ConnectionPool
from langgraph.checkpoint.postgres import PostgresSaver

DB_URL = "postgresql://user:pass@localhost:5432/dbname"

# 1. SQLAlchemy Engine (for your ORM)
engine = create_engine(DB_URL)

# 2. Psycopg Pool (for LangGraph)
# Make sure the sum of max_size for both pools doesn't exceed Postgres limits!
pool = ConnectionPool(conninfo=DB_URL, max_size=10)

# 3. Initialize Checkpointer
checkpointer = PostgresSaver(pool)
```

### (B) Shared Database, Shared Pools

```python
from sqlalchemy import create_engine
from langgraph.checkpoint.postgres import PostgresSaver

engine = create_engine("postgresql://user:pass@localhost:5432/dbname")

# Use a context manager to borrow a raw connection
with engine.raw_connection() as raw_conn:
    # PostgresSaver can accept a single connection instead of a pool
    checkpointer = PostgresSaver(raw_conn)

    # You must call setup here if tables don't exist
    # checkpointer.setup()

    # Compile and invoke the graph within this connection scope
    app = workflow.compile(checkpointer=checkpointer)
    app.invoke({"messages": [...]}, config={"configurable": {"thread_id": "1"}})
```
