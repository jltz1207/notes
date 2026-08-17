# streaming flow

## How async \+ astream works?

When you use an `async def` generator with `StreamingResponse`, FastAPI relies on the **ASGI** (Asynchronous Server Gateway Interface) standard. Instead of holding up a thread waiting for data, the server yields control back to the system whenever it hits an `await` statement. 

```
[ Client Browser ]              [ Uvicorn (ASGI Web Server) ]           [ FastAPI / Generator ]
       |                                    |                                    |
       |------ 1. GET /stream ------------->|                                    |
       |                                    |------ 2. Initialize Generator ---->|
       |                                    |                                    |
       |<----- 3. HTTP 200 Headers ---------|                                    |
       |     (Transfer-Encoding: chunked)   |                                    |
       |                                    |                                    |
       |                                    |============ LOOP START ===========|
       |                                    |<----- 4. Next Chunk? (await) ------|
       |                                    |     [Generates State Async / Pauses]
       |                                    |<----- 5. Yields Chunk -------------|
       |<----- 6. Sends TCP Chunk ----------|                                    |
       |                                    |============ LOOP END ==============|
       |                                    |                                    |
       |                                    |<----- 7. Generator Exhausted ------|
       |<----- 8. Terminal Chunk (0) -------|                                    |
       |                                    |                                    |
       X-- 9. Connection Closed ------------X                                    X
```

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

## Detailed Flow

### **Step 1: The Request and Handshake**

* The client sends an HTTP request.  
* FastAPI matches the route and invokes your endpoint. Because it returns a `StreamingResponse`, FastAPI immediately sends the **HTTP response headers** back to the client:

```
HTTP/1.1 200 OK
Content-Type: text/plain (or text/event-stream)
Transfer-Encoding: chunked
Connection: keep-alive
```

- At this point, the connection is officially locked open, but no body data has been sent yet. 

### **Step 2: The Async Loop and State Creation**

Your generator function acts as an asynchronous state producer.

1. **The Server Pulls:** The web server (Uvicorn) asks the generator for its first chunk using Python's async iteration protocol (`__anext__()`).  
2. **The Generator Runs:** The code inside your generator runs until it hits an asynchronous operation (like `await db.fetch()` or `await response.read()` from an AI API).  
3. **Control is Yielded:** The generator **pauses** its execution state. It yields control back to the Python Event Loop. While waiting for the database or LLM to respond, the server is completely free to handle requests for *other* users.  
4. **State is Produced:** Once the async operation finishes, the Event Loop wakes your generator back up. The generator resumes, processes the data into a string state, and **yields** it (e.g., `yield "Chunk A"`).

### **Step 3: Chunk Packaging and Dispatch**

Once the generator yields a chunk, FastAPI's underlying engine (Starlette) takes over:

* It measures the byte-length of the string.  
* It formats the chunk into the raw HTTP format: `[Length in Hex]\r\n[Data]\r\n`.  
* It flushes this buffer directly down the TCP socket to the client.

### **Step 4: The Client Processes in Real-Time**

The client's network card receives the TCP packets.

* Because the headers said `chunked` or `text/event-stream`, the client's browser doesn't wait.  
* It reads the chunk, parses it, and immediately makes it available to your Javascript code (e.g., updating a chat UI or appending to a download stream) while the connection is still open.

### **Step 5: Graceful Termination**

This cycle of **Pull \-\> Await \-\>Yield \-\>Send** repeats.

| PULL the server (Uvicorn/FastAPI) explicitly asks the generator for the next chunk only when it is ready to process it.  |
| :---- |

Eventually, the Python generator runs out of items and raises a StopAsyncIteration exception. FastAPI catches this, sends a final 0\\r\\n\\r\\n terminal chunk, and cleanly closes the connection.

---

## Example /chat

![flowchart: client request feeds into graph.astream_events loop which yields status, token, and doc-capture events, then saves messages and yields done][image47]

