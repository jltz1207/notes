---
title: FastAPI 筆記原始 export
aliases: [API.md, FastAPI export]
tags: [python, fastapi]
created: 2026-08-03
related: ["[[code/python/fastapi/overview]]"]
---

# Overview

| Feature | ASP.NET Core (.NET) | FastAPI (Python) | Why it matters for AI |
| :---- | :---- | :---- | :---- |
| **Startup / Entry** | Program.cs / Startup.cs | main.py (instantiating FastAPI()) | Where you initialize your Vector DB and LLM clients. |
| **Middleware** | app.UseMiddleware\<T\>() | @app.middleware("http") | Used for logging AI costs, latency, or API keys. |
| **Input Validation** | Data Annotations (e.g., \[Required\]) | **Pydantic Fields** (e.g., Field(...)) | Ensures the AI doesn't send "None" to a required database field. |
| **Background Tasks** | IHostedService / Hangfire | BackgroundTasks (built-in) | Essential for long-running AI generations (don't make the user wait). |
| **Global Exceptions** | UseExceptionHandler | @app.exception\_handler(Exc) | Catching "LLM Rate Limit" errors and returning clean JSON. |
| **Configuration** | appsettings.json / IOptions\<T\> | pydantic-settings / .env files | Managing sensitive OpenAI/Azure API Keys securely. |
| **Environments** | ASPNETCORE\_ENVIRONMENT | APP\_CONFIG\_MODE (Manual via .env) | Switching between "Local Llama" (Dev) and "GPT-4" (Prod). |
| **Documentation** | Swashbuckle / NSwag | **Auto-generated Swagger** (/docs) | Testing your AI endpoints instantly without a frontend. |

---
# Setup

## Description

uv 

- package manager  
- similar to npm

| Action | Node.js (`npm`) | Python (`uv`) |
| --- | --- | --- |
| **The Command** | `npm install express` | `uv add fastapi` |
| **Manifest Update** | Updates `dependencies` in `package.json` | Updates `dependencies` in `pyproject.toml` |
| **Locking** | Creates/Updates `package-lock.json` | Creates/Updates `uv.lock` |
| **Storage** | Downloads code to `node_modules/` | Downloads code to `.venv/lib/python3.x/site-packages/` |
| **Binary Check** | Checks `npm-shrinkwrap.json` (optional) | Checks cryptographic hashes (always) |

---
## Setup

### \# 1.download uv on web

---
### \# 2\. Initialize the pyproject.toml (Your .csproj)

uv init

---
### \# 3\. Add the Core Dependencies

uv add \-r requirements.txt

---
### \# add Folder Structure

mkdir app, app/api, app/api/v1, app/api/v1/endpoints, app/core, app/db, app/models, app/schemas, app/services, app/tests; new-item app/\_\_init\_\_.py, app/main.py, app/api/\_\_init\_\_.py, app/api/v1/\_\_init\_\_.py, app/api/v1/api.py, app/core/\_\_init\_\_.py, app/core/config.py, app/db/\_\_init\_\_.py, app/db/session.py, app/models/\_\_init\_\_.py, app/schemas/\_\_init\_\_.py, app/services/\_\_init\_\_.py, .env \-ItemType File

---
### START COMMAND

 uv run fastapi dev app/main.py \--app app

---
# Configuration and Environments

## Overview

| Feature | ASP.NET Core (.NET) | FastAPI (Python) |
| :---- | :---- | :---- |
| **Storage** | appsettings.json | .env files |
| **Mapping Class** | public class AzureOptions { ... } | class Settings(BaseSettings): ... |
| **Access Pattern** | IOptions\<AzureOptions\> | get\_settings() Dependency |
| **Validation** | AddOptions\<T\>().Validate(...) | Native Pydantic Validation |

---
## pydantic-settings

Step 1: Create the .env

```ini
# .env
DATABASE_URL=postgresql://user:pass@localhost:5432/vector_db
OPENAI_API_KEY=sk-xxxx...
DEBUG_MODE=true
MAX_AI_RETRIES=3
```

Step 2: Create the Settings Model (The "Options" Class)

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr, HttpUrl

class Settings(BaseSettings):
    # Pydantic validates these types automatically
    database_url: str
    openai_api_key: SecretStr  # SecretStr hides the value in logs/print
    debug_mode: bool = False
    max_ai_retries: int = 3

    # Tell Pydantic to read from the .env file
    model_config = SettingsConfigDict(env_file=".env")

# Global instance (Singleton pattern)
settings = Settings()
```

- Pydantic looks for a match between the environment variable name (`OPENAI_API_KEY`) and your class attribute name (`openai_api_key`). It ignores case by default.

---
## Implementing Environments (Dev vs. Prod)

```python
import os
from functools import lru_cache

@lru_cache() # Caches the settings so we don't re-read the file every time
def get_settings():
    env = os.getenv("APP_ENV", "dev")
    if env == "prod":
        return Settings(_env_file=".env.prod")
    return Settings(_env_file=".env.dev")
```

---
# Package Dependencies

## The "Package Mapping"

### C\# & Python

| Feature | .NET / C\# | Python (Modern 2026\) |
| :---- | :---- | :---- |
| **Package Repository** | NuGet.org | **PyPI** (Python Package Index) |
| **Project File** | MyProject.csproj | **pyproject.toml** |
| **Lock File** | packages.lock.json | **uv.lock** or poetry.lock |
| **CLI Tool** | dotnet add package | **uv add** or pip install |
| **Isolation** | Global Assembly Cache / Local | **Virtual Environments (.venv)** |

---
### Javascript & Python

| Feature | Node.js (JS) | FastAPI (Modern Python) |
| :---- | :---- | :---- |
| **Project Manifest** | package.json | **pyproject.toml** |
| **Lock File** | package-lock.json | **uv.lock** (or poetry.lock) |
| **Dependencies** | "dependencies": { ... } | dependencies \= \[ ... \] |
| **Dev Dependencies** | "devDependencies": { ... } | dev-dependencies \= \[ ... \] |
| **Scripts** | "scripts": { "start": "..." } | \[tool.uv.scripts\] |

---
## why Lock File?

**1. The Problem: "It Works on My Machine"**

In a standard manifest file, you might define a dependency like this:

`fastapi >= 0.115.0` — Manifest provides range

If you install this today, you might get version **0.115.1**. If your colleague in Hong Kong installs it next week, they might get **0.116.0** because it's the "latest" version that fits your rule. If 0.116.0 has a bug, their app breaks while yours works perfectly.

**2. The Solution: Deterministic Builds**

The lock file solves this by recording the **exact version** and the **exact hash** of every single package and its sub-dependencies.

| Feature | Project Manifest (`pyproject.toml`) | Lock File (`uv.lock`) |
| --- | --- | --- |
| **Intent** | High-level (e.g., "I need a database driver"). | Low-level (e.g., "Use version 1.4.2"). |
| **Flexibility** | Ranges allowed (e.g., `^1.0.0`). | **Zero flexibility. Frozen.** |
| **Sub-deps** | Usually hidden. | Lists every "grandchild" dependency. |
| **Security** | None. | Contains **Hashes** to prevent malicious code injection. |

---
## The `pyproject.toml` (Your new `.csproj`)

```toml
[project]
name = "hk-ai-backend"
version = "0.1.0"
dependencies = [
    "fastapi[standard]>=0.115.0",
    "pydantic-settings>=2.4.0",
    "openai>=1.40.0",
    "pgvector>=0.3.0",
]

[tool.uv]
dev-dependencies = [
    "pytest>=8.0.0",
    "httpx>=0.27.0",
]
```

---
## uv (CLI)

**3. The Tool You Must Use:** `uv` **(The "Dotnet CLI" of Python)**

As a C# dev, you will hate standard Python `pip` because it's slow and global. You want `uv`. It's written in Rust and is 10-100x faster than traditional tools.

- **Install a package:** Instead of `dotnet add package OpenAI`, you run:

```bash
uv add openai
```

- **Restore packages:** Instead of `dotnet restore`, you run:

```bash
uv sync
```

- **Run the app:** Instead of `dotnet run`, you run:

```bash
uv run fastapi dev main.py
```

1. **Stop using `pip install` globally:** It's like installing every NuGet package into your Windows System32 folder. Always use a `.venv`.
2. **Commit your `uv.lock`:** Just like `packages.lock.json`, this ensures that every dev in your team (and your production server in HK) uses the exact same version of every library.
3. **Use `uv`:** It provides the "tight" feedback loop you're used to in Visual Studio.

---

.venv (Virtual Environment \~/bin)  
**4. Virtual Environments: The "Local Bin" Concept**

In .NET, your dependencies are usually compiled into your `/bin` folder. In Python, we use a **Virtual Environment** (`.venv`).

- **What it is:** A hidden folder in your project that contains a private copy of the Python interpreter and all your "NuGet" packages.
- **Why:** This prevents "DLL Hell." Project A can use FastAPI 0.100 while Project B uses FastAPI 0.115 on the same machine without conflict.

---
# lifespan

## lifespan

- **lifespan** is a FastAPI feature that lets you define code that runs **once at startup and once at shutdown** of the entire application — not per-request

**FastAPI will:**

* Call `lifespan(app)` when the server boots  
* Run everything **before** `yield` as startup logic  
* Run everything **after** `yield` as shutdown logic  
* Keep the app serving requests **at** the `yield`

**why never ends?**

```python
# FastAPI does something like this internally:
async with lifespan(app):
    await serve_requests_forever()  # <-- blocks here until Ctrl+C
# exits here only when serve_requests_forever() finishes
```

**flow:** 

1. reach “async with lifespan(app)  
2. first yield  
3. second yield  
4. await serve\_requests\_forever() \# until shut down  
5. shut down  
6. runs remaining code (after yield)

---
### Example

**client.py**  
@asynccontextmanager  
async def checkpointer\_lifespan():  
    global \_saver  
    clean\_url \= settings.DATABASE\_URL.replace("postgresql+psycopg://", "postgresql://")  
    async with AsyncPostgresSaver.from\_conn\_string(clean\_url) as saver:  
        await saver.setup()  
        \_saver \= saver  
        yield  
        \_saver \= None

- when start up, runs til **yield**  
- when shut down, resume from **yield**

**main.py**  
@asynccontextmanager  
async def lifespan(app: FastAPI):  
    async with checkpointer\_lifespan():  
        yield

app \= FastAPI(openapi\_tags\=tags\_metadata, lifespan\=lifespan)

---
### Two yield operation

```text
FastAPI enters lifespan(app)
|
├── lifespan() hits:  async with checkpointer_lifespan()
|       |
|       └── checkpointer_lifespan() runs startup:
|               - opens DB connection
|               - saver.setup()
|               - _saver = saver
|               - hits yield  <-- PAUSES here, hands control back to lifespan()
|
├── lifespan() resumes, hits its own yield
|       |
|       └── PAUSES here, hands control back to FastAPI
|
|   === APP IS LIVE, SERVING REQUESTS ===
|
├── FastAPI shuts down, resumes lifespan() after its yield
|
├── lifespan() exits  async with checkpointer_lifespan()
|       |
|       └── checkpointer_lifespan() resumes after its yield:
|               - _saver = None
|               - DB connection closes
|
└── done
```

---
# Dependency Injection (DI)

## Three Ways to Use Objects from Other Files

### Method A: Simple Import

- use a standard Python **`import`**. You don't need `Depends` for this.

```python
# app/api/users.py
from app.schemas.user import UserCreate  # Standard Import

@router.post("/")
def create(payload: UserCreate): # Use it directly as a type hint
    return payload
```

---
### Method B: Dependency Injection

- use **`Depends`** when the object needs to "do something" or "setup something" before the route starts.  
- **Use for:** Database sessions, Auth checks, fetching a "Current User" from a database.  
- **C\# Equivalent:** Constructor Injection in a Controller.

---
### Method C: Global Singletons

- **Use for:** Shared clients like an OpenAI client or a Redis cache that doesn't change per request

```python
# app/core/ai_client.py
client = OpenAI(api_key="...")

# app/api/ai.py
from app.core.ai_client import client # Use the same instance everywhere
```

---
### Method D: Static class

---
## When To Use DI

You should use `Depends` instead of a simple import in these three scenarios:

1. **Request Lifecycle:** If the object needs to be **created at the start** of a request and **closed at the end** (like a Database connection).
2. **Logic Execution:** If you need to run code before the route (like checking if a JWT token is valid).
3. **Testing/Mocking:** If you want to easily swap a "Real Email Service" for a "Mock Email Service" during unit testing (FastAPI allows you to override dependencies easily).

---
## Dependency Injection (DI)

In C\#, you are used to the Constructor Injection pattern and the IServiceCollection (e.g., services.AddScoped\<IMyService, MyService\>()).

FastAPI takes a different, more functional approach. Instead of a central container that "pushes" dependencies into classes, FastAPI uses a Depends() system that "pulls" dependencies directly into your API route functions.

In FastAPI, there is no central container that holds object instances globally. Instead, the "Storage" of dependencies happens in two distinct phases: Startup Discovery and Per-Request Execution.

**1. Startup: The "Blueprint" Phase**

When your app starts up, FastAPI doesn't just wait for requests. It uses Python's `inspect` library to look at every route.

- **Discovery:** It scans the `Depends()` markers in your function signatures.
- **Graph Building:** It builds a **Directed Acyclic Graph** (DAG). If Route A depends on Service B, and Service B depends on DB Connection C, FastAPI maps this hierarchy once and stores it in the memory of the `APIRoute` object.
- **Validation:** It pre-compiles the validation logic. If your dependency expects an `int`, FastAPI "bakes" that requirement into the route's execution plan.

**2. Runtime: The "Per-Request Cache"**

This is the most important part for a backend engineer. By default, FastAPI uses a **Request-Scoped Cache**.

- **How it works:** When a request hits `/ask-ai`, FastAPI looks at its "Blueprint." If three different sub-dependencies all require `get_settings()`, FastAPI calls `get_settings()` **exactly once**.
- **Storage Location:** It stores the resulting object in a temporary internal dictionary that exists **only for the duration of that specific HTTP request**.
- **Cleanup:** Once the response is sent, the dictionary is cleared, and any dependencies using `yield` (like a DB session) are closed.

  **C# Comparison:** This is exactly like a **Scoped Service** in ASP.NET Core. The "cache" ensures that `get_settings()` behaves like a singleton *within a single request* but stays isolated from other users.

(DAG)  
![DAG 範例：a 指向 b、c、d、e；b 指向 d；c 指向 d、e；d 指向 e，沒有循環](images/image16.png)

---

| Concept | ASP.NET Core | FastAPI |
| :---- | :---- | :---- |
| **Storage Strategy** | Central IoC Container | Per-Route Graph \+ Request Cache |
| **Lifetime: Scoped** | AddScoped\<T\> | Depends(get\_t, use\_cache=True) |
| **Lifetime: Transient** | AddTransient\<T\> | Depends(get\_t, use\_cache=False) |
| **Lifetime: Singleton** | AddSingleton\<T\> | app.state or Global module variables |

---
## Simple Example

**Step 1: Define the "Provider" function**

```python
from openai import OpenAI
from .config import get_settings

def get_ai_client():
    settings = get_settings()
    # Returns the initialized client
    return OpenAI(api_key=settings.openai_api_key.get_secret_value())
```

**Step 2: Inject into the Route**

```python
from fastapi import FastAPI, Depends

app = FastAPI()

@app.post("/ask-ai")
async def ask_question(
    prompt: str,
    ai_client: OpenAI = Depends(get_ai_client) # Injection happens here
):
    response = ai_client.chat.completions.create(...)
    return {"answer": response.choices[0].message.content}
```

- prompt (from request)  
- ai\_client (from di)

---
## LifeTime (Scoped vs Transient)

### **Scoped** (default)

- async def route(db \= Depends(get\_db, use\_cache \=True)  
- async def route(db \= Depends(get\_db)

* Shares one instance across the entire HTTP request lifecycle. 

```text
[ HTTP Request Begins ]
              |
    ---------------------
    v                   v
[ AuthService ]     [ PaymentService ]
    |  (Needs DB)       |  (Needs DB)
    v                   v
[ get_db() -> Connection_A ]     [ (Re-uses Cached Connection_A) ]
    ---------------------
              v
       [ Run Endpoint Logic ]
              |
       [ HTTP Request Ends ]  ---> [ Connection_A.close() runs once ]
```

```python
# --- 3. Sub-dependencies that consume the DB Session ---
def get_user_service(db: DatabaseConnection = Depends(get_db_session), use_cache=True)):
    # This service performs user-related DB operations
    db.execute_query("SELECT * FROM users WHERE id = 1")
    return "User: Alice"

