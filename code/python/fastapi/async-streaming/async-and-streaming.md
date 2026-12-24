# Asynchronous & Streaming

## Why async?

In a standard Web API, a DB query takes 10–50ms. In an AI API, a GPT-4o response can take **5–30 seconds**.

* **Sync (Bad):** If you use a standard `def`, your server thread is "locked" for 30 seconds. No other user can connect.  
* **Async (Good):** With `async def`, the thread is released back to the "Event Loop" while waiting for the AI. Your server can handle thousands of concurrent users even with slow AI responses.

---
## Comparison

| Concept | C\# (.NET) | Python (FastAPI) |
| :---- | :---- | :---- |
| **Non-blocking Method** | async Task\<T\> | async def |
| **Wait for Result** | await | await |
| **Multiple Tasks** | Task.WhenAll() | asyncio.gather() |
| **Yielding Multiple** | IAsyncEnumerable\<T\> | **Asynchronous Generators** (async yield) |
| **Background Work** | Task.Run() | BackgroundTasks (FastAPI Built-in) |

---
## Streaming Concept

**1. The Mechanics: How it Works**

The "Magic" happens through the interaction between the **Event Loop** and **Asynchronous Generators**.

1. **The Request:** The client (browser/app) hits your endpoint.
2. **The Handshake:** FastAPI sends a header: `Transfer-Encoding: chunked`. This tells the client, *"I don't know how big this is yet, just stay open."*
3. **The Loop:** The **Async Generator** runs until it hits a `yield`.
   - It "pauses" its execution state.
   - The **Event Loop** immediately takes that chunk and sends it over the socket.
   - While the AI is "thinking" for the next chunk (during an `await`), the Event Loop is **free** to handle other users.
4. **The Close:** When the generator finishes, a final "zero-length" chunk is sent to close the connection.

---
## Example

```python
from fastapi.responses import StreamingResponse
import asyncio

async def ai_word_generator():
    words = ["This", "is", "a", "streaming", "AI", "response."]
    for word in words:
        yield f"{word} "
        await asyncio.sleep(0.2) # Simulate AI thinking delay

@app.get("/stream")
async def stream_ai():
    # StreamingResponse is a specialized FastAPI response type
    return StreamingResponse(ai_word_generator(), media_type="text/plain")
```