@router.post("/chat")  
async def chat(  
    requestModel: ChatRequestModel,  
    db: AsyncSession \= Depends(get\_db),  
    current\_user: User \= Depends(getCurrentUser),  
    graph: CompiledStateGraph \= Depends(get\_compiled\_graph)  
):  
    clean\_user\_question \= requestModel.question.strip()  
    init\_state \= AgentState(  
        user\_id\=current\_user.id,  
        knoweledge\_base\_id\=requestModel.knowledge\_base\_id,  
        question\=requestModel.question,  
        chat\_messages\=\[HumanMessage(content\=clean\_user\_question)\]  
    )  
    config \= get\_agent\_config(user\_id\=current\_user.id, knowledge\_base\_id\=requestModel.knowledge\_base\_id)

    async def event\_stream() \-\> AsyncGenerator\[str, None\]:  
        full\_answer \= ""  
        model\_used \= "unknown model"  
        documents \= \[\]  
        input\_tokens \= 0  
        output\_tokens \= 0

        async for event in graph.astream\_events(input\=init\_state, config\=config, version\="v2"):  
            kind \= event\["event"\]  
            node\_name \= event.get("metadata", {}).get("langgraph\_node")

            if kind \== "on\_chain\_start" and event\["name"\] in STATUS\_NODES:  
                yield f"data: {json.dumps({'type': 'status', 'node': event\['name'\]})}\\n\\n"

            elif kind \== "on\_chat\_model\_stream" and node\_name \== "generate":  
                chunk\_content \= event\["data"\]\["chunk"\].content  
                if chunk\_content:  
                    full\_answer \+= chunk\_content  
                    yield f"data: {json.dumps({'type': 'token', 'content': chunk\_content})}\\n\\n"

            elif kind \== "on\_chain\_end" and event\["name"\] in ("retrieve\_docs", "web\_searcher"):  
                documents \= event\["data"\]\["output"\].get("documents", documents)

            elif kind \== "on\_chain\_end" and event\["name"\] \== "generate":  
                output \= event\["data"\]\["output"\] or {}  
                model\_used \= output.get("model\_used", model\_used)  
                ai\_message \= (output.get("chat\_messages") or \[None\])\[\-1\]  
                usage \= getattr(ai\_message, "usage\_metadata", None) or {}  
                input\_tokens \= usage.get("input\_tokens", input\_tokens)  
                output\_tokens \= usage.get("output\_tokens", output\_tokens)

        \# stream finished — persist both turns now that we have the full answer  
        formatted\_source\_str \= "\\n".join(  
            f"Document {doc\_number}: " \+ doc.page\_content for doc\_number, doc in enumerate(documents, start\=1)  
        )

        get\_max\_seq\_num \= select(func.max(AsistantMessage.sequence\_number)).where(  
            AsistantMessage.user\_id \== current\_user.id,  
            AsistantMessage.knowledge\_base\_id \== requestModel.knowledge\_base\_id  
        )  
        max\_seq\_num \= (await db.execute(get\_max\_seq\_num)).scalar() or 0

        new\_user\_msg \= AsistantMessage(  
            user\_id\=current\_user.id,  
            knowledge\_base\_id\=requestModel.knowledge\_base\_id,  
            sequence\_number\=max\_seq\_num \+ 1,  
            role\=RoleEnum.USER,  
            content\=clean\_user\_question,  
        )  
        new\_ai\_msg \= AsistantMessage(  
            user\_id\=current\_user.id,  
            knowledge\_base\_id\=requestModel.knowledge\_base\_id,  
            sequence\_number\=max\_seq\_num \+ 2,  
            role\=RoleEnum.AI,  
            content\=full\_answer,  
            model\=model\_used,  
            prompt\_tokens\=input\_tokens,  
            completion\_tokens\=output\_tokens,  
            sources\=formatted\_source\_str  
        )  
        db.add(new\_user\_msg)  
        db.add(new\_ai\_msg)  
        await db.commit()

        yield f"data: {json.dumps({'type': 'done'})}\\n\\n"

    return StreamingResponse(event\_stream(), media\_type\="text/event-stream")

[image47]: ../images/image47.png
