---
title: Streaming Flow（async + astream_events + FastAPI）
aliases: [streaming flow, StreamingResponse, async generator]
tags: [langgraph, agent, python, streaming, fastapi, sse]
created: 2026-08-17
related: ["[[03-http-streaming-response]]", "[[02-astream-events]]"]
updated: 2026-10-30
---
# Streaming Flow（async + astream_events + FastAPI）

## 1. async + astream 怎麼運作

用 `async def` generator 搭配 `StreamingResponse` 時，FastAPI 依賴 **ASGI**（Asynchronous Server Gateway Interface）標準。

- server 不會佔住一個 thread 等資料。
- 每碰到一個 `await`，就把控制權交回系統。

```mermaid
sequenceDiagram
    participant C as Client Browser
    participant U as Uvicorn（ASGI web server）
    participant G as FastAPI event_stream()
    C->>U: ① GET /stream
    U->>G: ② 建立 generator
    U-->>C: ③ HTTP 200 headers<br>Transfer-Encoding: chunked
    loop 每個要送的 event 一次
        U->>G: ④ 要下一個 chunk（await）
        Note over G: 等 astream_events 的下一個 event<br>等待期間把控制權交回 event loop
        G-->>U: ⑤ yield chunk<br>例如 data: {type: status, node: ...}
        U-->>C: ⑥ 用 TCP 送出這個 chunk
    end
    G-->>U: ⑦ generator 結束
    U-->>C: ⑧ 長度 0 的 terminal chunk
    Note over C,U: ⑨ 連線關閉
```

- ③ 先送 headers，body 還沒開始；之後每個 chunk 都在 loop 裡一個一個送，不必等 graph 跑完。
- ④ 的 `await` 是關鍵：generator 在等 LLM 或 tool 時，event loop 可以去處理其他 request。
- ⑤ 的 chunk 是下方 code 裡 `yield` 出來的 SSE 字串（圖中省略了 JSON 的引號）；它再被 chunked 包一層送出，見 [03-http-streaming-response.md](03-http-streaming-response.md) <u>Section 4</u>。

```python
async def event_stream() -> AsyncGenerator[str, None]:
    full_answer = ""
    model_used = "unknown model"
    documents = []
    input_tokens = 0
    output_tokens = 0

    # await
    async for event in graph.astream_events(input=init_state, config=config, version="v2"):
        kind = event["event"]
        node_name = event.get("metadata", {}).get("langgraph_node")

        if kind == "on_chain_start" and event["name"] in STATUS_NODES:
            yield f"data: {json.dumps({'type': 'status', 'node': event['name']})}\n\n"
```

---
## 2. 詳細流程

**Step 1：Request 與握手**
- client 送出 HTTP request。
- FastAPI 對到 route，呼叫你的 endpoint。
- 因為它回傳 `StreamingResponse`，FastAPI 立刻把 **HTTP response header** 送回 client：

```text
HTTP/1.1 200 OK
Content-Type: text/plain (or text/event-stream)
Transfer-Encoding: chunked
Connection: keep-alive
```

- 此時連線正式被鎖定為開啟，但還沒送出任何 body 資料。

---
**Step 2：Async loop 與產生 state**

你的 generator function 扮演一個 async 的 state 生產者：
1. **Server 拉資料**：web server（Uvicorn）用 Python 的 async iteration protocol（`__anext__()`）向 generator 要第一個 chunk。
2. **Generator 執行**：generator 裡的 code 一直跑，直到碰到 async 操作（例如 `await db.fetch()`，或從 AI API `await response.read()`）。
3. **交出控制權**：generator **暫停**執行狀態，把控制權交回 Python Event Loop。
   - 等 database 或 LLM 回應的期間，server 完全可以去處理*其他* user 的 request。
4. **產生 state**：async 操作完成後，Event Loop 喚醒 generator。
   - generator 繼續執行，把資料處理成 string，然後 **yield** 出去（例如 `yield "Chunk A"`）。

<br/>

> **`__anext__()` 是什麼**：async iterator 的「給我下一個值」方法，是 `async for` 在背後實際呼叫的東西。
>
> | | 同步 | 非同步 |
> | :---- | :---- | :---- |
> | 迴圈寫法 | `for x in it:` | `async for x in it:` |
> | 背後呼叫 | `next(it)`，也就是 `it.__next__()` | `await anext(it)`，也就是 `await it.__anext__()` |
> | 沒有值了 | raise `StopIteration` | raise `StopAsyncIteration` |
>
> 差別在 `__anext__()` 回傳的是一個 awaitable，所以要 `await` 它：拿下一個值的過程中可以停下來等（例如等 LLM 回 token），等待期間 event loop 可以先去做別的事。

