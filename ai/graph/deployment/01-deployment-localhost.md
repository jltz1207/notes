# Deployment (Localhost)

# Deployment

- transform from script running into a production API  
- In the LangChain ecosystem, this is handled by **LangGraph Cloud** (integrated into LangSmith) 

---

## Goal

- From Function to Endpoint   
  turns your `app = builder.compile()` into a **REST API URL**   
  (e.g., `https://my-salary-bot.langchain.app/v1/invoke`). 

1. **Support Multiple Users:** The server handles thousands of `thread_id`s simultaneously.
2. **Scalability:** If 100 people use your bot at once, LangGraph Cloud spawns the necessary resources.
3. **Persistence by Default:** Your state is automatically saved to a high-performance database (Postgres) instead of just your RAM.

---

## Deployment Architecture

**Environment**

- **API Server:** Handles the incoming requests from your website  
- **Worker:** The actual Python engine that runs your nodes.  
- **Postgres Database:** The "Checkpoint" storage that keeps track of every message and variable.

---

## Deploy Flow

**A. The Configuration (`langgraph.json`)**

You've already seen this for the Studio, but it's the same file used for deployment. It tells the cloud which file to run.

**B. The GitHub Connection**

You push your code to a GitHub repository. You then log into the **LangSmith Dashboard**, go to the "Deployments" tab, and point it to that GitHub repo.

**C. The Environment Variables**

In the LangSmith UI, you add your `OPENAI_API_KEY`, `TAVILY_API_KEY`, or any database credentials. LangGraph Cloud injects these securely.

---

## Interacting with Deployed Graph

Once deployed, you don't use **app.invoke()** anymore. You use a client. LangChain provides a JavaScript/TypeScript client and a Python client to talk to your new API.

```javascript
import { Client } from "@langchain/langgraph-sdk";

const client = new Client({ url: "https://my-salary-bot.langchain.app" });

// Start a conversation
const result = await client.runs.stream(
  "thread-123", // The thread_id
  "my_agent",   // The graph name from langgraph.json
  { input: { messages: [{ role: "user", content: "Hi!" }] } }
);
```

| using the `@langchain/langgraph-sdk` is highly recommended over raw HTTP requests for three main reasons: Streaming, Types, and State Management.  |
| :---- |

# Localhost

## langgraph dev

- command to host in localhost

When you run `langgraph dev`, your local machine becomes a host. It starts a **local web server** (usually on port 2024). This server does two things:

- **Exposes an API:** it creates endpoints that allow you to send messages, inspect threads, and update state via HTTP requests.
- **Connects to the UI:** It provides the "backend" for the LangGraph Studio web interface.

---

## "Hybrid" architecture in localhost

### 1\. The API "Local Machine"

- It lives at [http://localhost:2024](http://localhost:2024)  
- full access to **agent.py** code, your .env secrets, and local PostgreSQL database

### 2\. The UI (LangSmith's Servers)

- web app hosted by LangChain (at \[smith.langchain.com/studio\](https://smith.langchain.com/studio)

- **The "Remote Control" Analogy:** Think of the LangSmith Studio website as a **remote control**.
- **The Connection:** When you open that website, it asks, "Where is your local API?" You (or the URL parameters) tell it `http://localhost:2024`.
- **Communication:** Your **browser** acts as the bridge. The LangSmith website sends instructions to your browser, and your browser sends them to your local API.

### HTTP Flow

1. **You click "Run"** on the LangSmith website.
2. **The Website** sends a command to your **Browser**.
3. **Your Browser** sends a POST request to `http://localhost:2024/runs`.
4. **Local API** executes `agent.py`, talks to **Postgres**, and calls **OpenAI**.
5. **Local API** streams the response back to your **Browser**.
6. **The Website** updates the graph visualization in real-time.

---

## Why Studio？

**`langgraph dev`** turns your script into a **Service**. It allows you to:

* **Visualize:** See the path the agent took.  
* **Time Travel:** Click on an old checkpoint in the UI and "fork" the conversation.  
* **Edit:** Manually change a variable in the DB through a nice interface and see how the agent reacts.

# Struture & Steps

## Directory Structure

```
my-project/
├── studio/
│   ├── langgraph.json      <-- The configuration file
│   ├── agent.py             <-- Your LangGraph code
│   ├── requirements.txt     <-- Python dependencies
│   └── .env                 <-- Environment variables
```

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

