# All Flow Example

## Application Flow (Place Order from online book store)

```
[ Browser / Client ]        [ Backend App Server ]        [ Connection Pool ]        [ Database Engine (DBMS) ]
        |                            |                             |                             |
        |--- 1. HTTP POST Request -->|                             |                             |
        |    (UserID, ItemID,        |                             |                             |
        |     Payment)               |                             |                             |
        |                            |--- 2. Request Connection -->|                             |
        |                            |                             |-- Get warm physical pipe -->|
        |                            |<-- Returns Raw Connection --|                             |
        |                            |                             |                             |
        |                            |------ [ START OF DATABASE SESSION (Allocated) ] ---------|
        |                            |                             |                             |
        |                            |--- 3. Run Transaction Block (BEGIN TRANSACTION) --------->|
        |                            |                             |                             |
        |                            |    Query 1: INSERT INTO orders ...                       >|
        |                            |    Query 2: UPDATE inventory SET stock = stock - 1        >|
        |                            |    Query 3: INSERT INTO payment_log ...                   >|
        |                            |                             |                             |
        |                            |    +                             Evaluation Layer      +  |
        |                            |    | If ALL queries succeed   >  Issue COMMIT             |
        |                            |    | If ANY query fails       >  Issue ROLLBACK           |
        |                            |    +--------------------------------------------------+   |
        |                            |                             |                             |
        |                            |--- 4. Finalize State (COMMIT / ROLLBACK) ---------------->|
        |                            |                             |                             |
        |============================|=== [ END OF DATABASE SESSION (Released) ] ===============|
        |                            |                             |                             |
        |                            |--- 5. Release Pipe back to Pool ------------------------->|
        |                            |                             |                             |
        |<-- 6. HTTP 200 Success ----|                             |                             |
        |    ("Order Placed!")       |                             |                             |
```

---

## Assign Connection from Connection Pool

```
Your App Code              Connection Pool (Using ONE Conn String)              Database Server
      |                                    |                                          |
      |-- 1. Give me a pipe for "DB_HR" -->| [ Internal Queue ]                       |
      |                                    |  - Pipe #1 (Idle)  <-- Grabs this        |
      |<-- 2. Hands you Pipe #1 -----------|  - Pipe #2 (Idle)                        |
      |                                    |  - Pipe #3 (Idle)                        |
      |                                    |                                          |
      |-- 3. (Parallel Request from User 2)|                                          |
      |     Give me a pipe for "DB_HR" --->| [ Internal Queue ]                       |
      |                                    |  - Pipe #1 (IN USE)                      |
      |                                    |  - Pipe #2 (Idle)  <-- Grabs this        |
      |<-- 4. Hands User 2 Pipe #2 --------|  - Pipe #3 (Idle)                        |
```

---

## Session Generation (Database Engine parts)

#### **Step 1: Network Authentication & Thread Binding**

The database engine has an internal component called the **Connection Manager** that listens on a network port (like port 1433 for MSSQL or 5432 for Postgres).

* When a connection request arrives, the manager validates the login credentials, SSL certificates, and IP permissions.  
* Once approved, the Connection Manager assigns this network channel to an internal **Worker Thread** from its pre-allocated OS thread pool.

#### **Step 2: SPID (Session ID) Generation**

The engine assigns a unique tracking integer to this specific worker-network pair.

* In Microsoft SQL Server, this is called a **SPID** (Server Process ID).  
* In PostgreSQL or MySQL, it is called a **PID** (Process ID) or **Connection ID**.  
* This number is absolute; as long as this session is alive, every single query, error log, lock request, and memory byte used by this client is stamped with this ID.

#### **Step 3: Allocation of the Private Memory Context**

The engine allocates a block of memory inside the server's RAM dedicated strictly to this Session ID. This is split into two areas:

* **Session State Memory:** Stores your environmental settings. For example, your language settings, currency formats, timezone offsets, and default database schemas.  
* **Execution Workspace:** Carves out a blank scratchpad space. When you run a query that requires sorting data (`ORDER BY`) or joining tables, the engine uses this isolated memory segment to process the math without bleeding into other users' memory space.

#### **Step 4: Transaction Manager Registration**

The session registers itself with the engine’s internal **Lock and Transaction Managers**. This establishes the security boundaries for concurrency:

* The engine tracks what rows or tables this specific Session ID has permission to modify.  
* It sets the **Transaction Isolation Level** (e.g., `READ COMMITTED`), which dictates how sensitive this session is to changes being made simultaneously by *other* active sessions.

#### **Step 5: The "Ready" Handshake Sent Back**

Once the memory is mapped, the SPID is registered, and the environment variables are set, the database engine sends a lightweight "Ready for Query" protocol packet back down the network wire to your application backend.

Your application code receives this, exits the `connection.Open()` line, and your session is officially active and ready to execute SQL statements.

---

## Session Generation (Code part)

```python
# STEP 1 & 2: The Trigger and Extraction
with Session(self.engine) as session:

    # STEP 3: Executing the Work
    session.execute(query)

# STEP 4: Automatic Termination
```

#### **1\. The Trigger: Pulling from the Engine (`with Session(self.engine)`)**

The `self.engine` is your connection pool container. The moment your code hits the `with` statement, the `Session` factory requests a connection.

* If there is an idle physical pipeline sitting warm in the pool, it grabs it.  
* It instantly fires the **Cleaning Handshake** down the wire to clear out any old temp tables or residual data from the last time that pipe was used.

#### **2\. The Spawning: Database Allocates the Session Context**

The database engine processes the reset request, acknowledges the active network channel, and generates a fresh **Session ID (SPID)**. It carves out the private memory workspace and defaults your transaction settings.

SQLAlchemy captures this active, isolated connection state and encapsulates it into that local Python variable named **`session`**. At this exact millisecond, your database session is officially born.

#### **3\. Executing the Work: Safe Transactions**

Inside the indented code block, you do your work (e.g., `session.add(order)`, `session.execute()`). SQLAlchemy automatically groups these commands into a strict database transaction wrapper. Your queries execute isolated inside your specific memory workspace on the database server.

#### **4\. Terminating and Releasing: Leaving the Block**

The true power of the `with` statement happens when your code exits the indented block (either because it finished successfully or because an error crashed it).

Python handles the teardown automatically:

* **If everything succeeded:** It issues a `COMMIT` to save your data permanently.  
* **If a crash happened:** It issues a `ROLLBACK` to wipe out the partial changes cleanly.  
* **The Release:** It tears down the logical session context, drops the Session ID tracking, and safely places the clean, physical network pipe back into the `self.engine` pool so the next request can use it.

