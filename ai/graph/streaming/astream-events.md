# astream\_event

## astream\_events (God Mode)

- shows you the **process** of the entire graph in real-time. 

![][image27]

### 

### astream\_events vs astream

| Feature | astream | astream\_events |
| :---- | :---- | :---- |
| **Primary Level** | **Macro-level output.** Interacts with the final results or step-by-step state changes. | **Micro-level execution.** Hooks into LangChain’s internal callback system. |
| **Output Type** | Emits state payloads or message chunks based on configured modes. | Emits highly structured event dictionaries (StreamEvent) or typed projections (v3). |
| **Configuration** | Needs stream\_mode (e.g., "values", "updates", "messages") to define what to yield. | Emits *everything* by default; controlled using filters (include\_types, exclude\_names). |
| **Complexity** | Simple, clean, and easy to consume. | High-frequency and noisy. Requires filtering out boilerplate events. |
| **Best Used For** | Tracking high-level progress or printing complete node transitions. | Streaming raw LLM tokens, rendering tool execution loaders, or capturing nested subprocesses. |

### \- \- \- \- \- \- \- \-

### Demo Lifecycle with astream\_events

`astream_events` gives you a massive, ultra-granular waterfall of events for **every single micro-action** happening *inside* that node. 

![][image28]

---

## Flow of how the Event Object being transferred

1\. NODE EXECUTION (\`generator\_execution\`)

- The graph routes to your generator node.   
- It encounters line 15: await llm\_with\_tools.ainvoke(messages)

2\. OUTBOUND HTTP STREAM (google-genai & aiohttp)

- The LangChain-Google integration establishes an active HTTP chunked-transfer   connection to Google's Gemini servers.     

3\. GEMINI GENERATION & BACKEND STREAM

- Gemini starts processing. As it generates tokens, its servers push raw JSON chunks back down the open HTTP pipeline.  
* keep the tcp connection opens  
* sends structured data packets formatted as **JSON text strings**   
* data: {"candidates": \[{"content": {"parts": \[{"text": "Hello"}\], "role": "model"}}\], "usageMetadata": {...}} 

4\. THE EVENT LOOP INTERCEPTION (aiohttp.streams)

- \`aiohttp\` reads raw bytes via \`readline()\`. The moment a line arrives, the event loop wakes up the paused \`ainvoke\` task.

\- \- \- \- \- \- \- \- \-

| aiohttp  it is an asynchronous HTTP client/server framework written in Python.  In simple terms, while Python's famous `requests` library is built for traditional, synchronous code, `it` is built specifically for async/await (`asyncio`) workflows.  \- \- \- \- \- \- \- \- \- Event loop it is started the exact moment you launch your server application and runs continuously until the server is shut down.  ![][image29] ![][image30]  |
| :---- |

---

## Event Object (StreamEvent class)

### on\_chat\_model\_stream

![][image31]

### on\_chain\_end

![][image32]

| get the final state ![][image33]  |
| :---- |

\- \- \- \- \- \- \- \-

### How “data” object changes by Event Lifecycle

| Event Suffix | Example Event Name | Contents of data | Why? |
| :---- | :---- | :---- | :---- |
| \_start | on\_chain\_start | {"input": ...} | The component has just fired. It only knows what parameters it received; it has no output or tokens yet. |
| \_stream | on\_chain\_stream  on\_chat\_model\_stream | {"chunk": ...} | The component is actively running. It yields incremental token or output chunks one by one. |
| \_end | on\_chain\_end | {"input": ..., "output": ...} | **The complete package.** The execution is finished. It pairs the original input with the final compiled output in one place for auditing/tracing. |
| \_error | on\_chain\_error | {"input": ..., "error": ...} | The run crashed. It provides the input that caused the crash and the associated exception/traceback. |

### ---

## Event Type 

### 1\. chat models

| Event Type | Triggered When... |
| :---- | :---- |
| on\_chat\_model\_start | The chat model starts executing (receives prompt/messages). |
| on\_chat\_model\_stream | A new chunk (token or tool-call chunk) is streamed from the model. |
| on\_chat\_model\_end | The chat model finishes generating its complete response. |
| on\_chat\_model\_error | The chat model encounters an API or execution error. |

\- \- \- \- \- \- \- \-

### 2\. Chains and Runnables (chain)

*This is the catch-all category. Any LangChain component that is built on LCEL (LangChain Expression Language)—like pipelines, custom functions, parsers, or even entire LangGraph nodes—fires these events.*

| Event Type | Triggered When... |
| :---- | :---- |
| on\_chain\_start | An LCEL pipeline, custom lambda function, or Graph node begins. |
| on\_chain\_stream | A sub-chain or output parser emits chunks of its intermediate output. |
| on\_chain\_end | The entire runnable/chain run completes. END of any runnable |
| on\_chain\_error | An error is raised inside the chain execution. |

\- \- \- \- \- \- \- \-

### **3\. Tools (tool)**

### *Fires when tools defined via @tool decorators, or classes inheriting from BaseTool, are invoked.*

| Event Type | Triggered When... |
| :---- | :---- |
| on\_tool\_start | A tool begins its execution. |
| on\_tool\_stream | The tool yields incremental stream chunks (mainly used in generative or complex tool execution). |
| on\_tool\_end | The tool completes and returns its final output. |
| on\_tool\_error | The tool raises an exception. |

### ---

### Code Example

![][image34]

# astream\_event (advanced)

## Clarification of on\_chain\_events

![][image35]

- everything that inherits from the `Runnable` base class will fire start and end events, (on\_chain\_start / on\_chain\_end)

| Example  1\. 🟩 on\_chain\_start       (Name: "LangGraph" \- The overall container starts) │ ├── 🟦 on\_chain\_start     (Name: "agent\_node" \- The node begins execution) │   │ │   ├── 🟨 on\_prompt\_start  (The internal prompt template formats) │   ├── 🟨 on\_prompt\_end     │   │ │   ├── 🟨 on\_chat\_model\_start (The LLM starts generating) │   │   ├── 🫧 on\_chat\_model\_stream (Token 1\) │   │   ├── 🫧 on\_chat\_model\_stream (Token 2\) │   │   └── 🟨 on\_chat\_model\_end  (The LLM stops generating) │   │ │   └── 🟦 on\_chain\_end   (Name: "agent\_node" \- Node finishes & returns state update) │ └── 🟩 on\_chain\_end       (Name: "LangGraph" \- The complete run finishes)  |
| :---- |

---

## How to Identify a State Update Event 

**Two Criterias:**

1. event \== "on\_chain\_end": This means a specific component has finished executing.  
2. metadata.get("langgraph\_node"): LangGraph injects the active node's name into the event's metadata dictionary. 

| Example  ![][image36] |
| :---- |

[image27]: ../images/image27.png
[image28]: ../images/image28.png
[image29]: ../images/image29.png
[image30]: ../images/image30.png
[image31]: ../images/image31.png
[image32]: ../images/image32.png
[image33]: ../images/image33.png
[image34]: ../images/image34.png
[image35]: ../images/image35.png
[image36]: ../images/image36.png