def get_payment_service(db: DatabaseConnection = Depends(get_db_session, use_cache=T...)):
    # This service performs payment-related DB operations
    db.execute_query("UPDATE payments SET status = 'success'")
    return "Payment: Successful"

# --- 4. The Endpoint ---
@app.get("/checkout")
def checkout(
    user = Depends(get_user_service),
    payment = Depends(get_payment_service),
    # We can even inject the DB directly into the endpoint as well!
    db: DatabaseConnection = Depends(get_db_session, use_cache=True)
):
    db.execute_query("COMMIT TRANSACTION")
    return {
        "status": "completed",
        "user": user,
        "payment": payment,
        "shared_connection_id": db.connection_id
    }
```

| One Lifecycle: Even though three different things (the `UserService`, the `PaymentService`, and the endpoint itself) asked for `get_db_session`, FastAPI only executed the `get_db_session` generator once.  Transaction Safety: Because they all shared `DB-Conn-a3f12b`, you can run a safe transaction where everything either succeeds together, or gets rolled back together.  |
| :---- |

---
### Transient

- async def route(db \= Depends(get\_db, use\_cache \= False)

* Instantiates a fresh copy every single time the dependency is called. 

```text
[ HTTP Request Begins ]
              |
    ---------------------
    v                   v
[ AuthService ]     [ PaymentService ]
    |  (Needs DB)       |  (Needs DB)
    v                   v