generator 會在**兩個地方**停下來，停下來後交給不同的對象：

| 停在哪裡 | 控制權交給誰 | 什麼時候再繼續 |
| :---- | :---- | :---- |
| `await`（等 LLM、DB） | **event loop**：可以先去跑其他 request | 等的東西回來，event loop 喚醒它 |
| `yield`（交出一個 chunk） | **server**：拿 chunk 去送給 client | server 下一次呼叫 `__anext__()` |

> 第 3 點的「交出控制權」指的是 `await`；`yield` 是把 chunk 交回給 server，兩者不一樣。

<br/>

> **`yield` 之後，會立刻再呼叫 `__anext__()` 嗎**：不會。
> - 呼叫 `__anext__()` 的不是 generator，是 server（Uvicorn / Starlette）；generator `yield` 完就停住，什麼都不做。
> - server 拿到 chunk 後，會**先送出去**，才再要下一個。Starlette 的 `StreamingResponse` 大致是這樣（依記憶整理，未查證原始碼）：
>
> ```python
> async for chunk in self.body_iterator:          # 背後就是 await __anext__()
>     await send({"type": "http.response.body",
>                 "body": chunk, "more_body": True})  # 先把這塊送出去
> ```
>
> 順序是：
>
> ```text
> generator yield chunk → 停住
> server 拿到 chunk → await send(...) 寫進 socket
> send 完成 → 回到 async for 開頭 → 再 await __anext__()
> generator 從 yield 後面繼續跑
> ```
>
> - `await send(...)` 不一定馬上完成：client 讀得慢、TCP 送出 buffer 滿了，`send` 會等 buffer 有空位，這段時間 server 不會呼叫 `__anext__()`，generator 就一直停在 `yield`（推論，未實測）。
>
> 一句話：`yield` 之後 generator 不會自己繼續，要等 server 送完這塊、再呼叫一次 `__anext__()` 才往下跑；這就是 Pull 能自動配合 client 速度的原因。

---
**Step 3：包裝並送出 chunk**

generator yield 出一個 chunk 後，FastAPI 底層的引擎（Starlette）接手：
- 量出 string 的 byte 長度。
- 把 chunk 格式化成原始 HTTP 格式：`[Length in Hex]\r\n[Data]\r\n`。
- 把這個 buffer 直接 flush 進 TCP socket 送給 client。

---
**Step 4：Client 即時處理**

client 的網卡收到 TCP 封包：
- 因為 header 寫了 `chunked` 或 `text/event-stream`，client 的 browser 不會等。
- 它讀取 chunk、解析，在連線仍開啟時就立刻交給你的 JavaScript code（例如更新 chat UI，或 append 到下載 stream）。

---
**Step 5：優雅地結束**

**Pull → Await → Yield → Send** 這個循環不斷重複。

> **Pull 的意思**：server（Uvicorn / FastAPI）只在自己準備好處理時，才明確地向 generator 要下一個 chunk。

- 最後 Python generator 沒有東西可給，raise `StopAsyncIteration` exception。
- FastAPI 抓到它，送出最後的 `0\r\n\r\n` terminal chunk，乾淨地關閉連線。

- chunked encoding 和 SSE 的格式細節見 [03-http-streaming-response.md](03-http-streaming-response.md) <u>Section 3</u>。

---
## 3. 範例：`/chat` endpoint

```mermaid
flowchart TD
    REQ["POST /chat<br>使用者送出 question"]
    LOOP["async for event in graph.astream_events(...)<br>在 event_stream() 裡執行"]
    S["yield status event<br>data: type=status, node=..."]
    T["full_answer += chunk<br>yield token event"]
    D["documents = output 的 documents"]
    M["記下 model_used、input_tokens、output_tokens"]
    END["loop 結束<br>full_answer、model_used、tokens、documents 都備齊"]
    SAVE["存兩筆 AsistantMessage<br>USER：sequence_number = max + 1<br>AI：sequence_number = max + 2<br>db.add ×2、await db.commit()"]
    DONE["yield done event"]
    REQ --> LOOP
    LOOP -->|"on_chain_start<br>name 在 STATUS_NODES"| S
    LOOP -->|"on_chat_model_stream<br>node 是 generate"| T
    LOOP -->|"on_chain_end<br>retrieve_docs 或 web_searcher"| D
    LOOP -->|"on_chain_end<br>generate"| M
    S & T & D & M -.->|"下一個 event"| LOOP
    LOOP ==>|"graph 跑完"| END
    END --> SAVE
    SAVE --> DONE
    classDef stream fill:#d9f2e6,stroke:#2e7d5b,color:#1b4d38
    classDef after fill:#fbe3d6,stroke:#b5532a,color:#6b2a10
    class LOOP,S,T,D,M stream
    class END,SAVE after
```

