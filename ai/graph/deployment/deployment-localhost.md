# Deployment (Localhost)

# Deployment

- transform from script running into a production API  
- In the LangChain ecosystem, this is handled by **LangGraph Cloud** (integrated into LangSmith) 

---

## Goal

- From Function to Endpoint   
  turns your `app = builder.compile()` into a **REST API URL**   
  (e.g., `https://my-salary-bot.langchain.app/v1/invoke`). 

![][image217]

---

## Deployment Architecture

**Environment**

- **API Server:** Handles the incoming requests from your website  
- **Worker:** The actual Python engine that runs your nodes.  
- **Postgres Database:** The "Checkpoint" storage that keeps track of every message and variable.

---

## Deploy Flow

![][image218]

---

## Interacting with Deployed Graph

Once deployed, you don't use **app.invoke()** anymore. You use a client. LangChain provides a JavaScript/TypeScript client and a Python client to talk to your new API.

![][image219]

| using the `@langchain/langgraph-sdk` is highly recommended over raw HTTP requests for three main reasons: Streaming, Types, and State Management.  |
| :---- |

# Localhost

## langgraph dev

- command to host in localhost


![][image220]  
---

## "Hybrid" architecture in localhost

### 1\. The API “Local Machine”

- It lives at [http://localhost:2024](http://localhost:2024)  
- full access to **agent.py** code, your .env secrets, and local PostgreSQL database

### 2\. The UI (LangSmith’s Servers)

- web app hosted by LangChain (at \[smith.langchain.com/studio\](https://smith.langchain.com/studio)


![][image221]

### HTTP Flow

![][image222]

---

## Why Studio？

**`langgraph dev`** turns your script into a **Service**. It allows you to:

* **Visualize:** See the path the agent took.  
* **Time Travel:** Click on an old checkpoint in the UI and "fork" the conversation.  
* **Edit:** Manually change a variable in the DB through a nice interface and see how the agent reacts.

# Struture & Steps

## Directory Structure

![][image223]

- typically, named with **studio**

---

## Flow (Hosting in localhost)

**uv add "langgraph-cli\[inmem\]"**  
**uv add "langgraph-cli\[inmem\]" \--upgrade**

1. Configure `langgraph.json`   
     
2. prepare .env (environment variables)

3. verify python code  
- Ensure your **agent.py** file exports a compiled graph (e.g., graph \= builder.compile())

4. running the development server  
- cd path/to/your/studio 

langgraph dev 

5. Accessing the Studio UI  
   1. Copy the URL (e.g., `https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024`)   
   2. Open it in your browser to interact with your graph visually 

[image217]: ../images/image217.png
[image218]: ../images/image218.png
[image219]: ../images/image219.png
[image220]: ../images/image220.png
[image221]: ../images/image221.png
[image222]: ../images/image222.png
[image223]: ../images/image223.png
