# asyncpg, psycopg

Both **`asyncpg`** and **`psycopg`** are popular Python libraries (drivers) used to connect to and interact with **PostgreSQL** databases. 

## psycopg

![][image28]

\- \- \- \- \- \- \- \- 

## asyncpg

![][image29]

---

## Comparison

| Feature | psycopg (Psycopg 3\) | asyncpg |
| :---- | :---- | :---- |
| **Primary Focus** | Feature completeness, stability, standard compliance | Absolute raw performance and speed |
| **Execution Style** | Supports **both** Sync and Async | **Async only** |
| **Under the Hood** | Uses official Postgres libpq C-library | Direct implementation of the Postgres protocol |
| **SQLAlchemy Driver** | postgresql+psycopg | postgresql+asyncpg |
| **Performance** | Very fast (especially with C extensions) | **Extremely fast** (often 2x–3x faster than alternatives) |
| **Ease of Deployment** | Can require OS-level libpq binaries (or psycopg\[binary\]) | Highly portable, lightweight installation |

[image28]: ../images/image28.png
[image29]: ../images/image29.png
