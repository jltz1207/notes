# asyncio

`asyncio` is a built-in Python library used to write concurrent code using the **async/await** syntax. 

\- \- \- \- \- \- \-

## asyncio gives you 

### 1\. The Syntax Ecosystem (async and await)

- async def  
- await

### 2\. The Task Manager

- bundle multiple operations together so the event loop can track them simultaneously

![][image101]

### 3\. The Low-Level OS Connectors

`asyncio` contains the underlying logic that talks directly to your operating system's network wrappers (like Windows IOCP or Linux epoll). When `aiohttp` reads bytes from Gemini, it doesn't talk to the OS directly—it uses `asyncio`'s internal **Transports and Protocols** to handle the raw socket communication.

\- \- \- \- \- \- \-

## Pipeline

![][image102]

# Event loop vs asyncio

## Event Loop vs asyncio

![][image103]

**`asyncio` is the High-Level Layer:** It provides the developer-friendly abstraction. It gives you the `async/await` syntax, `Task` objects, and clean functions like `asyncio.to_thread()`. You write `asyncio` code so you don't have to think about raw system memory or network sockets.

**The Event Loop is the Low-Level Layer:** It is the raw execution mechanism operating close to the metal. It deals directly with the operating system kernel, monitoring binary file descriptors, tracking raw network socket states, and executing code line-by-line on the CPU thread.

# gather

## asyncio.gather(\*tasks, return\_exceptions=False)

	

- run tasks concurrently  
  ![][image104]

- guarantees that the returned list matches the order of the tasks you passed in, **regardless of which task completes first**.  
  ![][image105] 


- ![][image106]

---

## Common Mistakes

### ![][image107]

![][image108]

# to\_thread

## asyncio.to\_thread(func, \*args, \*\*kwargs) 

- 1st argument: pass the funtion reference \[ not () \]  
- 2nd+ argument: Any positional or keyword arguments you want to pass into 

## Problem

When working with legacy tools, synchronous database drivers, or standard Python functions inside an `async def` function (like a FastAPI route or an async RAG pipeline), calling them directly freezes the main event loop thread (for async).

`![][image109]`

## Solution

![][image110]

| Under the hood ![][image111] Thread Execution: pass the job to threadpool worker Non-Blocking await |
| :---- |

[image101]: ../images/image101.png
[image102]: ../images/image102.png
[image103]: ../images/image103.png
[image104]: ../images/image104.png
[image105]: ../images/image105.png
[image106]: ../images/image106.png
[image107]: ../images/image107.png
[image108]: ../images/image108.png
[image109]: ../images/image109.png
[image110]: ../images/image110.png
[image111]: ../images/image111.png
