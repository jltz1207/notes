# Deployment (Cloud)

### **1\. `creating.ipynb` (Start Here)**

* **What it does:** This file introduces how a LangGraph application transitions from a local script into a production-ready container service. It walks you through setting up your configuration files (like `langgraph.json`) and dependencies.  
* **Why first:** You need to learn how to package your graph before you can interact with it over a server.

### **2\. `connecting.ipynb`**

* **What it does:** Once you know how to initialize a deployment, this file teaches you how to use the `langgraph-sdk` inside your Python scripts to remotely connect to it, start conversation threads, and read state data back over the cloud.  
* **Why next:** It treats your graph like a real API backend.

### **3\. `double-texting.ipynb`**

* **What it does:** This covers what happens when a live user sends a second message while your agent is still running a background loop. It teaches you how the server uses options like `enqueue`, `interrupt`, or `reject` to maintain clean data limits.  
* **Why next:** Concurrency control is vital right before building an actual app.

### **4\. `assistant.ipynb` (End Here)**

* **What it does:** This capstone file shows you how to use the "Assistants" configuration feature. It lets you apply completely different backend variations (changing instructions, models, or configurations) to the **same running graph structure** on the fly.  
* **Why last:** It brings together everything you learned from the first three notebooks.

# Docker

## Build Docker Image

| $ cd module-6/deployment $ langgraph build \-t my-image  |
| :---- |

the LangGraph CLI reads a configuration file in your project directory (typically `langgraph.json`) and performs a multi-step build automation pipeline 

```
    [ Your Code Directory ]
   (langgraph.json + graphs + code)
              |
              ▼
+----------------------------+
| langgraph build -t ...     |
+----------------------------+
              | 1. Generates custom Dockerfile
              | 2. Installs dependencies
              | 3. Embeds LangGraph API server
              ▼
   [ Final Docker Image ]
        ("my-image")
```

- **Generates a custom Dockerfile:** It dynamically generates a Dockerfile optimized specifically to run LangGraph architectures efficiently.  
    
- **Installs System and Python Dependencies:** It reads your `requirements.txt` or `pyproject.toml` and installs all packages (like `langchain`, `pydantic`, `psycopg`, etc.) into the container isolation layer.  
    
- **Embeds the LangGraph Server API:** It automatically injects the official LangGraph API server code into the image. This turns your Python graph code into a ready-to-use web service that exposes endpoints like `/threads`, `/runs`, and `/stream`.

---

## Build Docker Container (using yml)

 use the provided docker-compose.yml file to create three separate containers based on the services defined:

* langgraph-redis: Creates a new container using the official Redis image.  
* langgraph-postgres: Creates a new container using the official Postgres image.  
* langgraph-api: Creates a new container using your pre-built image.

docker-compose.yml

```yaml
volumes:
  langgraph-data:
    driver: local
services:
  langgraph-redis:
    image: redis:6
    healthcheck:
      test: redis-cli ping
      interval: 5s
      timeout: 1s
      retries: 5
    ports:
      - "6379:6379"
  langgraph-postgres:
    image: postgres:16
    ports:
      - "5432:5432"
    environment:
      POSTGRES_DB: postgres
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - langgraph-data:/var/lib/postgresql/data
    healthcheck:
      test: pg_isready -U postgres
      start_period: 10s
      timeout: 1s
      retries: 5
      interval: 5s
  langgraph-api:
    image: "my-image"
    ports:
      - "8123:8000"
    depends_on:
      langgraph-redis:
        condition: service_healthy
      langgraph-postgres:
        condition: service_healthy
    environment:
      REDIS_URI: redis://langgraph-redis:6379
      OPENAI_API_KEY: "your_openai_api_key"
      LANGSMITH_API_KEY: "your_langsmith_api_key"
      POSTGRES_URI: postgres://postgres:postgres@langgraph-postgres:5432/postgres?sslmode=disable
```

# Recompile

# Redis Recompile (for checkpointer)

When you use the `langgraph build -t my-image` command, **the LangGraph compiler strips away your local configuration and automatically injects its own production-grade Redis checkpointer for you.** 

## Local Architecture vs Docker Architecture

### Local Architecture

```python
# Your local code:
graph = builder.compile()
```

- Because you didn't pass any checkpointer inside your Python file, it runs completely "stateless" locally—forgetting the chat history the moment the code finishes running.

### Docker Architecture

Conditions Installed Packages:

```
langgraph-checkpoint-redis>=0.1.0
redis>=5.0.0
```

Environment Variables: `-e REDIS_URI="foo"`

when you run `langgraph build` and start the Docker container with `REDIS_URI="foo"`, the LangGraph Cloud/Platform server dynamically **re-compiles** your graph under the hood. It essentially forces your graph to execute like this:

```python
# What the LangGraph Docker server executes behind the scenes for you:
from langgraph.checkpoint.redis import RedisSaver
from redis import Redis

# 1. It extracts your 'REDIS_URI' environment variable
production_redis = Redis.from_url(os.environ["REDIS_URI"])
production_checkpointer = RedisSaver(production_redis)

# 2. It automatically attaches it to YOUR graph definition
graph = builder.compile(checkpointer=production_checkpointer, store=your_postgres_store)
```

---

# Postgres Recompile (for MemoryStore)

When you use the `langgraph build -t my-image` command, **the LangGraph compiler strips away your local configuration and automatically injects its own postgre store**

To make the container automatically inject PostgreSQL for your long-term cross-thread memories (and optionally your short-term checkpointers), you fulfill the same two requirements: 

Conditions Installed Packages:

```
langgraph-checkpoint-postgres>=0.1.0
psycopg[binary]>=3.1.0
```

Environment Variables:

```
-e DATABASE_URI="postgresql://postgres:password@localhost:5432/my_agent_db"
```

```python
# What the Docker container executes behind the scenes by combining your variables:
from langgraph.checkpoint.redis import RedisSaver
from langgraph.store.postgres import PostgresStore
from redis import Redis
from psycopg_pool import ConnectionPool

# 1. Container configures Redis for Short-Term (MessagesState)
redis_client = Redis.from_url(os.environ["REDIS_URI"])
production_checkpointer = RedisSaver(redis_client)

# 2. Container configures Postgres for Long-Term (store.put / store.search)
pg_pool = ConnectionPool(conninfo=os.environ["DATABASE_URI"])
production_store = PostgresStore(pg_pool)
production_store.setup()  # Automatically runs migrations to create tables

# 3. It compiles YOUR clean Python script with BOTH production plumbing pieces
graph = builder.compile(
    checkpointer=production_checkpointer,
    store=production_store
)
```

---

## Magic inside langgraph build 

- langgraph build \=\> create a Docker Image

```
[ Your Python File ]  ──▶  langgraph build  ──▶  [ Docker Image ]
   (The Blueprint)                                (The Complete Factory)
                                                   Contains:
                                                   • Your code
                                                   • Production server engine
                                                   • Database adapters
```

- The Image is Hardcoded to Look for Variables

The server engine built into that image is explicitly programmed to look at the environment variables of whatever machine it is running on.

When you start the image using `docker run` and supply `-e REDIS_URI="..."` and `-e DATABASE_URI="..."`, the server engine inside the image wakes up and executes a startup sequence that looks exactly like this:

```
Docker Container Starts
        |
        ▼
Is REDIS_URI present in env?
├──▶ YES: Instantiate RedisSaver()
        |
        ▼
Is DATABASE_URI present in env?
├──▶ YES: Instantiate PostgresStore()
        |
        ▼
[ Automatically inject both into your Graph ]
```
