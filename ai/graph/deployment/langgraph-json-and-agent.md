# langgraph.json

# langgraph.json

- a manifest for the project  
- the bridge between the python code and the langGraph infra

## What Server can know

- what dependencies to install  
- which variable is your graph  
- where to find your API keys

## Example of langgraph.json

```json
{
  "dependencies": ["."],
  "graphs": {
    "salary_bot": "./agent.py:app"
  },
  "env": ".env",
  "python_version": "3.11",
  "dockerfile_lines": [
    "RUN apt-get update && apt-get install -y libpq-dev"
  ]
}
```

### Breakdown

1. dependencies

   - `["."]` is the most common setting. It tells LangGraph to look at your `pyproject.toml`, `setup.py`, or `requirements.txt` in the current folder and install everything listed there.
   - If you have specific local packages, you can list them here.

2. graphs

   This is the most critical part. It maps a **unique name** to a **specific variable** in your code.
   - **The Key** (`"salary_bot"`): This is the name you will use in the URL or the Client.
   - **The Value** (`"./agent.py:app"`):
     - `./agent.py` is the path to your Python file.
     - `:app` is the name of the variable where you called `builder.compile()`.
     - *Note: If your variable was named `graph`, it would be `./agent.py:graph`.*

3. env

   This points to the file containing your API keys (OpenAI, Anthropic, Tavily).
   - By pointing to `.env`, LangGraph Studio knows to load those keys into the background process so your nodes can actually make LLM calls.

4. python version  
- Optional, but recommended. You can specify `3.11` or `3.12`. If left blank, it defaults to the current stable version supported by LangGraph Cloud. 

5. dockerfile\_lines (Advanced Setup)  
- Sometimes your Python code needs "System Level" tools (like specific database drivers or PDF processing libraries).  
- Since LangGraph runs in a Docker container, you can use this array to run apt-get install commands as the container is being built.

# agent.py

## Structural and Architectural Requirements 

### 1\. Define and Export the graph

The deployment server needs to know exactly which object represents your graph.

- **Compile the Graph**: You must call `builder.compile()` within the script.
- **Naming Convention**: By convention, the compiled graph is often assigned to a variable named `graph` or `app`.
- **Accessible Object**: The variable must be accessible so that the `langgraph.json` configuration file can point to it (e.g., `"graphs": {"agent": "./agent.py:graph"}`).

### 5\. Dependency Management 

Your `agent.py` will likely depend on external libraries (LangChain, OpenAI, etc.).

- **Requirements File**: Ensure all packages used in `agent.py` are listed in a `requirements.txt` or `pyproject.toml` file in the same directory.
- **Environment Variables**: Do not hardcode API keys. Use `os.getenv()` and ensure the keys are configured in your deployment environment (or a `.env` file for local Studio use).

### 6\. The Deployment Architecture

When you deploy, your `agent.py` becomes part of a **3-Tier Architecture**:

1. **API Server**: Receives the request.
2. **Worker**: Executes the Python code in your `agent.py`.
3. **Postgres Database**: Stores the state (checkpoints) so the agent can "remember" the conversation across different API calls.

---

## Load env from .env

```python
# 1. Load environment variables
load_dotenv()
```

---

## Persistence

langgraph API handles persistence itself

- the custom checkpointer must be removed.

# LangSmith UI

## View State

![][image232]

## See the output of the model in TRACE

![][image233]

[image232]: ../images/image232.png
[image233]: ../images/image233.png