[ get_db() -> Connection_A ]     [ get_db() -> Connection_B ]
    ---------------------
              v
       [ Run Endpoint Logic ]
              |
       [ HTTP Request Ends ]  ---> [ Connection_A AND Connection_B close ]
```

---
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

---
# Folder Structure

hk-ai-backend/  
├── .env                  \# Secrets (git-ignored)  
├── .gitignore  
├── pyproject.toml        \# The "package.json" / ".csproj"  
├── uv.lock               \# The "package-lock.json"  
├── README.md  
├── alembic/              \# Entity Framework Migrations equivalent  
├── app/                  \# Main Source Code (The "src" folder)  
│   ├── \_\_init\_\_.py  
│   ├── main.py           \# Entry point (Program.cs)  
│   ├── api/              \# Controllers / Routing Layer  
│   │   ├── \_\_init\_\_.py  
│   │   ├── v1/           \# Versioning  
│   │   │   ├── api.py    \# Main router assembly  
│   │   │   └── endpoints/\# Individual Route files  
│   │   │       ├── users.py  
│   │   │       └── ai\_tasks.py  
│   ├── core/             \# Global Config & Security  
│   │   ├── config.py     \# Pydantic Settings  
│   │   └── security.py   \# JWT & Hashing logic  
│   ├── db/               \# Data Access Layer  
│   │   ├── session.py    \# DB Connection / Engine  
│   │   └── base.py       \# Base class for Models  
│   ├── schemas/           \#  Pydantic Models (DTOs)  
│   │   ├── user.py  
│   │   └── document.py  
│   ├── models/          \# Database Entities (EF Entities)  
│   │   ├── user.py  
│   │   └── token.py  
│   ├── services/         \# Business Logic Layer  
│   │   ├── ai\_service.py \# LLM / Vector DB logic  
│   │   └── user\_service.py  
│   └── tests/            \# Unit & Integration Tests  
└── scripts/              \# Helper scripts (data seeding, etc.)  

---
### Key Component Breakdown

1. `app/api/` (The Controllers)

In C#, you use `[Route("api/[controller]")]`. In FastAPI, we use **APIRouter**. Each file in `endpoints/` acts as a Controller. You import them into `v1/api.py` to create a clean versioned tree.

2. `app/schemas/` **vs** `app/models/`

This is the most important distinction for a C# dev:

- **Models:** These are your **Database Entities** (e.g., SQLAlchemy or SQLModel). They represent how data looks in Postgres.
- **Schemas:** These are your **DTOs** (Pydantic). They represent how data looks in the JSON request/response. This prevents over-posting attacks and hides sensitive DB fields.

3. `app/services/` (The Business Logic)

Don't put AI logic (like calling OpenAI or RAG) inside the route functions. Put them in **Services**. This makes your code testable and keeps your "Controllers" thin.

4. `app/core/config.py`

This is where your `BaseSettings` (Topic 3) live. It reads your `.env` and provides a single source of truth for your OpenAI keys and DB URLs.

---
# \_\_init\_\_.py

## Definition

**\_\_init\_\_.py** is the "Passport" for your folders. It tells the Python interpreter: *"This folder isn't just a collection of random files; it is a **Package** that can be imported."*

---
## What does it actually do?

### A. The Package Marker (Primary Role)

When you try to run `from app.api import users`, Python first looks into the `app` folder. If it doesn't find `__init__.py`, it might treat the folder as a "Namespace Package" (which has different rules) or refuse to see it as an importable module entirely.

> **Rule of Thumb:** Every folder in your `app/` directory should have an `__init__.py` file (even if it's empty) to ensure your imports work consistently.

---
### B. The Initialization Script

The code inside `__init__.py` runs **automatically** the very first time anyone imports that package.

* **C\# Analogy:** It’s like a **Static Constructor** for an entire folder.  
* **Use Case:** If you have a `db/` folder, you might put a `print("Database Layer Initialized")` in its `__init__.py`.

---
# Router(API)

## Folder Structure

```text
    ├── api/               # Controllers / Routing Layer
    │   ├── __init__.py
    │   ├── v1/            # Versioning
    │   │   ├── api.py     # Main router assembly
    │   │   └── endpoints/ # Individual Route files
    │   │       ├── users.py
    │   │       └── ai_tasks.py
