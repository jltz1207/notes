# Asynchronous & Streaming

## Why async?

In a standard Web API, a DB query takes 10–50ms. In an AI API, a GPT-4o response can take **5–30 seconds**.

* **Sync (Bad):** If you use a standard `def`, your server thread is "locked" for 30 seconds. No other user can connect.  
* **Async (Good):** With `async def`, the thread is released back to the "Event Loop" while waiting for the AI. Your server can handle thousands of concurrent users even with slow AI responses.

## Comparison

| Concept | C\# (.NET) | Python (FastAPI) |
| :---- | :---- | :---- |
| **Non-blocking Method** | async Task\<T\> | async def |
| **Wait for Result** | await | await |
| **Multiple Tasks** | Task.WhenAll() | asyncio.gather() |
| **Yielding Multiple** | IAsyncEnumerable\<T\> | **Asynchronous Generators** (async yield) |
| **Background Work** | Task.Run() | BackgroundTasks (FastAPI Built-in) |

## Streaming Concept

![][image21]

## 

## Example

![][image22]

[image21]: ../images/image21.png
[image22]: ../images/image22.png
