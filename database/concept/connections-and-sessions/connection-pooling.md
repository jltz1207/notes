# Database Concept

# Connection vs Connection Pool

## Connection Pool

- ConnectionPool is a manager that keeps a cache of open database connections ready to be reused.  
- Singleton object for reuse purpose

### Without Pool (list of actions have to be done)

- The app has to “handshake” with the database to open a new connection in everytime (saving state)

- database has to verify credentials and allocate memory  
    
- the app saves the data and closes the connection

### Why don’t just keep one open connection and reuse it?

- **Single Lane Problem (Concurrency)**  
* only execute one query at a time  
* User A saving state, B also. B has to wait until A’s finish.

  With a Pool, User A takes Connection \#1, and User B takes Connection \#2. They both get served instantly.

- **Thread Safety**  
* If two parts of code use the same connection, DB throw an error like “connection in use.

- **Resilience and “Auto-Healing”**  
* When one connection dies, the whole app crashes.  
* **Connection Pool:** The pool manages this for you. If a connection in the pool dies, the pool silently throws it away and creates a fresh one the next time you ask for a connection.

- **LangGraph's "Asynchronous" Nature**  
* **LangGraph** is often run using asyncio to handle multiple nodes or streaming responses.  
* In an async environment, your code is constantly jumping between tasks. A single connection would become a bottleneck, forcing your high-speed asynchronous code to **stop and wait in a single-file line for the database.**

---

## Real-Word Case

- a single connection can actually serve **thousands** of users over the span of a minute 

**Users:** You might have 10,000 active users browsing your site.

**Active Requests:** Only 50 of those users might be clicking "Save" at the exact same millisecond.

**The Pool:** You only need a pool of, say, 60 connections to handle all 10,000 users seamlessly.

**The "Wait" Factor:** If all connections in the pool are busy, the next user doesn't get an error; they simply wait a few milliseconds for the next available connection to be returned to the pool.

---

## \[warning\] Closed pool at the end
