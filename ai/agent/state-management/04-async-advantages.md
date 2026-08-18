# async

# Advantage (async)

## 1\. Eliminating the Event Loop Bottleneck (Non-Blocking I/O) 

FastAPI and LangGraph handle asynchronous tracking operations on a single execution loop (the Python Event Loop).

If you use **a synchronous checkpointer saver,** every time a node finishes running, the entire application thread is forced to freeze and wait while the raw data payload travels over the network to your PostgreSQL server, writes to disk, and acknowledges the transaction.

With a Sync Saver: While Client A's graph is writing an intermediate checkpoint to the database, Client B's incoming chat request is blocked from processing, causing widespread latency spikes under heavy loads.

With an Async Saver: The application uses the await keyword during database updates. The operating system pauses that specific request's execution frame and instantly shifts CPU focus to handle incoming traffic from other clients, keeping your system highly responsive.

## 2\. Drastic Throughput Gains under High Concurrency 

| Operational Metric | Synchronous Checkpointing (PostgresSaver) | Asynchronous Checkpointing (AsyncPostgresSaver) |
| :---- | :---- | :---- |
| **I/O Strategy** | Blocks the thread until disk write completes. | Frees the event loop thread during network wait times. |
| **Concurrency Ceiling** | Hard-capped by your maximum database thread pool limit. | Scalable to thousands of concurrent requests on a single container. |
| **Resource Costs** | High memory overhead (requires spawning many OS threads). | Extremely low footprint (lightweight async tasks). |

## 3\. Safer and Efficient Async Connection Pooling

As shown in your `persistence/client.py` setup, an async checkpointer pairs naturally with modern async database driver connection pools like `psycopg_pool.AsyncConnectionPool` or `SQLAlchemy.ext.asyncio`.

Instead of opening and closing expensive TCP handshakes constantly, an async saver borrows an open connection from the pool for a fraction of a millisecond to commit the state, and releases it immediately without blocking the underlying socket lines.