```

---
## Key Concept to Master

**1. Routing: The "Navigation" Layer**

In FastAPI, routing is more than just URL paths; it's about how you organize your "AI Skills" into logical groups.

**Key Concepts to Master:**

- **Path & Query Parameters:** *Path:* `/users/{user_id}` (Specific resource).
  - *Query:* `/users?limit=10` (Filtering/Pagination).
- **APIRouter (The "Controller" Split):** How to use `app.include_router()` to prevent a 2,000-line `main.py`.
- **Tags & Metadata:** How to use the `tags=["AI"]` parameter so your Swagger UI (OpenAPI) stays organized for your frontend teammates.
- **Status Codes:** Learning when to return a `201 Created` vs. a `200 OK` using the `status_code` parameter in your decorator.

---
## include\_router()

### app.include\_router()

-  break routes into smaller files and "plug" them into the main application using `app.include_router()`.


(main.py)  
```python
app = FastAPI()

# Include the routers with prefixes and tags
app.include_router(
    users.router,
    prefix="/users",
    tags=["Users"]
)
```

-  import the routers and register them. This is the **Routing Assembly** phase.

(api.py)  
```python
api_router = APIRouter()
api_router.include_router(users.router, prefix="/users", tags=["Users"])
```

- allows you to take a group of routes defined in a separate file (a sub-router) and plug them into a larger router or the main application.

---
### v1

- **The `v1` Solution:** You keep the old logic at `/v1/users` and put the new, improved logic at `/v2/users`. This gives your users time to migrate without their apps breaking.

---
## Tags and Metadata

They are the tools you use to transform a functional API into a professional, well-documented product. They primarily control how your API is presented in the auto-generated **Swagger UI**

Think of Tags as your "Folder Dividers" and Metadata as the "Labels and Descriptions" that tell users what the folders contain.

---
### Tags: The Organizer

- group related endpoints together  
- visual difference  
  ![Swagger UI 的 Users 區塊：GET /api/v1/users/（Get Users）和 GET /api/v1/users/info（Getinfo）](images/image28.png)

```python
# app/api/v1/endpoints/users.py
router = APIRouter(tags=["Users"]) # Everything in this file is now 'Tagged' as Users

@router.get("/")
async def get_users():
    return {"message": "All users"}
```

```python
api_router.include_router(users.router, prefix="/users", tags=["Users"])
```

---
### Metadata: The Detailed Context

- allows adding rich descriptions, summaries, and external links to your API. You can define metadata for the **entire app** or for **specific tags**

```python
tags_metadata = [
    {
        "name": "Users",
        "description": "Operations with **Users**. The *login* logic is also handled here.",
    },
    {
        "name": "AI",
        "description": "Powerful AI processing endpoints.",
        "externalDocs": {
            "description": "Learn more about our AI Model",
            "url": "https://openai.com",
        },
    },
]

app = FastAPI(openapi_tags=tags_metadata)
```

**Visual Difference:**  
**![Swagger UI 的 AI tag：旁邊有描述 Powerful AI processing endpoints. 和連結 Learn more about our AI Model](images/image32.png)**  

---
# Example

## `api.py` (The "Main Router Assembly")

This file is the **central hub**. Its only job is to import all the mini-routers from the `endpoints/` folder and "stitch" them together into one big versioned router.  
```python
from fastapi import APIRouter
from app.api.v1.endpoints import users, ai_tasks

# This is the "Master Router" for Version 1
api_router = APIRouter()

# We "Include" the sub-routers and give them a prefix (URL path)
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(ai_tasks.router, prefix="/ai", tags=["AI Engineering"])
```

\-

---
## Endpoints/ (The "Individual Controllers")

Example (`app/api/v1/endpoints/users.py`):

```python
from fastapi import APIRouter

# This is Like [Route("users")]
router = APIRouter()

@router.get("/")
async def get_users():
    return [{"user": "John Doe"}]

@router.post("/create")
async def create_user():
    return {"message": "User created"}
```

\-

---
## Connection (In [`main.py`](http://main.py))

\# app/main.py  
from fastapi import FastAPI  
from app.api import users, items  \# Import your modules

app \= FastAPI()

\# Include the routers with prefixes and tags  
app.include\_router(  
    users.router,   
    prefix="/users",   
    tags=\["Users"\]  
)

app.include\_router(  
    items.router,   
    prefix="/items",   
    tags=\["Items"\]  
)

@app.get("/")  
async def root():  
    return {"message": "Main Entry Point"}

---
## Query parameters

- url: http://127.0.0.1:8000/api/v1/users/info?id=1\&value=data  
- 

@router.get("/info")  
async def getInfo(  
    id:int \= 0,  
    value:str | None \= None  
):  
    return {"id": id, "value": value}  

---
## Status code

### raise HTTPException(...)

In a normal function, you use `return` to send data back. But when something goes wrong (like a user not being found), you don't want to return data—you want to **interrupt the entire process** and jump straight to the error response.  
```python
# 1. Client asks for User 99
# 2. Code checks DB... not found.
raise HTTPException(status_code=404, detail="Not Found")

# 3. Everything below this line is CANCELLED.
# 4. Client receives:
#    HTTP/1.1 404 Not Found
#    { "detail": "User with ID 99 was not found" }
```

**Flow**  
1. **Immediate Stop:** Python stops executing the current function immediately. Any code written *after* the `raise` line will **never** run.
2. **Bubble Up:** The exception "bubbles up" through your layers of code (Services -> Routers) until it hits the **FastAPI Exception Handler**.
3. **JSON Transformation:** FastAPI catches that specific `HTTPException` object and converts it into a standardized JSON response.
4. **Network Response:** The server sends a raw HTTP packet to the browser/client with the 404 status code and your `detail` message in the body.

Success Status Code  
```python
from fastapi import APIRouter, status
from app.schemas.user import UserCreate, UserResponse

router = APIRouter()

# 201 Created: Standard for successful POST requests
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
async def create_user(user_in: UserCreate):
    return {"id": 1, "email": user_in.email, "status": "active"}

# 204 No Content: Standard for successful DELETE requests
@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int):
    # Logic to delete from DB goes here
    return None
```

---
### Error Status Code

- 404

```python
@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int):
    user_exists = False # Mocking a database check

    if not user_exists:
        # 404 Not Found: Resource doesn't exist
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} was not found"
        )

    return {"id": user_id, "email": "jason@hk-tech.com"}
