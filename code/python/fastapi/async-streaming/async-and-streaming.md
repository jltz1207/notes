---
title: FastAPI 的 async 與 streaming
aliases: [async def, StreamingResponse]
tags: [python, fastapi, asyncio, streaming]
created: 2026-08-03
related: ["[[06-async-iterators-and-generators]]"]
---

# Asynchronous & Streaming

## 為什麼用 async？

一般的 Web API，一次 DB query 要 10–50ms。AI API 裡，GPT-4o 的回應可能要 **5–30 秒**。

* **Sync（不好）**：用一般的 `def`，server thread 會被「鎖住」30 秒，其他使用者連不進來。
* **Async（好）**：用 `async def`，等 AI 的時候會把 thread 還給 event loop。就算 AI 回應很慢，server 也能同時處理數千個使用者。

> [!note] 和 FastAPI 實際行為的差異
> 上面的「鎖住」指的是佔用一條 thread。FastAPI 把一般的 `def` endpoint 放進 threadpool 執行，所以會先用完 threadpool，其他 request 才要排隊，不是一個 request 就擋住所有人。真正會擋住所有人的，是在 `async def` 裡做 blocking 呼叫。（未查證、未實測）

---
## 對照

| 概念 | C#（.NET） | Python（FastAPI） |
| :---- | :---- | :---- |
| **Non-blocking method** | `async Task<T>` | async def |
| **等待結果** | await | await |
| **多個 task** | Task.WhenAll() | asyncio.gather() |
| **逐個產生多個值** | `IAsyncEnumerable<T>` | **Asynchronous generator**（async yield） |
| **背景工作** | Task.Run() | BackgroundTasks（FastAPI 內建） |

---
## Streaming 的概念

**1. 怎麼運作**

靠的是 **event loop** 和 **asynchronous generator** 的配合。

1. **Request**：client（瀏覽器 / app）呼叫 endpoint。
2. **Handshake**：FastAPI 送出 header：`Transfer-Encoding: chunked`。意思是告訴 client：*「還不知道總共多大，先保持連線。」*
3. **Loop**：**async generator** 執行到 `yield`。
   - 它暫停執行，保留 state。
   - **Event loop** 立刻把這個 chunk 從 socket 送出去。
   - AI 在「想」下一個 chunk 時（`await` 期間），event loop **有空**處理其他使用者。
4. **結束**：generator 完成後，送出一個長度為零的 chunk，關閉連線。

---
## 例子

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