- 綠色是 stream 進行中：只有 status、token 兩個分支會 `yield` 給 client；兩個 `on_chain_end` 分支只把資料記進變數，client 看不到。
- 橘色在 loop 結束後才執行：`full_answer` 要等最後一個 token 才完整，所以存 DB 放在 loop 之後；依 code 順序，`done` event 在 `commit` 之後才送出。
- 四個分支對應下方 code 的 `if` / 三個 `elif`；原圖把兩個 `on_chain_end` 畫成一個。

```python
@router.post("/chat")
async def chat(
    requestModel: ChatRequestModel,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(getCurrentUser),
    graph: CompiledStateGraph = Depends(get_compiled_graph)
):
    clean_user_question = requestModel.question.strip()
    init_state = AgentState(
        user_id=current_user.id,
        knoweledge_base_id=requestModel.knowledge_base_id,
        question=requestModel.question,
        chat_messages=[HumanMessage(content=clean_user_question)]
    )
    config = get_agent_config(user_id=current_user.id, knowledge_base_id=requestModel.knowledge_base_id)

    async def event_stream() -> AsyncGenerator[str, None]:
        full_answer = ""
        model_used = "unknown model"
        documents = []
        input_tokens = 0
        output_tokens = 0

        async for event in graph.astream_events(input=init_state, config=config, version="v2"):
            kind = event["event"]
            node_name = event.get("metadata", {}).get("langgraph_node")

            if kind == "on_chain_start" and event["name"] in STATUS_NODES:
                yield f"data: {json.dumps({'type': 'status', 'node': event['name']})}\n\n"

            elif kind == "on_chat_model_stream" and node_name == "generate":
                chunk_content = event["data"]["chunk"].content
                if chunk_content:
                    full_answer += chunk_content
                    yield f"data: {json.dumps({'type': 'token', 'content': chunk_content})}\n\n"

            elif kind == "on_chain_end" and event["name"] in ("retrieve_docs", "web_searcher"):
                documents = event["data"]["output"].get("documents", documents)

            elif kind == "on_chain_end" and event["name"] == "generate":
                output = event["data"]["output"] or {}
                model_used = output.get("model_used", model_used)
                ai_message = (output.get("chat_messages") or [None])[-1]
                usage = getattr(ai_message, "usage_metadata", None) or {}
                input_tokens = usage.get("input_tokens", input_tokens)
                output_tokens = usage.get("output_tokens", output_tokens)

        # stream finished — persist both turns now that we have the full answer
        formatted_source_str = "\n".join(
            f"Document {doc_number}: " + doc.page_content for doc_number, doc in enumerate(documents, start=1)
        )

        get_max_seq_num = select(func.max(AsistantMessage.sequence_number)).where(
            AsistantMessage.user_id == current_user.id,
            AsistantMessage.knowledge_base_id == requestModel.knowledge_base_id
        )
        max_seq_num = (await db.execute(get_max_seq_num)).scalar() or 0

        new_user_msg = AsistantMessage(
            user_id=current_user.id,
            knowledge_base_id=requestModel.knowledge_base_id,
            sequence_number=max_seq_num + 1,
            role=RoleEnum.USER,
            content=clean_user_question,
        )
        new_ai_msg = AsistantMessage(
            user_id=current_user.id,
            knowledge_base_id=requestModel.knowledge_base_id,
            sequence_number=max_seq_num + 2,
            role=RoleEnum.AI,
            content=full_answer,
            model=model_used,
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens,
            sources=formatted_source_str
        )
        db.add(new_user_msg)
        db.add(new_ai_msg)
        await db.commit()

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

- 各個 event 的結構見 [02-astream-events.md](02-astream-events.md) <u>Section 3</u>。