```

- status\_code=status.HTTP\_500\_INTERNAL\_SERVER\_ERROR,  
- status\_code=status.HTTP\_401\_UNAUTHORIZED	

---
# config (.env)

## core/config.py

- split up env to .env.prod & .env.dev  
- centralizes all app configuration, making it easy to switch databases or environments.

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
import os

class Settings(BaseSettings):
    # Database - PostgreSQL (URL-encode special chars in password: @ - %40)
    DATABASE_URL: str = "postgresql://postgres:P%40sssword@localhost:5432/AsistAi"

    # Optional: JWT secret, etc.
    SECRET_KEY: str = "a-string-secret-at-least-256-bits-long"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # ChromaDB settings
    CHROMA_PERSIST_DIRECTORY: str = "./chroma_data"
    CHROMA_COLLECTION_NAME: str = "users_knowledge"

    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_API_KEY: str = ""

    model_config = SettingsConfigDict(env_file=None)

app_env = os.getenv("APP_ENV", "dev")

if app_env == "prod":
    settings = Settings(_env_file=".env.prod")  # docker
else:
    settings = Settings(_env_file=".env.dev")  # local
```

\_env\_file (argument)

- comes from **BaseSettings**  
- passing a configuration argument to **BaseSettings.\_\_int\_\_**

can’t comment out keys \-\> keys have to match with .env’s

| Run的時候 | Docker yml |
| :---- | :---- |
| <pre># 🟢 想要跑 Dev 環境：<br>$env:APP_ENV="dev"; python main.py<br><br># 🚀 想要跑 Prod 環境：<br>$env:APP_ENV="prod"; python main.py</pre> | <pre>services:<br>  asist_ai_api:<br>    image: asist_ai:v1<br>    environment:<br>      - APP_ENV=dev  # 灌入</pre> |

---
## Priority

