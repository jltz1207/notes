# aiohttp

`aiohttp` is an asynchronous HTTP client and server framework built specifically for Python's `asyncio`. 

If `asyncio` is the infrastructure that allows Python to pause and resume tasks, `aiohttp` is the tool that uses that infrastructure to talk to the internet. 

\- \- \- \- \- \- \-

**Is it part of Python?** 

- No, it is a third-party library (`pip install aiohttp`).

**Can it run without `asyncio`?** 

- No, it completely relies on `asyncio` to manage its underlying network sockets and event execution.

**What is its primary job?** 

- To handle non-blocking web traffic (HTTP, APIs, WebSockets) so your single-threaded event loop never has to freeze while waiting for the internet.
