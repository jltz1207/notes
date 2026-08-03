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

![][image234]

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

![][image235]

# Recompile

# Redis Recompile (for checkpointer)

When you use the `langgraph build -t my-image` command, **the LangGraph compiler strips away your local configuration and automatically injects its own production-grade Redis checkpointer for you.** 

## Local Architecture vs Docker Architecture

### Local Architecture

![][image236]

- Because you didn't pass any checkpointer inside your Python file, it runs completely "stateless" locally—forgetting the chat history the moment the code finishes running.

### Docker Architecture

| Conditions Installed Packages ![][image237] Environment Variables  \-e REDIS\_URI="foo"   |
| :---- |

when you run `langgraph build` and start the Docker container with `REDIS_URI="foo"`, the LangGraph Cloud/Platform server dynamically **re-compiles** your graph under the hood. It essentially forces your graph to execute like this:

![][image238]

---

# Postgres Recompile (for MemoryStore)

When you use the `langgraph build -t my-image` command, **the LangGraph compiler strips away your local configuration and automatically injects its own postgre store**

To make the container automatically inject PostgreSQL for your long-term cross-thread memories (and optionally your short-term checkpointers), you fulfill the same two requirements: 

| Conditions Installed Packages ![][image239] Environment Variables  ![][image240]  |
| :---- |

![][image241]

---

## Magic inside langgraph build 

- langgraph build \=\> create a Docker Image

![][image242]

- The Image is Hardcoded to Look for Variables  
  ![][image243]

[image234]: ../images/image234.png
[image235]: ../images/image235.png
[image236]: ../images/image236.png
[image237]: ../images/image237.png
[image238]: ../images/image238.png
[image239]: ../images/image239.png
[image240]: ../images/image240.png
[image241]: ../images/image241.png
[image242]: ../images/image242.png
[image243]: ../images/image243.png