| priority | description | code/cmd |
| :---- | :---- | :---- |
| 1 | 手動直接傳入  | Settings(\_env\_file=”.env”) , Settings(DATABASE\_URL="postgresql://tester:Pass111@localhost:5432/TestDB") |
| 2 | 由 Linux、Windows 或 Docker environment: 灌進去的變數 | <pre># 1. 先在作業系統記憶體裡寫入變數<br>$env:DATABASE_URL="postgresql://docker_user:Pass222@prod-server:5432/ProdDB"<br><br># 2. 執行程式<br>python main.py</pre> |
| 3  (沒有1&2，就無敵） | .env file  |  |
| 4 | python variable | <pre>from pydantic_settings import BaseSettings<br><br>class Settings(BaseSettings):<br>    # Database - PostgreSQL (URL-encode special chars in password: @ = %40)<br>    DATABASE_URL: str = "postgresql://postgres:P%40ssw0rd@localhost:5432/AsistAi<br><br>    # Optional: JWT secret, etc.<br>    SECRET_KEY: str = "a-string-secret-at-least-256-bits-long"<br>    ALGORITHM: str = "HS256"</pre>|

---
## Why BaseSettings from pydantic?

- Inherantance to BaseSettubgs  
- BaseSettings has a custom \_\_init\_\_ method that performs a "Scanning Phase":  
  1. **System Scan:** It looks at `os.environ` (your computer's global variables).
  2. **File Scan:** It looks for the `.env` file you defined in `Config`.
  3. **Merging:** It merges them. If `DATABASE_URL` is in your `.env` and also in your code, it **overwrites** the code's value with the `.env` value.

---
### Pydantic’s Pros

| Feature | `.env` Only | `config.py` |
| :---- | :---- | :---- |
| Type Validation | ❌ | ✅ |
| IDE Autocomplete | ❌ | ✅ |
| Default Values | ❌ | ✅ |
| Error Messages | ❌ (vague) | ✅ (clear) |
| Documentation | ❌ | ✅ |

(A) Automatic .env Loading

- It automatically looks for a file named `.env`  
- It reads the keys (like `DATABASE_URL`).  
- If it finds them in `.env`, it uses those values.  
- If it **doesn't** find them, it falls back to your defaults (like `"sqlite:///./test.db"`)

(B) Type Validation 

- allows type like int instead of just string in .env  
- .env always strings

---
# SQLAlchemy ORM Setup (Explaination)

## Database Entity/Database Schema

In the `models/` folder, you define the **Database Schema**. 

- These classes represent your tables in PostgreSQL or SQL Server.  
    
  ```text
      ├── models/         # Database Entities (EF Entities)
      │   ├── user.py
      │   └── document.py
  ```

---
## SQLAlchemy ORM Setup

```text
├── db/              # Data Access Layer
│   ├── session.py   # DB Connection / Engine
│   └── base.py      # Base class for Models
```

---
### db/session.py (SQLAlchemy version 2.0)

from sqlalchemy import create\_engine  
from sqlalchemy.orm import sessionmaker, Session  
from sqlalchemy.ext.declarative import declarative\_base

SQLALCHEMY\_DATABASE\_URL \= "sqlite:///./test.db"

\# CHANGE HERE: Add 'future=True'  
engine \= create\_engine(  
    SQLALCHEMY\_DATABASE\_URL,   
    connect\_args={"check\_same\_thread": False}, \# Specific for SQLite  
    echo=True,                                 \# Optional: Logs all SQL to your terminal  
    future=True                                \# Forces SQLAlchemy 2.0 behaviors  
)

\# This remains the same  
SessionLocal \= sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base \= declarative\_base()

\# Your dependency for FastAPI  
def get\_db():  
    db \= SessionLocal()  
    try:  
        yield db  
    finally:  
        db.close()

- **Engine**: Manages database connections and SQL execution  
- **SessionLocal**: Factory for creating database sessions (like database cursors)  
- **Base**: Parent class that all table models inherit from  
- **get\_db()**: FastAPI dependency that provides a clean database session per request

---
### schemas/user.py

from sqlalchemy import Column, Integer, String, Boolean, DateTime  
from sqlalchemy.sql import func  
from app.models import Base

class User(Base):  
    \_\_tablename\_\_ \= "users"

    id \= Column(Integer, primary\_key\=True, index\=True)  
    email \= Column(String, unique\=True, index\=True, nullable\=False)  
    first\_name \= Column(String, nullable\=True)  
    last\_name \= Column(String, nullable\=True)  
    full\_name \= Column(String, nullable\=True)  
    hashed\_password \= Column(String, nullable\=False)  
    is\_active \= Column(Boolean, default\=True)  
    created\_at \= Column(DateTime(timezone\=True), server\_default\=func.now())  
    updated\_at \= Column(DateTime(timezone\=True), onupdate\=func.now())

- create a users table in database

#### Enum

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.sql import func
from app.models import Base
import enum

class OTPType(enum.Enum):
    LOGIN = "LOGIN"
    PASSWORD_RESET = "PASSWORD_RESET"
    PAYROLL_VIEW = "PAYROLL_VIEW"

class Otp_verification(Base):
    __tablename__ = "Otp_verifications"

    id = Column(Integer, primary_key=True, index=True)
    userId = Column(String, nullable=False)
    code = Column(String, nullable=False)
    type = Column(Enum(OTPType), nullable=False, default=OTPType.LOGIN)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

#### Enum in Pydantic

```python
import enum

class OTPType(str, enum.Enum):  # Inheriting from 'str' is the "Pro Tip"
    LOGIN = "LOGIN"
    PASSWORD_RESET = "PASSWORD_RESET"
    PAYROLL_VIEW = "PAYROLL_VIEW"
```

Why `(str, enum.Enum)`? By inheriting from `str`, Pydantic and FastAPI will treat it as a string automatically when serializing to JSON. This prevents "Object is not JSON serializable" errors.
```python
from pydantic import BaseModel, Field

class OTPCreate(BaseModel):
    email: str
    # Use the Enum class here!
    type: OTPType = OTPType.LOGIN
```

---
# Run and Debug

1. Python: Select Interpreter \=\> `.\.venv\Scripts\python.exe`  
2. "create a launch.json file" \=\> Python \=\> FastApi  
3. Automatically generate a file  
   ```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Python: FastAPI",
            "type": "python",
            "request": "launch",
            "module": "uvicorn",
            "args": [
                "main:app", // Replace 'main' with your filename (e.g., app:app)
                "--reload"
            ],
            "jinja": true
        }
    ]
}
```

---
## main:app

- is a pointer that tells the server where to find the application code  
- `main`: This refers to the Python **module** (the file). Uvicorn looks for a file named `main.py` in your current directory.

  `:`: This is the separator between the file and the object inside it.

  `app`: This is the specific **variable** inside `main.py` that holds your FastAPI instance.

\~\~\~

```text
LoginFastapi/            <-- You are here in your terminal
├── .venv/
├── pyproject.toml
├── app/                 <-- This is a "Package"
│   ├── __init__.py
│   ├── main.py          <-- This is the "Module"
│   └── models.py
```

- In this case, app.main:app is needed

---
# SQLite (temp)

## SQLite

- tables will be created once “`Base.metadata.create_all(bind=engine)`” in [**main.py**](http://main.py)  
- use SQLite Viewer to view data

---
# JWT (Dependency Approach)

## First Approach: Security Dependencies

- dependencies approach  
- **Cons:** need pass dependencies in every request

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jose # Use python-jose for JWT

# 1. Define where to find the token (the 'Authorization: Bearer' header)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        # 2. Decode the JWT
        payload = jose.jwt.decode(token, "SECRET_KEY", algorithms=["HS256"])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except jose.JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")

# 3. Use it in any route
@app.get("/users/me")
def read_user_me(current_user: str = Depends(get_current_user)):
    return {"user": current_user}
```

---
# Setup

## 1\. uv add "python-jose\[cryptography\]"

---
## 2\. createToken function (jwtService)

from datetime import datetime, timedelta, timezone  
from jose import jwt  
from core import settings 

class JwtService:  
    @staticmethod  
    def create\_token(payload: dict) \-\> str:  
         
        to\_encode \= payload.copy()  
        expire \= datetime.now(timezone.utc) \+ timedelta(minutes=settings.ACCESS\_TOKEN\_EXPIRE\_MINUTES)  
        to\_encode.update({"exp": expire})  
        return jwt.encode(to\_encode, settings.SECRET\_KEY, algorithm=settings.ALGORITHM)

jwt\_service \= JwtService()

---
## 3\. get\_current\_user function

- handles subsequent request after login  
- extract token from request header

---
### **First Approach: Security Dependencies (RECOMMEND)**

from datetime import datetime, timedelta, timezone  
from fastapi import FastAPI, Depends, HTTPException, status  
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm  
from jose import JWTError, jwt  
from database import get\_db \# Assuming you have a get\_db dependency

oauth2\_scheme \= OAuth2PasswordBearer(tokenUrl="token")

SECRET\_KEY \= "your-super-secret-key-change-me"   
ALGORITHM \= "HS256"

async def get\_current\_user(token: str \= Depends(oauth2\_scheme), db:Session \= Depends(get\_db)):  
    credentials\_exception \= HTTPException(  
        status\_code=status.HTTP\_401\_UNAUTHORIZED,  
        detail="Could not validate credentials",  
        headers={"WWW-Authenticate": "Bearer"},  
    )  
    try:  
        payload \= jwt.decode(token, SECRET\_KEY, algorithms=\[ALGORITHM\])  
        payloadEmail: str \= payload.get("sub")  
        if payloadEmail is None:  
            raise credentials\_exception  
    except JWTError:  
        raise credentials\_exception  
      
    user \= db.execute(select(User).where(User.email \== payloadEmail)).scalars().first()  
      
    return user

- dependencies approach  
- **2. It creates the "Lock" Icon in Swagger Docs**

  The `tokenUrl="token"` part is specifically for the interactive documentation (`/docs`).
  - **The "Authorize" Button:** It adds a button at the top of your Swagger page.
  - **The Login Flow:** When you click that button and enter a username/password, the browser will send a `POST` request to the URL you defined (`/token`) to get the JWT.
  - **Automatic Storage:** Once you "log in" through the docs, Swagger will automatically attach that token to every future request you make through the UI.
- **oauth2\_scheme**: Whenever a route uses this dependency, look at the incoming request's headers. Find the one named `Authorization`, make sure it starts with `Bearer` , and give me the string that comes after it.	  
* **Input**: Authorization: Bearer abc123xyz  
* **Output**: abc123xyz

---
## 4\. Routes

from datetime import datetime, timedelta, timezone  
from fastapi import FastAPI, Depends, HTTPException, status  
from app.services import OAuth2PasswordBearer  
from jose import JWTError, jwt  
from passlib.context import CryptContext  
from pydantic import BaseModel  
from app.jwtService import JwtService

@app.post("/token")  
async def login(loginModel: UserLogin, db: Session \= Depends(get\_db)):  
      
   …  
  \# after success  
   jwtToken \= JwtService.createToken({"sub": loginModel.email})  
      
    return {  
        "jwtToken ": jwtToken ,   
        "token\_type": "bearer"  
    }

\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#\#

@app.get("/users/me")  
async def read\_users\_me(current\_user: dict \= Depends(get\_current\_user)):  
    """  
    A protected route that requires a valid JWT.  
    """  
    return {"message": "Success\!", "user": current\_user}

---
# Middleware

---
# Middleware

- is a function that runs for every single request beforereaching path operation

---
## Lifecycle

When a request hits your FastAPI server, it follows this exact sequence:

1. **Request Phase:** The middleware receives the raw request. It can modify headers, check for specific cookies, or log the incoming IP address.
2. **Next Call:** The middleware calls `call_next(request)`. This passes the request deeper into the app (either to the next middleware or to your actual route logic).
3. **Processing:** Your route function (e.g., `@app.get("/")`) does its work and generates a response.
4. **Response Phase:** The response travels back *through* the middleware. The middleware can now modify the response (like adding custom security headers or timing the execution) before the user sees it.

---
## Structure

```python
import time
from fastapi import Request, FastAPI

app = FastAPI()

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    # --- BEFORE the route runs ---
    start_time = time.time()

    # Send the request to the route
    response = await call_next(request)

    # --- AFTER the route runs ---
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.4f}s"

    return response
```

---
## Middleware vs. Dependencies

| Feature | Middleware | Dependencies (`Depends`) |
| --- | --- | --- |
| **Scope** | Runs for **every** request. | Runs only for **specific** routes. |
| **Control** | Global and broad. | Granular and specific. |
| **Complexity** | Harder to access DB or specific route logic. | Easy access to DB, Auth, and path parameters. |
| **Response** | Can easily modify the outgoing Response object. | Not designed to modify the Response object directly. |

---
## CORS Middleware

- predefined by fastapi

from fastapi.middleware.cors import CORSMiddleware

app \= FastAPI()

origins \= \[  
    "http://localhost:3000",  \# Your React/Frontend URL  
    "https://yourdomain.com",  
\]

app.add\_middleware(  
    CORSMiddleware,  
    allow\_origins=origins,  
    allow\_credentials=True,  
    allow\_methods=\["\*"\],  
    allow\_headers=\["\*"\],  
)

---
# highlighted function

user \= dict(username="jose", age=25)  
user \= {“username”: “jose”, “age”: 25}

- to py dictionary

---
# request

## pass request (without pydantic model)

```python
@app.post("/upload-raw")
async def upload_raw(request: Request):
    binary_data = await request.body()
    # Now you can save 'binary_data' using the 'wb' mode we talked about
    return {"size": len(binary_data)}
```

---
## request properties

### request.base\_url

from fastapi import APIRouter, Depends, HTTPException, Request

@router.post("/login", response\_model \= UserDto)  
async def login(loginModel: LoginModel, request:Request, db:Session \= Depends(get\_db)):

---
### Keys

- request.base\_url: accessing the **server** host (“[http://127.0.0.1:8000/](http://127.0.0.1:8000/)”)

---
### request.client

```python
@app.get("/who-am-i")
async def get_ip(request: Request):
    client_host = request.client.host
    client_port = request.client.port

    return {
        "client_ip": client_host,
        "client_port": client_port
    }
```

---
# File

## Steps for setup

### 1\. Image Folder

from fastapi.staticfiles import StaticFiles  
from fastapi import FastAPI

app \= FastAPI()  
app.mount("/images", StaticFiles(directory="app/static/images"), name="images")

- “/images” \=\> **url subfolder**  
- “app/static/images” \=\> relative path from **starting point (webapi)**  
- Access via: [http://localhost:8000/images/profile.jpg](http://localhost:8000/images/profile.jpg)

---
### 2\. handle request

- form-data (including image file)  
- support by **FastAPI 0.113.0+**

#### (A) form-data

**Input**  
| Key | Value | Type |
| :---- | :---- | :---- |
| `username` | jason_dev | Text |
| `email` | jason@example.com | Text |
| `otp_type` | LOGIN | Text |
| `avatar` | [Select your image file] | File |

**Sol 1\) Pydantic \+ File**  
```python
from typing import Annotated
from pydantic import BaseModel
from fastapi import FastAPI, Form, File, UploadFile

class UserProfile(BaseModel):
    username: str
    email: str
    otp_type: str  # You could use the Enum we made here!

@app.post("/upload profile")
async def profile_upload(
    # 'Annotated' tells FastAPI to extract this from the Form
    profile_data: Annotated[UserProfile, Form()],
    # Files are still usually handled as separate parameters
    avatar: UploadFile = File(...)
):
    # Process the file using the shutil logic we wrote
    return {"user": profile_data.username, "file_received": avatar.filename}
```

- wrap form fields into **Pydantic Model**

**Sol 2\) Pydantic**  
```python
class UserProfile(BaseModel):
    username: str
    email: str
    otp_type: str
    # The file is now a part of the model!
    avatar: UploadFile

@app.post("/upload-profile")
async def profile_upload(
    # One parameter to rule them all
    data: Annotated[UserProfile, Form()]
):
    # Access the file through the model
    filename = data.avatar.filename
    content = await data.avatar.read()

    return {
        "username": data.username,
        "filename": filename,
        "byte_count": len(content)
    }
```

---
#### (B) Upload data

from fastapi import UploadFile

async def create\_profile(  
    data:UploadFile  
):

**or** 

```python
@app.post("/upload-raw")
async def upload_raw(request: Request):
    binary_data = await request.body()
    # Now you can save 'binary_data' using the 'wb' mode we talked about
    return {"size": len(binary_data)}
```

---
## 3\. handle file

```python
from fastapi  import UploadFile
from typing import Optional
from pathlib import Path
import shutil
class OtherService:
  @staticmethod
  async def uploadImage(file:UploadFile, folder: str, name: Optional[str]):
    try:
      if not file:
        return None
      currentPath = str(Path(__file__).resolve())
      base_path = currentPath.split("services")[0]
      print(base_path)
      target_dir = Path(base_path) / "static" / "images" / folder
      target_dir.mkdir(parents=True, exist_ok=True)

      fileExtension = file.filename.split(".")[-1]
      fileName = f"{name}.{fileExtension}" if name else file.filename
      file_path = base_path / fileName
      # save to disk
      with open(file_path, "wb") as buffer:
        shutil.copy(file.file, buffer)
      return str(file_path)
    except:
      print("Internal Error in uploadImage")
      return None
```

- library used: pathlib, shutil

---
# UploadFile & bytes

## Fastapi File Handling

Fastapi offers two ways to receive files: `bytes` (using `File()`) and `UploadFile`. You almost always want to use `UploadFile` because it is much more efficient and feature-rich.  

---
### bytes

```python
@router.post("/upload", response_model=DocumentUploadResponse)
async def uploadDocument(file: UploadFile = File(...), knowledge_base_id: str = Form(...), db:Session = D
# validation by pydantic

# check bytes
# check extension, inside [pdf,docx]
try:
    metadata = {
        "knowledge_base_id": knowledge_base_id
    }
    allowed_extension = ["pdf", "md", "docx"]
    file_ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if file_ext not in allowed_extension:
        raise HTTPException(status_code=400, detail="File extension not allowed.")

    file_bytes = await file.read()
    if len(file_bytes) > 10 * 1024 * 1024: # 10 MB
        raise HTTPException(status_code=400, detail="File size is too large. Limit: 10MB.")
```

```python
from fastapi import FastAPI, File

app = FastAPI()

@app.post("/filesize/")
async def get_file_size(file: bytes = File(...)):
    # 'file' is just a standard Python bytes object here
    file_size = len(file)

    return {
        "file_size": file_size,
        "message": "File received entirely in memory!"
    }
```

---
### UploadFile

---
## Comparison

- summary: UploadFile superiors, because it is much more efficient and feature-rich


| Feature | `bytes` (`File`) | `UploadFile` |
| :---- | :---- | :---- |
| **Storage** | Read entirely into memory. | Stored in **memory** up to a limit, then automatically spilled to **disk**. |
| **File Size** | Risk of crashing the server on large files (OOM). | Great for **large files** (videos, heavy PDFs, images). |
| **Metadata** | No access to filename or content type directly. | Easy access to **filename**, **content-type**, etc. |
| **API style** | Acts like raw data. | Acts like a standard **Python file-like object**. |

---
# Bytes vs Stream

## Bytes vs Stream

### Bytes

- In-Memory  
* The entire payload is transferred and loaded into the server's RAM before your code can even start interacting with it.


- Use **Bytes** when the data is small, and you need to inspect, modify, or pass the *whole* thing around instantly (like a small JSON string or a user avatar) 

\[ Client \] \====( Entire 100MB File )====\> \[ Server RAM \] \====\> \[ Your Code Processes It \] 

```python
# The 'data' variable holds all 50 Megabytes right now
@app.post("/bytes")
async def process_bytes(data: bytes = File(...)):
    print(type(data)) # <class 'bytes'>
    return {"length": len(data)}
```

---
### Stream

- chunked/Flowing  
* The data is broken into tiny, manageable pieces (chunks). Your code starts processing the first chunk while the second chunk is still traveling over the network.


- Use a **Stream** whenever you are dealing with files of unknown sizes, large assets (videos, audio, heavy PDFs), or real-time data data feeds.   
  


\[ Client \] \===(chunk 3)=== (chunk 2)=== (chunk 1)===\> \[ Your Code Processes Chunk 1 \]  
                                                    				  \[ Server RAM stays empty/low \]

```python
@app.post("/stream")
async def process_stream(file: UploadFile = File(...)):
    # We read 1024 bytes (1 KB) at a time, keeping RAM footprint tiny
    while chunk := await file.read(1024):
        process_chunk_logic(chunk)

    await file.close()
```

---
## Comparison

| Feature | Bytes (`File()`) | Stream (`UploadFile` / Buffers) |
| :---- | :---- | :---- |
| **Memory Blueprint** | High & Spiky. Takes up RAM equal to the exact size of the data. | Low & Flat. Only takes up enough RAM to hold the current chunk. |
| **Processing Start** | Delayed. You must wait for the *entire* transfer to finish. | Immediate. You can process data as soon as the first chunk arrives. |
| **Size Limitations** | Strict. Limited by your server's available hardware RAM. | Infinite. Can handle gigabytes or terabytes of data effortlessly. |
| **Data Type** | A static immutable/mutable sequence of integers (0-255). | An active, open connection/pointer you read from over time. |

---
## Handling 

- two ways to access blob

---
## (A) Bytes

- raw binary data  
- used up ram

- **Option A: `await file.read()`**
  - **The Return Object:** `<class 'bytes'>`
  - **What it is:** A raw, immutable sequence of binary data.
  - **Analogy:** It is like a **frozen ice block**. The data is all there, but it is "frozen" in memory. You cannot "seek" (move back and forth) through it without re-processing it.
  - **Code Example:**

```python
contents = await file.read()
print(type(contents)) # Output: <class 'bytes'>
print(len(contents))  # Output: 1048576 (if the file is 1MB)
```

—

---
## (B) File-like object

- handle/pointer to the data

- **The Return Object:** `<class 'tempfile.SpooledTemporaryFile'>` (or a `_io.BytesIO` wrapper).
  - **What it is:** A File-Like Object. It is a "pointer" or a "handle" to the data.
  - **Analogy:** It is like a **running faucet**. The data isn't all in the bucket (RAM) yet; the object just knows how to "pour" the data out when you ask for it.
  - **Key Capabilities:** It has methods like `.read()`, `.write()`, and critically `.seek()`.
  - **Code Example:**

```python
file_handle = file.file
print(type(file_handle)) # Output: <class 'tempfile.SpooledTemporaryFile'>
# You can move the 'playhead' to the start of the file
file_handle.seek(0)
```

---
# File(...) Form(...)

## …

The `...` is Python's built-in `Ellipsis` object — it's FastAPI's way of saying **"this field is required, no default."** 

---

Content-Type: application/json → BaseModel / Body()   
Content-Type: multipart/form-data → Form() \+ File()   
Content-Type: application/x-www-form-urlencoded → Form() (no files) 

---
### Example

```python
@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),                     # required file field
    knowledge_base_id: str = Form(...),                # required form field
    title: str = Form(...),                            # required form field
    description: str | None = Form(None),              # optional, defaults to None
    is_public: bool = Form(False),                      # optional, defaults to False
):
```

---
# static class vs singleton

**1. The Static Class (The "Utility Toolbox")**

A static class is a collection of functions that don't need to "remember" anything. They take an input, perform a calculation, and return an output.

- **When to use it:** For stateless helpers, math, or string formatting.
- **AI Assistant Example:** Your `chunker.py`.
  - The `RecursiveCharacterTextSplitter` logic doesn't need to stay "alive" or hold a connection. You just pass it text, and it gives you chunks back.

```python
class ChunkerUtils:
    @staticmethod
    def clean_text(text: str) -> str:
        # Simple transformation, no state held
        return text.strip().lower()
```

**2. The Singleton (The "Living Service")**

A Singleton is a single instance of a class that is shared across your entire application. It is created once and stays "alive" in memory.

- **When to use it:** When you have a resource that is expensive to open, needs to maintain a connection, or holds a "state" (like a cache).
- **AI Assistant Example:** Your `VectorStoreService` or `LLMManager`.
  - Opening a connection to **ChromaDB** or initializing **Gemini** takes time and resources. You want one "Manager" to handle all requests so you don't overwhelm the database or hit rate limits by opening 100 connections.

| Feature | Static Class | Singleton |
| --- | --- | --- |
| **State** | **Stateless.** It doesn't remember previous calls. | **Stateful.** It maintains connections or data. |
| **Memory** | Functions live in the namespace. | The object lives in the "Heap" memory. |
| **Initialization** | Not required. Just call `Class.method()`. | Created on the first call (Lazy loading). |
| **Testing** | Harder to "Mock" in tests. | Easy to replace with a "Mock" service. |
| **Polymorphism** | Cannot implement interfaces easily. | Can inherit from other classes (e.g., `BaseService`). |

---
# when to use singleton

**Use a singleton when:**

* The thing you're wrapping is an expensive, external resource — a database connection pool, an HTTP client session, a Chroma client, a Redis connection.  
* It costs real time or memory to set up, so creating a fresh one per request would exhaust connection limits or waste cycles reconnecting.  
* It's documented as safe to share concurrently (thread-safe), which is the precondition that makes sharing it safe rather than a source of race conditions.

**Avoid a singleton when:**

* The class holds business logic rather than a scarce resource — like `CollectionManager`, which is just naming/lookup/deletion logic on top of the shared client, not a connection itself.  
* It makes testing harder, since you can't swap in a mock without fighting global state that persists across test runs (the fact that `client.py` needed a `reset_client_cache()` function just to work around this is itself a sign the singleton is adding friction).  
* It hides a dependency that should be explicit. A constructor parameter like `CollectionManager(client=...)` tells you what it needs just from the signature; a hidden global lookup doesn't.  
* You might plausibly want more than one differently-configured instance at once — multiple backends for different environments, per-test overrides, multi-region setups. A singleton forecloses that early, and unwinding it later is a bigger refactor than injecting the dependency would've been from the start.

---
# singleton (Race Condition)

## State vs Stateless

### State

- Race Condition happens  
- If User A and User B call the singleton at the exact same millisecond to update a variable, they will overwrite each other's data, leading to unpredictable bugs 

---
### Stateless

- Multiple threads can execute the same method at the same time without interfering with each other  
- No Race Conditions

---
## Strategy against Race Condition

1. keep it stateless (Best practice)  
2. Locking/Synchronization  
3. Thread-Safe Collections 

---
## Example Code (Race Condition)

class store\_indexer:  
    def \_\_init\_\_(self):  
        self.collections \= Collection\_manager()

    def add\_documents(self, docs: list\[Document\], user\_id: str, metadata: dict | None \= None):  
        metadata \= metadata or {}  
        user\_collection \= self.collections.get\_or\_create\_collection(user\_id)  
        user\_collection.add\_documents(\[Document(page\_content \= doc.page\_content, metadata\= metadata | doc.metadata) for doc in docs\])  
     
    def query(self, query: str, user\_id: str):  
        user\_collection \= self.collections.get\_or\_create\_collection(user\_id)  
        user\_collection.query

@lru\_cache(maxsize\=1)  
def get\_vector\_store\_indexer() \-\> store\_indexer:  
    return store\_indexer()

---
### Explanation

- lru\_cache(maxisize=1) \=\> makes it become a singleton  
* must return same store\_index()

---
### Fix

1. Lock  
     
2.
