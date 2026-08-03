# asyncio

`asyncio` is a built-in Python library used to write concurrent code using the **async/await** syntax. 

\- \- \- \- \- \- \-

## asyncio gives you 

### 1\. The Syntax Ecosystem (async and await)

- async def  
- await

### 2\. The Task Manager

- bundle multiple operations together so the event loop can track them simultaneously

```python
# All three database/API calls are handed to the loop at the exact same time
results = await asyncio.gather(
    fetch_web_search(query),
    query_vector_db(query),
    check_local_cache(query)
)
```

### 3\. The Low-Level OS Connectors

`asyncio` contains the underlying logic that talks directly to your operating system's network wrappers (like Windows IOCP or Linux epoll). When `aiohttp` reads bytes from Gemini, it doesn't talk to the OS directly—it uses `asyncio`'s internal **Transports and Protocols** to handle the raw socket communication.

\- \- \- \- \- \- \-

## Pipeline

![][image102]

# Event loop vs asyncio

## Event Loop vs asyncio

**The Event Loop (The Concept & Engine)**

- **What it is:** A design pattern—a continuous, infinite `while` loop that listens for events (like network data arriving) and executes callbacks when those events occur.
- **Where it lives:** The concept exists across almost all of software engineering. Every time you use JavaScript in a browser, Node.js on a server, or a GUI framework like Flutter, an event loop is running under the hood.
- **In Python:** The event loop is a low-level tool that hooks directly into your operating system kernel (`epoll`, `kqueue`, `IOCP`) to monitor file descriptors.

`asyncio` (The Python Toolbox) — built-in

- **What it is:** A standard library introduced in Python 3.4. It is a massive framework built around the event loop.
- **What it does:** It gives *you*, the developer, the high-level tools to interact with that low-level engine. Without `asyncio`, you wouldn't have the `async` and `await` syntax, you wouldn't have `asyncio.Task` objects, and you wouldn't have helper utilities like `asyncio.gather()` or `asyncio.to_thread()`.

**`asyncio` is the High-Level Layer:** It provides the developer-friendly abstraction. It gives you the `async/await` syntax, `Task` objects, and clean functions like `asyncio.to_thread()`. You write `asyncio` code so you don't have to think about raw system memory or network sockets.

**The Event Loop is the Low-Level Layer:** It is the raw execution mechanism operating close to the metal. It deals directly with the operating system kernel, monitoring binary file descriptors, tracking raw network socket states, and executing code line-by-line on the CPU thread.

# gather

## asyncio.gather(\*tasks, return\_exceptions=False)

	

- run tasks concurrently  
  ![][image104]

- guarantees that the returned list matches the order of the tasks you passed in, **regardless of which task completes first**.  
  - `gather` waits until all tasks finish.
  - It outputs: `[Result_Task1, Result_Task2, Result_Task3]`.

- `return_exceptions`:
  - If `False` (default), the first exception raised by any task immediately propagates to the caller. Other tasks continue running in the background but are not handled.
  - If `True`, exceptions are treated exactly like successful results and are placed inside the returned list.

---

## Common Mistakes

### Bug #1: Calling a Synchronous (Blocking) DB Driver

If your vector database driver doesn't natively support `async/await` (e.g., standard `requests` or synchronous DB clients):

```python
# BUG: This BLOCKS the event loop! Task 2 cannot start until Task 1 finishes.
async def bad_search(query):
    return sync_vector_db.search(query)  # Blocking call!

# Executes 100% sequentially!
results = await asyncio.gather(bad_search("Q1"), bad_search("Q2"))
```

- Fix: Use an async DB client (like `httpx` or async vector DB SDKs), or offload synchronous calls to threads:

```python
# FIX for synchronous drivers:
async def fixed_search(query):
    return await asyncio.to_thread(sync_vector_db.search, query)
```

### Bug #2: Awaiting the Function Before Passing to `gather`

If you accidentally put `await` inside the list creation:

```python
# BUG: You are awaiting each task ONE BY ONE before gather even sees them!
results = await asyncio.gather(
    await search("Q1"),  # Waits here...
    await search("Q2")   # Then waits here...
)

# FIX: Pass coroutines or Task objects without 'await':
results = await asyncio.gather(
    search("Q1"),
    search("Q2")
)
```

# to\_thread

## asyncio.to\_thread(func, \*args, \*\*kwargs) 

- 1st argument: pass the funtion reference \[ not () \]  
- 2nd+ argument: Any positional or keyword arguments you want to pass into 

## Problem

When working with legacy tools, synchronous database drivers, or standard Python functions inside an `async def` function (like a FastAPI route or an async RAG pipeline), calling them directly freezes the main event loop thread (for async).

```python
@app.post("/search")
async def search_documents(query: str):
    # BLOCKS THE MAIN THREAD!
    # The event loop freezes for 200ms. No other users can connect.
    results = sync_vector_db.search(query)
    return results
```

## Solution

```python
@app.post("/search")
async def search_documents(query: str):
    # SAFE & NON-BLOCKING
    # Offloads the 200ms search to a background thread.
    # The event loop stays 100% responsive for all other users.
    results = await asyncio.to_thread(sync_vector_db.search, query)
    return results
```

| Under the hood ![][image111] Thread Execution: pass the job to threadpool worker Non-Blocking await |
| :---- |

[image102]: ../images/image102.png
[image104]: ../images/image104.png
[image111]: ../images/image111.png
