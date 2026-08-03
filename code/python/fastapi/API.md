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

### \# 2\. Initialize the pyproject.toml (Your .csproj)

uv init

### \# 3\. Add the Core Dependencies

uv add \-r requirements.txt

### \# add Folder Structure

mkdir app, app/api, app/api/v1, app/api/v1/endpoints, app/core, app/db, app/models, app/schemas, app/services, app/tests; new-item app/\_\_init\_\_.py, app/main.py, app/api/\_\_init\_\_.py, app/api/v1/\_\_init\_\_.py, app/api/v1/api.py, app/core/\_\_init\_\_.py, app/core/config.py, app/db/\_\_init\_\_.py, app/db/session.py, app/models/\_\_init\_\_.py, app/schemas/\_\_init\_\_.py, app/services/\_\_init\_\_.py, .env \-ItemType File

### START COMMAND

 uv run fastapi dev app/main.py \--app app

# Configuration and Environments

## Overview

| Feature | ASP.NET Core (.NET) | FastAPI (Python) |
| :---- | :---- | :---- |
| **Storage** | appsettings.json | .env files |
| **Mapping Class** | public class AzureOptions { ... } | class Settings(BaseSettings): ... |
| **Access Pattern** | IOptions\<AzureOptions\> | get\_settings() Dependency |
| **Validation** | AddOptions\<T\>().Validate(...) | Native Pydantic Validation |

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

### Method B: Dependency Injection

- use **`Depends`** when the object needs to "do something" or "setup something" before the route starts.  
- **Use for:** Database sessions, Auth checks, fetching a "Current User" from a database.  
- **C\# Equivalent:** Constructor Injection in a Controller.

### Method C: Global Singletons

- **Use for:** Shared clients like an OpenAI client or a Redis cache that doesn't change per request

```python
# app/core/ai_client.py
client = OpenAI(api_key="...")

# app/api/ai.py
from app.core.ai_client import client # Use the same instance everywhere
```

### Method D: Static class

## ---

## When To Use DI

You should use `Depends` instead of a simple import in these three scenarios:

1. **Request Lifecycle:** If the object needs to be **created at the start** of a request and **closed at the end** (like a Database connection).
2. **Logic Execution:** If you need to run code before the route (like checking if a JWT token is valid).
3. **Testing/Mocking:** If you want to easily swap a "Real Email Service" for a "Mock Email Service" during unit testing (FastAPI allows you to override dependencies easily).

## ---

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
![][image16]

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

\- \- \- \- \- \- \- \- \- \- \- \- \- \-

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

## Comparison

| Concept | C\# (.NET) | Python (FastAPI) |
| :---- | :---- | :---- |
| **Non-blocking Method** | async Task\<T\> | async def |
| **Wait for Result** | await | await |
| **Multiple Tasks** | Task.WhenAll() | asyncio.gather() |
| **Yielding Multiple** | IAsyncEnumerable\<T\> | **Asynchronous Generators** (async yield) |
| **Background Work** | Task.Run() | BackgroundTasks (FastAPI Built-in) |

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

## 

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

# \_\_init\_\_.py

## Definition

**\_\_init\_\_.py** is the "Passport" for your folders. It tells the Python interpreter: *"This folder isn't just a collection of random files; it is a **Package** that can be imported."*

## What does it actually do?

### A. The Package Marker (Primary Role)

When you try to run `from app.api import users`, Python first looks into the `app` folder. If it doesn't find `__init__.py`, it might treat the folder as a "Namespace Package" (which has different rules) or refuse to see it as an importable module entirely.

> **Rule of Thumb:** Every folder in your `app/` directory should have an `__init__.py` file (even if it's empty) to ensure your imports work consistently.

### B. The Initialization Script

The code inside `__init__.py` runs **automatically** the very first time anyone imports that package.

* **C\# Analogy:** It’s like a **Static Constructor** for an entire folder.  
* **Use Case:** If you have a `db/` folder, you might put a `print("Database Layer Initialized")` in its `__init__.py`.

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

### Tags: The Organizer

- group related endpoints together  
- visual difference  
  ![][image28]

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
**![][image32]**  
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

## 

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

## 3\. get\_current\_user function

- handles subsequent request after login  
- extract token from request header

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

# Middleware

- is a function that runs for every single request beforereaching path operation

## Lifecycle

When a request hits your FastAPI server, it follows this exact sequence:

1. **Request Phase:** The middleware receives the raw request. It can modify headers, check for specific cookies, or log the incoming IP address.
2. **Next Call:** The middleware calls `call_next(request)`. This passes the request deeper into the app (either to the next middleware or to your actual route logic).
3. **Processing:** Your route function (e.g., `@app.get("/")`) does its work and generates a response.
4. **Response Phase:** The response travels back *through* the middleware. The middleware can now modify the response (like adding custom security headers or timing the execution) before the user sees it.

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

## Middleware vs. Dependencies

| Feature | Middleware | Dependencies (`Depends`) |
| --- | --- | --- |
| **Scope** | Runs for **every** request. | Runs only for **specific** routes. |
| **Control** | Global and broad. | Granular and specific. |
| **Complexity** | Harder to access DB or specific route logic. | Easy access to DB, Auth, and path parameters. |
| **Response** | Can easily modify the outgoing Response object. | Not designed to modify the Response object directly. |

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

# highlighted function

user \= dict(username="jose", age=25)  
user \= {“username”: “jose”, “age”: 25}

- to py dictionary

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

## 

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

## ---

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

# UploadFile & bytes

## Fastapi File Handling

Fastapi offers two ways to receive files: `bytes` (using `File()`) and `UploadFile`. You almost always want to use `UploadFile` because it is much more efficient and feature-rich.  
 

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

## ---

## Handling 

- two ways to access blob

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

# singleton (Race Condition)

## State vs Stateless

### State

- Race Condition happens  
- If User A and User B call the singleton at the exact same millisecond to update a variable, they will overwrite each other's data, leading to unpredictable bugs 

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

### Explanation

- lru\_cache(maxisize=1) \=\> makes it become a singleton  
* must return same store\_index()

### Fix

1. Lock  
     
2. 


[image16]: <data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAOwAAAFDCAIAAAC2jHXMAAB1dElEQVR4Xux9B3xVVbr9/83Mm3HG8fmcN/ObsaAIooAUkRaaVCmhS+9FpIuAYgFBlA6iIEgTUEFp0qQK0qVKB6mBhJYQAgTSbjvtv+63cg43J4Aht0Dgrh9eT+7d7ey99rfXt/c++/w/I4wwcjj+n/2LMMLIaQiTOIwcjzCJw8jxCJM4jByPMInDyPEIkziMHI8wicPI8QiTOIwcjzCJw8jxCJM4jByPMIlvCUXgdrs1gaqq+BPf6wKn05mcnHzy5MmDBw9u3LhxqWDt2rWbNm06dOjQmTNnHA6HKkBctwmXy2WlE0agECbxLQHygW3gK5iHC3yCl/gS3+Di+PHjW7Zs6d+/f8eOHUuWLPnPf/7z3//+d9GiRStUqPD666+PGDFi//79CQkJSUlJHo8H4ZECeI9k8Qk22zMLww+ESXxLkMHgHG0n6AjyXblypUePHuXKlStTpky7du1WrFgBKh87duzcuXNnz56FYT5y5Ai+WbhwYZMmTfLly/faa6/t3LmTJpnGmMnaMwvDD4RJfEuQah5BamoqrOmFCxeGDBlStmzZZs2azZ07F2TF9/iVwgMgWRESXN+wYcP777/fVDBhwgSqC9pjXNgzC8MPhEl8S0A/pKWlgaOwwbj47LPPatasCfFw7do1iIqUlBQKXKpeQ0iPwJQKuMYFPhFx0aJFLVu2hElGHwDp8T0+7ZmF4QfCJL4lyEIwdevWra1bt4b1/emnn0BosBbWlBaaNtWSB5TRlmaw3EFQeebMmS+99NJbb72FX+Pj4zPkFIZ/CJM4HZl1KvhHTfzGG2/kz59/8+bNEAngNJlKD88Wi9/wJ/7JmQ3QPTY2Fsa4SJEikM7JycmGMB4BaMjDQtkfhEmcjsx0pJwYNmwYRO3atWvxJ+XvTel7UzCYIjMbiAv6zp49u0SJEvPmzWN0qhGGtEcOI8sIkzgdvjQi+ZKTk2CGS5cuvWrVKlANLKQ8yAaJkQ40NCLGxMQ8//zz6BXw8wxTsdijhXGHCJM4HRaZdBnigYsXL06cOHHo0KGwx9YsBHmZReZZgSmUkwXgcaNGjb766isky5/CcsJPhEmcDnJIFxUr02XKmDFjcuXKdfToUXzDFQpL7GYRZLBHFjsQnY4geHz8+PGqVatOnjwZCdIkQ2/cUcph+CJM4gywSAzCNWnSpHDhwnDmaJg5oWaPcFtYJIYhh5yg0b18+TL+rFevXosWLbj8EbbEfiJM4hsgg7nIDGP58ssvHzhwgFNpsMQ3JZnmNtKSdEU3PIaRqrrchuL0eAxQHf/wlTeG5lHculwxfarqSZMmQRxfuHCBJE5PzRwEaPJVWeSz8lVlts63GOwkhPXlA4gwiW+ArhuH+EWLFtWuXTs2NpZf4vPmRFEMTyo+DKehX1PTUnVXkiPN0Lzfe79ScYX/FNKZbGMWS5curVChwrlz565fv879FarM6BHkqyJLgPiJWVnF48jAL60oVokeQIRJ7IUuC2wA+QFuderUCcbSl0MkmW8UIDXF43EZaaqSZDguq9cSlWsuIZvuEX673G7FrRma7mM0ScTz58/Dt1u1atUbb7xRsmRJELps2bKvvvpq/fr1O3fuPGrUqC+//HLt2rXbtm2Dtb569Sq4TlorInUU8RR5YaVsle1BQ5jEXtD60v5BsEJLtGzZcsWKFYbYP4axSHyDj8IcRTWSVccl9Wq8lpBoXEsxUuHEebzUNWBJXYpbNW6YWAsJCQkLFy4cP348cpkwYQJYO3DgwL59+3bs2BFC/LnnnnvhhRdKly7dvHlz9CWUB6QHj1FIRoe8gf2myNHMKT/9QeVxmMTp0MUDU2X7zsqVK2vVqgXq6OaKGgNYIa0xHabbqSl7T++bu2XevG3zNkdtPuc45/YSW1cUr5KAClGgKnQ7z5KTk3/55Rf4dmlpafD5mAvTREe6du1afHz8oUOHDh48OHXq1MjIyKJFi0ZERLRu3Ro65MSJE0gB5URESmpfHltZPDgIk/gGFFmVAGAaixcvDpPsK0Atcug+myJS3KlnEs58MO79T2YNHjpvSGTPmu0GtD17/Xyq5nSrmkfkMJSsl6EZl0gQFwQtU6YMv6cDp4p6oUJgFigDyqPJfiNIi1mzZrVr165GjRqNGzeeM2fOzp070QfYAXypbN3RA4IwidOhy7oDzBtoMW7cuBIlSpBMpAgDWCEtErsN97Hzx1bsWXbMc+SsEdNtbJfyLcsdiz+RpKaCxKousxRqBjvJREDW/fv3FyxYkC4jMs2cCy/cPjvo8SXM84wZMypVqoQOAPW8ZcsWiGbN3M5BHvPCinXfI0zidGgyBUFNPH/+/GrVqmFA14XZVgASiyzxyK7LFCX5mnp186mNfaf0avZxoxpvvVq2VcTZtHMOw80pCRhk5WZ0crlcO3bsqFmzJi6Qo0XZ24P9yhAtERsbu2zZMowYjz766IABA7hflL9afQzBkL49lfsOYRKnQzcntkCpdevW1atXD8O9LkLZCmBdkMRe/impCc6EbkO79ZzQrf2YNlV7VCrWqGh0csx1PdkF9mpGWprbxk9dAJFATYxEIBUyhLg12KOQO6VOYmIiijp27Ni8efP269dvzZo1+JJspoHnHdH/y2I/yYkIk9gLtrdu7jjDAA3pCQFqkdiXBAwMMwxyODT35j3bqrWtvt+x/4RxbPjSoeXblT2dHJ1kJKdAIXgMZ5pb5ojTIxKg2pUrVxYvXjxmzBhrviwrJNPl8T5aXO7o4FogCvzWW29VrFgRxf7+++8vXbrEhW6ulnvn/O7rGYwwib3QhayWokhOTu7du/eoUaMUWW6wNb/uY4mTnI5ffztQpTVIfGB9/PqWw1oUb/ZyTEqM03C6oGVVQ3Vq3gU9MyLjIs0zZ85AeYPHd0RiVVa/WVR2JBSVvh3UxfLlywsVKvTcc88tWLAgKiqKJKbZtpy/rOSS4xAmsRckMRc7DPGl1q5dC8G6Z88eVaCbptqKkk4j3UhISZm0aHrzQa3ajGg7cO6H3cd2O5106rIzAYl65yZUQ3OnT26QwYoAshvOGVcEnfIUdFagy1ihiA/HAlsdgLufoSViYmKaNGlSoEABdBJqCS6UWDdiTzTnI0zidJAWhkkUWK8SJUrAHnNc5q9aRpcfId2q5lK1VMN1Sbt8yUiI1+Ov6JcdhiPFnezlq9NjeHRN5tjYQ8gqpzwtgvRT5ZG7zD3kVqBBNXw8PMLqfpTCEBjHjx9v27Ztw4YNJ06c6JRHUzl0MLrtRnI6wiS2g/YSAAny5cuXkABTm8JB3xZMYGCE9oCuitOhONI8aQ6PQ4G11dI38SAcGOyR3ZhkEi6uXr0KMwz9atnRbLPKLEYGuOWUll9//TUiIgIZbd++HcbYJedmKLJq7Tan7awoGVPNYQiT+AZ0nwlgYP/+/WDA0qVLLSPqG5JgeBo5gmabYBgGQKw0Ab4fNGhQt27dLl++bCVrzRPfKayS+CJVDhhApteuXTtx4gS64tNPP33gwAEUDxoa34PTVmB7ijkQYRLfgG7aYHILPv7ChQthj1WfzcQ3mOIDTcQGwYE+cwASKDExkX0DLh1XmxWZD7HJAz9BAw99rMmekCVLlkAlt27dGkKcmVJXsJsxSgBzDz3CJLaDnLN4SVl58eJFKMubElQ37TFBZvjCLQdNgMH4PHjw4GOPPVa8eHHYyFR55ImUshfCP1Az8BasCYqhQ4eWK1fus88+u3LlCgy/Yk68MIp1kRMRJrEduvmMHWwYGDBq1KgXX3wRzQ8WsuEtG2bBRmLfpAha6E8//RRJzZs3r2rVqqNHjz579qwhrpgiS2u+Ef2EW+aGDZOaMMl0T2GGa9WqBZO8efNmhmEAw2c9MiciTOIbIB01cxYM1nfq1KktW7acNGnSM888g7EYAsNGYt+4mUnALykYYmNjSwjA3bVr15YvX37GjBmKTIOge9Be2qJnG7r0Q87cIVnYXac8bo2MoqKiChYsWK1aNZfMN4dJfP9AF2NJwUAfKz4+vlmzZi+99NLJkyfxDdq+SpUqdevW/fnnnz3i3ZPKtGdcbuAITmvNP3XpFaAvvMNXXnnl66+/Pn/+fEJCAjKCJY6IiDh69CjdQTXjZmV7+fwGS6uKdMG9oFuWLl162LBhMNJ0RslpK5hVGHtC9yTCJPZCE9VIA6zIAZirV68uUqTIiBEjOC2FX7/66ivo4zZt2sDNh39GvvJXfMLfx5fkN0lAal64cGHChAkNGjTAIA7TDnMINQwS79u378033xw3bhzNsGUUg0piXSYudNmSD0nzxBNP7N69Gz3QLWt7vt3P4nGOQJjE6dBl3OczyW3btn3hhReio6N1cyWPyhW83LBhwz//+U/8Cn5DFSji6oEH0Btdu3ZFAHBUlQXhX375BZoB37/33nvbt28HSzgnwPkBju9PP/30woULbVqCPA44h9wyIe2RiWp+YhzImzfvr7/+iu9RbG7JYGDedcDLECSESeyFLnMI9Nnj4uKgIrp164Y/rQVb8A/XoB1kxpIlS15//fWiRYtWrFjxjTfeGDlyJNRC/vz5e/ToAYcJ1ximO3bsCEMOCTF48ODTp0/TzNPc0tgjQXAXwzpM+6ZNm6hPLPrqfix/3ArkLlMGOD3SqVOnFi1a7N+/n79a3OU4EyZxToIm3g8acvLkyZCqK1asuHLlCq0ypAUXh6kdPbJSgE9og61bt37++efvvvtuq1at/vznP5csWRKaAbSG6R07duzx48dVmeJwyVKZNaGmi9flkq0OuIb9hsHmUYWqzwb8wBLIypc05bBgCLNRWrh60PrQGIbZnxkrsGUIHsIk9kKRnWuzZ88uVaoUPkkyTVYoaKJ4oitCUlMylm4KXxD6H//4x6pVq0g+VR4rIktod/ENUvDNDgGuXr2KiGDMTz/9BNUB+UGWW8ECC94Uy2ypI5YTwilfvnzdu3dHeRjAkLsL+GgQJDygJGYLkXC4gHEFmWrWrDl69Gg0pGK+X4Ok9G1OW7tq4svHxMTkzp172bJlpD6/1zM6ar4Rma8i62qIcubMGfhY7dq1o5m0CuYbnon4Cd8i6eYpBei9KEO/fv0wBEEO6bJlWZOTu2yZBqoYAccDSmJO/nMVAMM6H7IYNGgQWo4Tt1l82kITHD58+OWXX4a0VQX2QDeDx9yoTuLu2LGjSZMmo0aN4plAtN8W2+yRAwHky3vEJ2oAPN65c2fx4sU7d+58+fJlTi1TQ1tRglcYP/GAkpgyAGQFiRMTE99+++3HH398z549aDzIU10mHOxxbgYSce/evfDhQAI9owW9DUh3TRQLFeoPP/xQo0aNWbNmcdMcDWHweEN1QVGRJo8z4bNXr16PPfbYrl27uE+I8sOKErzC+IkHlMRp8mwPGAwl0L9//7p16546dcoh68yaeO7Uhb8LVRwmeHjw7Q4dOqRnWUeSwb5TASDNsGHD8uTJc+nSJfQr9CWKaYs3geWQQ07jdMg8tyGJowDgLvJ99tln6eRpIpZsQsi6vnfwgJKYPg3arEKFCvXr10ebgbjW7AFn/u1xbga28cqVKz/88EO4R7bx9zZg+rTH5DEuQF+oUozpsbGxKXIwim+CgSUxhRN7kSqzFlx3RJ3AQy1WrNjQoUOpajja2OPfS3hASZwmWL58ea1ataZPn47m5LZx3TzYXc2aKiD5Fi1aBDl7/vx5csIe6GYgfVXzoEvqBxQjPj6+bNmy8+fPB49dwdzewOw8Mk3BknA20CkHZMHHLVmyJDqVbTS4N3H/k1g1B0QaNrYWsGHDhv/85z9wpMha2jlf2BO6GZj4F198AdpxfkrNGvszg3zSZEkvb968bdu2JYFYPHqi7iC/ipTdGMYY9zJt2rSmTZuuX78+TdalSfQsqqwQ44EgMd04WhRuFf/tt9969OgBNYw/6cllhj2hm4G046IdnHrdDxJzKtotU2zt2rUrVKgQp7r4DZ2/LJYqe1DEyTOkt4O4kPgoQ9euXR3mS6pB7qAWINu4/0nsEZAiLjmp5Pjx42XKlAGJqfk4lNujZQ3sHl26dIFHT4vl6wbdEXRzug1FOn36NAxhZGQk+gb9Ld18xbQ9WuDAHqgJWDObNm3CgIAuSmFD2KPdA7j/SWyIMYa/TxV44sSJjz76qH379hgoNXl6x7JA2QBJjGH36NGjblm5yLatInVIVpQTPH7mmWc6d+5M8eNPT8siOP6wDLwXRY4WqFy58tWrV1WRYUHtRdnG/U/iNNkUwXEZUq9IkSIvvPBCXFwc/RiqzGy3DUmMZk5ISCD/7CGyDJcscV+7ds2QmS+HTP/BGI8YMUKXVTTaaXu0wMGqBFUmKzwyX4HuNGnSpN69e0OAKbLLL2OkewL3P4kN4Qea/9tvv61bt+7nn3/O3TbkBJsq2xqAHk/ZsmU5Q5ftzmBIUor5nBK4Av2DP69fv167du3Vq1dz97o/6WcFvAXNnB4mm1GGWrVqVatW7dKlS2E5ETqwJTRZD6MUBsDgSpUqwbyp5sQWkT3zybhMvHz58tx9ofkxC0Z+WMV2mIe2DBs2rHXr1gcPHrQsMRmmiJq3p+IfFIH1JysKmUKgw4tAX1IFVncNdqfKIu43ErMZNJ8DeygbPvzww08++QRjYoq82dMeLWvwJahurrRdvnwZDcy1Yn7pE8MvsJ8w/fz580OYumQeV5cHNKwwGSMFGOxR4PHhw4cLFiw4ZsyY+Ph4LuyxkgPekbKB+43EuvloMVtak43C8Lq4NcISx/ZoWUNmEqOBz507V7JkSTo9gSWxIeYZWSxZsiRXrlzLly8Hg8FpRTxRzQ+rn0UwC4e8KAQlqVGjRt68eaH+U2WPP0e5e8EY328kZr1TqqbJ5qyRI0dWrVp1xYoVHI79sRyZSYwmPHDgQKlSpWiTAssqVSa2kUViYmJ0dDRUad++fXVZFWefgUW0xwkoOKbxNpHjiRMn+vXrN2TIEBgF7p2iurBHCznuNxLrcpyeKqsGcXFx8+fPh2CdPn06DbPbPEDSHi1ryExifK5Zswb0oowJbItqPq/jhf1bsGABMpo7dy4cLN6jPUKg4ZEFTkvrw7lEvqVLl27cuDFpHSZxsMBnKFC5aPXIyMgvv/wyNjbWkDkKl8zjBlBOoC1/+OGH+vXr02r6Y+Yzg9MmlL9IGTL022+/xaiCbkMC2SMEGi7zGRAKJ9QbxMzAgQOLFSuGTkVf1h7nbiBnk1g1j3cggWi6FHn4Z/PmzYUKFfrggw/4DYUdB8eAVD0zRQEmT57coUMH2qrAEks3nypVfaYjunTpAvXCyQpdBKsiqpRWk9cBhFW3vDVdBrpvvvmmZs2adDHJctYte7I9ieAjZ5OYGjdVnntjVbrlsKbt27f37t27T58+x44dcws0099idWdMJjtg6yKpsWPH9urVy2rIALYis2CypAhy2b17d926dceNG0di0UDyJzXju6CDBGQRFRXF/aLsQjTY7GmqwB4nyMjZJNbNpSwMbXxWTJE5rxdffLFt27Y0umxgXxIHpJmZDkZ8+DpQLOwnZJU9aHZhcjidxARZW7JkyUOHDikyiWtxNwTsYS74/Prrrzt27IgeRYWmmf40hwt7tCAjx5OY225AYk1eHIQ6HT9+PBi8ceNGzgQFm8QY3+fMmcOmpVmyB/UPzMgiMe4UeX3yySeNGjXiw3Aumepyy4P4hkgsexKBA+8R9uL06dOPP/74pEmT3ObOfUXWF427sQKSs0msmaeX4hMteubMGViIiIgIbo1QTClM2CP7B6aJTJs0abJhwwbDXN8KeEaGj0nWZeQBbzCUt2jRAqL/3LlzHjlMWxd5qguZ7PEDCuTlkOe4hg0bVr58eahzt2zdZF8i7HGCjBxPYkPOggBQj/Xq1XvppZfgxZPWFoMZ2PfafzC1HTt21KpV68iRI5q53yCAWfiC2dEYO+UILAA+Zfv27dGFLGNsZDwbIODQxL9Mk2NfcD1r1qxXX3113bp1rH+OeEGqgdsgZ5OYDjKaE3yFPitcuPDHH3+MerwqYHNadUoeZIjvB5ja6tWra9SoERMTQ22qB02YMjtdbpZdVJOXMRYoUKBr165WAE02D9kjBxS6ubMZxUhISMidOzcKQDVMErMvhRI5icTWaKWI90BwCQPC9Jlnntm5c2ewa9AarBVR29OmTatSpQoPydQD10NuA4vNHMQXL17ctGnTb7/9lr6BtaBjFYbMzpiGX2DKNB9gM4xxkSJFfvvtN7YLJXLIaoPISSTWzUcPDHNyDbUGiYYafPHFF1u3bg3rG1RFyALwml1ozJgxILFDtmSY7Apu41lZqDITAnGMjlShQoWLFy9ycYQktkXx/dNPsACsfGQHTdyjR4/p06fDD3HJ/qSgyqqbIieRmBXnkAMTNJlsAmthBfmOozQ5tCbgkwO+sNpGMw/T7tChA3I3zH0O/N4eLaCwSKyLD8e77tSp08CBA6OionSZMLHCBAMe81AVDoNQL3BCcuXKNXToUNKXCF4BMiMnkdgtz8wYphFCTUGSVq5cGaZIk2mKVHkG3R4t0NDEh+P1qwJ+Q+pYPwUPzIi3TOOHzox6gDq3jlwJEo2YL7Nm+jQlgwcPjoiIgG9gKeNg5H4r5CQSa/JInGZO+MOrQLOVLl369OnT5HeqeRZlUGFRBA0J6tSrV4/tygYOGYl16TBUxoq81YYTBZxbtJgUWDIxU8Psyar5Dr8dO3bUqVNn7ty5VFn3IYmtqrz9BWtHNx0RWxgymIoCIVFrPXv27N69OxismOePBNsMsyQslSJHF/PF9r5mONgktgpAMEd6ddu2bcubN+/XX3+NikpOToaBtErlk8DvQ7/t+rlmSimGUeUBUuSO/lOyZEnkyyIxEUNSsycRaASdxJq4GlSKvHnDPBOSF5xPwPdQV1alsKb4E1PguElBjGBwJgoWLMjjzu+0kfwBb8SQkoM6GAfQlyzbkw3G+AkaXfIGVVSsWLEnnngiPj7+8OHDK1euZCVTwhqZOoAhdcsw/JUXqryNwbpTC7boutDUJS+ZRHg4J4ULF+apnmw45ktC30glCAg6id2yHKrKwIe7dct8qiYz9g55cIhtwAl8zoAq5gya21zSVOWQagRo0KDBt99+Cx+iVatWy5YtY2pWXsGuLMN04NjTLl++jI40ZMgQX4pYnAgNdHOLGdXUxYsXP/74Y74HF73LKduR6T+wYp0CxRQbqrkmT6jmW2cYkWF887L9acViIt9//32vXr2OHj3KtrOysKIECUEnMQ0qQVfaIWA1kaysXEstKDIFYfGYlZUmT96DNOXLly9atOiCBQtiY2NtvdxWy8EAG0aRaQEwBsP3uHHjbGXwCR50sK5IYhQpOjp60KBBDz300J///Odq1aqlyWoweamZg5tbzIomnY0UZA27zbOqVLE4FrmtvDJXLyMyd3zC/GMomDdvHvOyfg12nQSdxGx1TSwBq0aR/b4HDx5cvnz5hAkTYDkaNWqEGm/btu2YMWO+++67kydPYkBERaMNkuU9npoMW3v37v3Tn/70zDPP/OEPf5g5cybCKIF+mOL24L3wdpA1hs5nn30WBQ5BO90KuunekcpVq1Z96qmnQOL//u///p//+R+UkEMctw2hDjF6gGqrV68ePXr0wIEDGwvgWkycOHHx4sXHjx+/cuUK6vz8+fM8MEU1J+at7HwyT8+dpsclpyshtbJly0JasKL4q9uPg5GygqCTmL6zS4A7+fnnn/v371+kSJHIyEjoWvizK1asgEeyb9++DRs24M8pU6agItChQet33nkHVemRuTM0w9tvv/3Xv/4VYyUc4UWLFp07d84iMavMnnegwRa18jpz5kxERARUjepzBoA9TpChyyN35CiHONQYGNmyZUvU1aFDhyDDPCLJFi5ciAp/4YUXOnToAPqiAn/66afdu3fv3Llz48aNs2bNGjx4cP369YsXL46m2b59e4q8d4c1fJv74l1b9hheChTFyJEj0X9YLVSMt0nBfwSdxLiPtNQ0aAV0cRiAunXrlitX7r333kcNwrLiy6Qk7yOHiigKNABEwpo1a2bMmNG1a9fq1av37t0bVgE/gbINGzaEkJg0aRJ4T1Nt1W9oCORLYuD06dOwfLgpjjNsyxAUwxesN5ecU0GxC7N39uzZrVu3ogJRwyDxpUuXMFygMlHasWPHrlu3DuRGVfNhAlUUcEJCwokTJ3788cfJkyc3adLktddeGzVqlPUGNN+bst0g79opzgwtLno1UsBIyz7gzPTuj4AjwCTWRS+yRd10KZxuw63u+mV7sZdeLlmq9OIflyUkXnNp+M7wqIbqMTSPoauImE5EC6g7jH0ffvghrB1MSFRUFGqf9cL1VV4rQe7lvrDGRDY8zFX79u137Nih+Oxa9gR5ms8G3fSufOGQKTb8GhcXt2TJkgIFCsCR2LVrFwjtNo/tygxqYl12e8Jsow+A9MOHD6eo40B6q6pmkynS9EgHEWvVqmWlfJuIAUGASWzIxApJliYnjxuq7klKa1K/UZNGTVeu+inN7W1kj24ouqFqXvoaCkhxExJ7ZN4KibRr1y5PnjwQGxwZmYtD5iaVTHYiqGDBDCFBmryupmfPngcOHGAZ2FpKppmpoMK3xiwYouJwAZFQuXJlyLD9+/e7fZ7+yEB5H6jms82oXowzGDOffvpp2FR+Q2FgL4EJ3XQV0EadO3fOlSsXNxKye2g5SxNjYHLLtAPZPPvrWXWqRw756BM0cZrTnZickpSahhsSEYDqlH86/84At+lEQ5wdO3asQoUKMMmoWY/sAWcXt9rMMCvR+jMYYDPrMshgqF21atW4ceO4Ld0wZ9/sce4G0gTwkuE8QJip5gScyzwK/6aUsuqTqskj5+HCdpQsWXLlypVgJA9ytkfzAeMCEDPQfpDatDXBrpkAk5idlUYUVNu8eXPhQkVGDB/pcLpi4y8lpTlSnC70SvHFMpI4E0hTTi27ZEb9s88+g1bj1LpHcLdI7JE3in711Vc//PAD31LDktyUHKEH7AhsMPo8vCt6e7SFZNitqoiFt4ioipxDX42JicFI+MYbb1B226OZ4O0zIuwO7Df8H485u3erTAOCoJCYjQoRBrfs3XffP3bipMPlxjh05XoSzDAMguq9Z5PEqnxmQqocQoX24CSRKi/uLFu2LBxqCglaFN8KCmpNGeYorIsxi46Ohg8OF9NawSGP7XGCDGZqA0rVuHFjOHNp8m4vt0zA0RYoogfsEXyg+ewr8si8EKLUq1evYMGCGAZvGtf60iIx4sKbfO6557j0TRtvK3kAEWASG6JW2dhwUUuXLp3qdF2+dh0iONnhhCB24Q5hQb0BTRbrNzfF1tQMGMyqRJNs2rSpcOHCEKOqOFJEUCvIBt18Eee+ffug/DBiUn36mjp7nGCC1LGhUqVK3bt350SvZj5qwW5mmCdU2BMyiWjIGMix1Kph2OPp06eDysePH2cwX9gTMn2GLl26fPrppw55SMweIqAIPIk54mAgq1at2qBBg1yKmuL0mmGXqqGdwTiPproVj4pLA9Xkgo8nX9uhmSaWpNHEQsTHxxctWhRDG40xScNgoYFuSsbt27c3bdoUDhMFMUvLYtvjBBlWkRQZAzGOt2zZcvny5TyhRzFdMRbPMIuaIYmMYE9gGLIZRgT0femll+AD+A62t7pZRY7jXrRoUevWreH4OmQhhv3BKkYAEWAS8/4TExO7desGBmPMdau6S/PORfi4cLobNIawNNwu3ek2XE6PI7Mxtm6Vt62Kd4IesmTJknz58v36668cxH3rMRgV5AvmxVzWrFlTvnz5U6dO2TgR1AJkhmKe80ASo1pgOxYvXowmoCrwmGcJZwO8FzokSOeTTz554oknOG1Pc36rOWCXbIjFr5GRkZ06daL3YlWUcgvPMtsIMIkNGbb27t2LQX/t2rVe5ikwwIaq35iBwGWqM1UBgw3nldQr193X3IZbfs8Ai5G8sLpyXFxco0aN5syZ4zSfhMkcJUjgKEy6/Pjjj7jHmJiYu0tij4BFQvEw6D/88MPoWuQuP0kpC761dPsao0my6nndunW4Zego7rd0y2YYexwByQ20b9++WLFinGViS+kikVmTgUKASUyB2K5du1KlSqXKe2cxgHgLTAp7/3kr3KO7kz1Jie7EVMNx0XUpzXAqmreabPCta02qAIMUmuTQoUMdO3bcunXrXSGxKgJm9uzZjz/+eGxsrG85jZCTmODzoeAK1HCVKlUUmZplpWUunvWldW0L4xtYN/c/4BPmY+7cucOHD0cnccmcHU2sPZpE9MgM3c8//9yiRQsYNWGCt1RUFNq9bIlRuMuXL//lL3/B0ANCe51T1Zx/SP8HBihpntQ0w3HdSP540rCO/bte11Lcavr+NQuZCcrvXbJ09Morr/Tv3z9zmJvWaaDA2ieJx44d+9RTT+FmbQwIagFuCs181x1ka+7cuVesWGEVkr8yGCuHP/FX65rVmLnkithyLnNQUURFRZUtWxbDIH/SbrFC6RElQ48c6hw+DFdMdOkSzNoexw8EnsSnT5/++9//vmDBApcsdnBBLp3H3gsV7lyKKznFSE00kpr2av1SZKlELTkrJOb9O2WHAJQfxFbmMJlbIrBgMYDBgweDMZkf1g92ATLDosUvv/wC3wtUZp2oMm4oGR07zZxz0AS+VZ255B7Z+E85wRcB4n4hD8aPH89KYG3YYhnmS3RobuD7lihRYuXKlaQ7s86clz8IMIldsmGyePHicN7Te56hK6Ctd41Z8f4FdazqzjSH03BdMRJbDG5VqXeVI66j5x0XohOik5Wkq44rquFOcV7XdAxVaABNl38aqstrxdNnuDBIvfbaa2wJNo+9KMEBGx6f3bt3L1euHCez7y6JmSNK9d1333Xo0IH9yvBxQ31D6ukSQnW7UkA2hzvFrXtSFWeq5nHB4QZxvVOeevq4eSO89x4VmThD477//vua2GDy2ErfArOmuYE9fuaZZ3r16sWuosiWIHdAjwcJMIlRONAXI86ePXt4ex5DdRseuG6K7PnxGmPF0F1qqpoWp15s91n7Cu+VH7f+8w8nf9h1QNf90fuuuBKuO684lGTNcOkGblX1MhhmRVc174yyNwuk3LZt21q1aln1e9OqDAZ0c0AAXTAa0GXxzT1kJbHAHFGqr776qmfPnjCZt6kQ3SSloqY4XFfdeuqVtKvXPKnXDU+KoTlhhmQ7Vvq4qafXrQXcL0gMRpKOtnu3wCxoiRVZK4mMjNSl6jinpAR0dj/AJEa54cPWrFkTgxoL6lUP3n8KGAxj7CUxRhVFdxjORCOx3WftnmzyRP8F/ZcdWjFt2Vdt+7Rdtnmp00hzaCmq4dK8QVmPXlNsSBtwVIKWKF26dIhJrPlIl+rVq9epUyfzQByakvhCE2mLz88+++yjjz7i4sKtiqGbJE4xrl3TE7Yc3Lx+94Zth3aeuxqfrDhhhk1LLDxmQj5ARmXKlIEFuY0ZNqRHcRqOZdu9e3fFihV37NhhGeN73RKvXbu2du3aJ06coOtKNaBSTnj/7+3hqlt1eB276y1GtCjcudDK2JXRxpmTqacavNFw3DefJ2tJbsMJUeElvbBCSOytWN18WQF8hVKlSoWYxL4ZYbSpX7++VQDfMNZ1aKCb67pjxowZMmSINb1lDyfQTRLHKRd+u3q44/uvF69WolW3NodPH4OoUHSN5ldIzGQyQJU3T4LEqkC/RS6q+e5AUvb69esdO3acNGmSLkXlT/Y4fiDAJEYRd+7cGRERgc7H26Z+EP6hcjSxxLriUZ2G85pxrdFHr5XsUfyQcei8cfGscaFmu1pvfNA5SU9KM1IV2W9seOvSaxxQu5qYBi5rt2rVCoYwxCS28sJF+fLl+/btey+Q2DCHiG+//bZr167Wo0H2QAIWHpi1Y06JdhETVk06fOnQryd3TZ7x5YFDe71uN6yN3KV3PwAT8gF6CLw0vsSJZtWegYD8JlNZP1u3bsX4DH8pWV62fpsOkA0EmMQo3KlTp/79738vWLCAfc7LYK+yTR+dvJ+ye/i6J/mSdrnVkFZlu5fep+0/YUQfdUQ1fav50KnDL7svp+ogseoVZ8JgxjK89tg7946MwGC+KYN1FMAauQ3YZoocAFe1atWJEyeyIX1zD01JfKELLzHu/fzzzzCT0dHRt6kQBgbqfdzsH3We2u06cNGIu6LHe7QUHaMjpBpMh+K9I69JzmSMYVNB4rFjx/KuaY/teZjE1URLUP7hAi5EkyZNVDklQ8nuIuJNEXgSx8bGPvLII1OmTHHLIY1eWesSEosY8BJR9f5z6O5kI6X5gGYFm+Zfde6n41r0pphtjd9sPn3pzOva9URXokxopJPYa4kV7xQzqwAZgUPdunULMYmZC1olLi6uSpUqX3/99V0nMe9dEy/q119/LVCgADfps7/xJ1t4VlrFt2v+s16ufcqhS0b8VeOS03NddacIiZUbJDYT5z1qcmYuhtmpU6dSwGiiFnzTt3KxfrXkDRRg0aJFuZ/znnbsNOl80P5o4/Q7dBjefyBuuiLwqi2PG5pCT9HTun7Spd5bdbqN6VGtU2TlNjV+2vvzRXdC7PW4NC1N9WppL7wMhgzxWmadm4lh7Bs3bjx//nwl5E92MLujR4/CrmCIZOvaw4UQZBgtIkzGiy+++NZbb3GtgR6eJm+BsArJWwDqD272f7Wf2uc5dFY5E+c6r+iphoZhUzxwWTyFPob1cMnuCxhgpIbx55dffoHtgGJkvobPPPRtQCbMnTu3WLFiJ0+eVM3X5ASq6gJMYpbs7bffzp8/Px8lSCexVwx7eeiVBrrhcRluVJvqnL9+/vcbZ/909Ofpq2fN3bDwTPL5JCMlWUm+lpbolWZewnu1h8yxeS9S5URyjJvvvfceJ0ACWBdZAXOEzYuMjDx27NhdJzGNnCKzXV5q1q9fuHBhMo9z2Ko8Be0bniT+YPZH/6n59OIjyy4bCZc8F9duXHU6+ri3iUwSq7qmmPtV3LIX+fz58xMmTJg8eTIurP6s3kxO2KDJmuK2bduaN2+OtuM3Aay6AJNYl+2/p0+frlWrFnqeV786NMPpNaceoa7Ha4+92sCZooHkqVpaspF8RU9MMhwpcPXcSVfSrro1l1txeolPEnvnir0bODndsX///sqVK3MFSL21bxEkkMRLly5t0aJF5kniuwWPeVrS8uXLn376aXjV3MSSZr5KwwppkXjfpX0fTO3foMdrPQb2eOOdN6Z8M/VE9Ek1ww6W9CMjFFlhRhQMfbBNfKuaakrbLFpilyxcr1+/HoYcETE4BLDqAk9iRc6kOXjwIPx38Fh3eVc5NMPjMBypRprTUByK6nGKt+dGt9fR91OUtOvOlGRXWmLSNbfi9nrGXldOPtOlhOLRPC639zBMMPjll1/mQ6OsbCvrANbLrcAcJ02ahFHbskb2QCGEl2sCSghYX7jUzZo1W7duHcWoar7Lg7BInKReuapcSnDFH489EZt08VLqtSTF6TI0tyFCQgwxapR9Q5dJoSJFirRu3ZodwynnBKhZMMOGFFKX1xJfvHgxd+7c3K4UwMYKConR52CP4Slj+PCAt+i3XhKnpRqpabgAc2GWYXvhvGnesSvV5cA9Ob37Br22AGoOqZgk9nYABSpad6c502AG8ubNO3HiRO6K8q2IkJEY+Y4ePXrAgAFqJq8u9GCnUsRPotU8e/YszMfQoUO5YZIm2QpvkditJ6epiQ4j5bLjSprhvupJS1LdTohgL4lxX2gaj+LxJki7u3nzZrg6P/74I7WKS+aAtawNg6wlhxwkkC9fPshixg1U1QWYxIb5WBEs5Zw5c1599dXlPy5LuBivGopLh7bAAOxxKV4vT3V4HQnNozvS4KvCkMCkGTC1LpgD3cDfulcFg9LedT636nQpLo/ibteuHTRZYmKiU85u0wXMl9eBqpebgqxF1jDDX3zxBU1UUHPMIlgwTgepsjmpYsWKGAzlbBrvu/0YjNTRxHgjLGjvdKe6NBfGQJgN2TvhXbHzeDuFB5ZYEyuO25w5c2aFChUg4ax+SxucRRIzvEc2N3fq1OnLL79kRwoUjwNPYs08tP3MmTNo6Xr16nnPGNU1l8flwY0oHoxDMLJul8fpcOky70ZhYIjiTNdY+NI74sApSfN+ehmbBk+uZMmSly5dcsuTj7QxAamFLIKsRe4tW7acPXs2/7QHuhvQzUlZL/s8Hvid6GZ9+/aFBwYe02ryVw5fcg1KedzQaKhoxat5vVu6ZT7TI0egIJQi7wi8du0aTPsrr7zCfaf2vLMGjhWIPn369D59+iTLEXvksT3onSOIJNbEaPXq1evFF1/ctGmTmID0fa6KSA6G4dhkiDlhCqxuThJpMkOEwF26dHniiSd27tzJm+eSR4hJzPKjUevXr//TTz+xVeyB7gZYEhYPQHWBcBgGP/roo0OHDumyeMbux1NBNFEgikgFqlu3wCEPRTM8BRssBegL+RQVFaX58XovthqShdqBUYcJuKdJbPV4Yu/evW+++WaTJk1YcZzrVs3BRTc9D5fASkGTI2fS5AAltMfq1avhdMNfwbVHNrnSeIeYxIaULS4urkaNGlu2bAl97reBL49RdfBJ4NuVLl363XffJRedsgHSmlEh2FiscDYQuwG/B+GmTp1auHBhuCLouv5wjomjGLBcJUqUeO+996x87UHvHAEmsSqGllDMExHx5ciRIyMiIsaMGRMj7y3EncC+ktBu87nldNab7pom/f6XX36JjIyEioA3QE67fB6MIeyFCCZQzm3btsFn/e2330Kf+21g1YYmZybRjsIb6969e+PGjWfNmoX+75AzM1nbDnlegzRSzcNhOSqielHbS5curVSpUs2aNU+fPo0E/dROzEgRtQN3v1y5crRl9yKJCVWGe0ox3Dn4ij/hZ0DR//vf/3755Ze3b99u+Cz2kLtWMyDihQsXvvnmmwYNGuTJkweBYQYghZ0C3XyJsRFyOWGI2zpp0qRSpUrx6Tr7z/cGOMpRIajyfpPWrVuj5vl6JXCUYoxgHdL64PP69evQrP/5z39AX1gcj4CVzGRvZHMnYM/hxYQJE4oWLeqnafdF4EnMe1YFZCRNLzo6+vfw4cNr1apVvHjxAQMGzJ8//9SpUxcvXqT1Rc3CdQNlP/nkEygHjGJVqlTZuHEjzADHQbeIOX5a6YeYxBgNhg0bhmH6dw8mu4tgFdGIoG4TExNR83D1oG7LlCkDbxuuNggaHx/PagRxIRhQ1e+//z5aB3cHEYwxkJaIjciQnps9UZcVWP0EKcA8wQqgAtV7lsQ2kGe+cMvxOf3794d5qFOnDno8BhcM0Bi86tWrB+sLGQcpBkGG+yS5EYUjGm87IHeeDdAsQd+DDWxd/Z7kMR0Mjt2wHaly9Enbtm1nzJgBz7hbt24QGKh5OFio+fLly+MTdwRH8OOPP16+fDnITTPBgdQGe2ZZhmpaYhRm0KBBGzZs4PnHHF39adO7QGL2SJg00HTZsmUzZ86E6QWnoZhXrVq1e/duTm1SVFjuneEzzan7UZX+gGN03bp1K1eufFfGgSzCKZPomoxauDhz5gxquGfPnrt27dLkcXTY3YULF6LmYXqHDBkCgdSqVSuMMBji2UCsZOsefWHPLGvQzaUofJ4/f378+PETJ06EJONA7WfiQSdxZuhSOzQVugxVPKqV3/NWQVzc4ZQpUz744AOKDUfwj/T6XWgyIYgRmfvxLbF4r4HVyIELlIWVzZcvH02DNYnGeqZvjVEOEuL111/n9wSv7UlnFzTDTBPFgFYpUaIEhgV2Nj8twl0gMUGB5ZEtJm7z1ezWl7xVjGuPP/44N8gyVrbvMyBQxYsvUqQID4MjG+yB7gF4xAPD8AWXDuLhnXfeoVvM2k4TuMz9Dw4BPC1YZUX2+6vil5PH9qSzCybFNFEGDA5wNDlbrHHLrh+4CyTWfRYhPTKnwzshUzXzXVQUcxCg06ZNg3giswNbs3cKVfbsFihQoF+/fi7xde5iYW4Di6DvvfdeRETEr7/+yokdijRFwJp3ydkg+Ak3BZ1K6mtixdko9qT9g0VieDtPPPEEvHwOGn42610gseFjUD2ysOkxfV7WL6858GEQLFmyJOuXNcvbZpgQA7ljdM6dO/dnn33muWc2TmQGjSvMMHzlH374AWXmzDFdKNVc4IBpYGA+dPTFF1+4ZL0p7RYnrPkJktUwj1Z57rnnXnvtNWs0s9o9G7g7JLagZ9x65ksLtzmtVq9evRo1arAHk8eKOal8I6GQADlCqf/rX/+aOnXqvUNiXZ7fNKTG3LIsjOHi6tWrFStWnD59OoSE1fPJIRZbFWgylMP6QujjpvgNh8TAghXFT2ZRu3Zt+McOWZTxiHzPNo/vMolvA8U8BHft2rUdOnRYsmRJspzJbjVAtu8520Cmp0+fBolh3u5WR7oVnLIA5pAF5xMnTgwdOrR9+/aUCvagAt3cM8TBPTIyEjdFogfjpnzTZNYrV64sW7YsxLFhblW4EfoOcU+TWBFZBlvy5ZdfNm3aNCoqirRm1VsiJGRAecAPiLlVq1bdIyRmGXTz6Am+nQ5eBOwcz9N3yZKHPZpEZA0jQFxcXOPGjXFToSQxahIkPnLkCDO9P0nMe9PEz0NFP/744/Xr1/cdfYJR17+L/fv3Fy9eHPywxNzdBSvHEAnBZdGdO3dWqFBhypQpLnNrxE17uy4ixC0+dExMTOfOneH/scKDcV+ZSQyl3rx58/nz56eaD3pkW8bcuySm42yI84e22bdvH0Qen3CmdaH+CyVQ+5s3b27Tps2hQ4duyoy7AnYnlzzENmLEiFy5cu3Zs4dfktY3JYcuK8BUIIcPH/7www95nGbISIyLyZMnv/HGG7p5IE628713SUzBQL5y7+Wnn376zjvvuM1jQ4PkRN8GaHII9N69e1vHp9516OLv6iKxoC/RzyEkUuS1zLpsveKUsD2aOdDpch4KbPDw4cOjo6NDSWI0KPycJk2aGGY/vBH6DnHvkti6K11A/VC1alW+M4KznhljpIe0fRkoaDLezZkzBwKd66X2EMGHbmpfh/kUPm0tPqFoIbemT5/OebTfrQeaZ4+8y+err76CjMb4npWIAcTJkyerVKlimHvcsm0XchKJcf3mm2/CZrjM96nYajyobUASz5w58+uvv+YjUtmu9GxDN0msiZpyylE61L7t2rUrX778lStXsuhxsj4RGB1ywoQJ33zzDd8597sRAwVFXr/yyiuvqLLy5c8IkJNIjMHx1KlT+fPnHz16tCqwVXpQ24BD7bBhw6AoeGx66I0x747dySNgPUycOLFly5arV69WzLd1/G49kDT4jIqK6tev34oVKxy3PRM24EiTYyvKlCnD1S5/8s1JJFYECxcufPTRR48cOUILRCr7hryRREDBVu/SpcuBAwfS5N3roSexIvNQ/HTJAjLk75o1a5588smLFy9ypoKV8Lv1wCo1ZL6lXr16O3bs4A3+bsRAgd5OZGQkex1vKnvISSTWxBs4e/Zs48aNp0yZAnNIWttC3kgioGAbw+CdOHHCKftj/Kn3bEMTNxcXyXJG6tatWzt06ABFm5CQABcNA7TFY3vMjNDNk57h1UGH7N27l7F+N2KgoMgiQOvWraHF2Y72EFlGTiKxImMlnBhIUmgpjOxUxv7IqayDrIXluHDhAntUKJuc0My9B6os96AkFStWbNOmjVtgqYusFEw3vcNt27bly5fv4MGDjPW7EQMIFHXIkCFwSdEDfUfUO8W9S2Jf6OY+V+/GFnnCsVatWtZL3K05Jnu0gIIkLlu2LAbuu0Vi9mSOSOjM3333XdOmTRcvXqyZKtli8O8WzKq39evX58qVC/IsixEDCBT4iy++gE8ZHx/P+7KHyBpyBoktcOoeN7xp0yb44xhMMYCSUpqMs9muiNuDrYuMnn/++cTERHIl2N3mpsAoxFnz5s2b//Wvf42NjeWf9nC/B1YUanL+/Pn/+te/zpw5w25pDxc0aDLBMmfOnEGDBuGm/PHtchKJyRtdrPLVq1enTp0KRQXn2iMnUeg+JwkFHCQxvKhChQpxaoKG2R4uyKB2xOC7a9euvHnzcluz23xNpz10FuCRI6pAYigT3qM9RNDAxlqyZMkbb7yB3P2pzJxEYlWAYVSXVVaMQaAU3BoQ2iNre6S4PVogwAaGuSpdujTfXs8xPUjZEczUF7hB3Cx6Ue3atVevXo1ORfPJgeiOOrCV4PDhwx9//PHMb5UMNthYmzdvLlmyJHxlf3LPSSRWzF0TfEoWtXDo0CGM78uXL1dlFtmfirg92OSwf5UrV06R90uTxPZwAYVFTV+AxNWrVx86dCiKoZsvRDN8/OAsQjXldc+ePaGJ/dy9kD0gO7TgP/7xj+3bt9NC2UNkDTmJxNwyq8rLWemPwyp/8skn7777rlPOvSPV7NECAab8888/g0CKbKPTgr8DyUZfzZyohuHkiZf+9CJ2AFQmhrKnn35aNV1Ve7hgAgU4derUQw89tGbNGhbAHiJryEkkNqRdSSBaZc5UgFinT5/mxkJKK6s9dD8e2dXN3feGyafvvvuufv361vf8KXjQzc09DjlgCt7Pt99+27hx43Xr1lHP+HN3vCOgbt26RYsW9YdD2YMmVgB++R/+8Id58+apfuyLz2EkZrPxhhXz3I0333xzwoQJPDteFaVFsWGFt6eSNZBDtHbMdNq0aU2bNrX+tEcINNzmChxJvHTp0rZt2y5YsICntRp3LiF8YdXPq6++Co2Ubdcw22AdwkkFieFccnyzB8oachiJDR8ek8pozqioqCeffHLMmDHc2mY1hubf+KiZRzcwHWDs2LE9evSwcrdHCByYHc0t1SrutECBAp07d2Zh+NBRtvunYa5d4warVq3arl07+88hgSKHsT/66KPQhP5osxxJYoIk46g0derUhx9++PDhw6p5LIvFPHv8LMNiKtsbjtQ777wzbtw4Ju5nD7kNeGuanN/FxZ1FixYVKVJk1apVycnJHnk+nLn70/C8NTgSZcuWHTVqlBq0iZ1bgdYBXs1zzz3Xq1cva/DMBnIwidnYqqxU7dmzB8MiRiW6O5w99bNVLJpymIMkhVMFWRxUEvveFzeHXLx4sV69eq+88gpGXs18WMuQruU/iXFTJUuWnDFjBs2BPVAwwXEmLS2tcOHCnTp1YjvaA2UNOY/EvtBktGV1AOXKlbPO47BInG2qWdHZwEeOHGnYsOG2bdsoH/XgrNiRwYpAlwc/3333XbQxOqflthpy49Z19sDCnz17tlixYps3bw5Sn7wNLAedpyDTNNgDZQ05m8QcWC0pXKVKFThe8fHxhtlIhh8kJiwS79u3r06dOvjkyBs8Equm24p8wd0SJUrs37/fk/HgGKu9s93w7ANnzpwpXrw4xjH7z8EH7wWf1atXL1++vD+jSo4nsS6rd9QPP//8c6tWrZYtW6bJUW4BGSJJWXxu3LgRioWPTlhf2kP7AXKXvRHaF2r1p59+Qo4Y6zHmcmnDHsdv7N69GwSKjY21ukcowY4KsQRJwyq1h8gacjaJNYFHzslDM0M1TpgwoUWLFhSODvPlxvZodwKLr+gbsPQ8b49jvZ8pZwadNlXWliGFmzVrhrE+JiYGt8Z8A9htyJgtW7ZUrVoVylgLuZwwTFnfoEEDjAYPrpygUeS1LvOpiYmJefPmhYHx+MwZZ4x0Z/DqBsHnn39euXJlWkqOffzeHsEPuGT7B+QQRvmhQ4fWqFEjKiqKo40qJ1VyZi0gYOXMmzevdevW6CT2n4MP3hRqskmTJgULFqSCsgfKGnI2iQ3TxdHNGTdcQ+FBvC5fvhzXsDH2CFmGRV9WbpcuXeB/0Fp4grD1xxpVkHLt2rXh7iTLi1l1c90ugAw2TBKPHj36/fffvytm2DBn4tu0aZMnTx5aZXuIrCFnk9hisG6+HASfSUlJL7/88uDBg1U5GSTbzZNOYdPuNmrUKDIyku3tz9h3K1AtAHv37oVuGTVqFB/H18wVysD2HN7IRx999Mknn/BPe4jggzXZvn373LlzP7gkJjwCEtojjzyMGzcOvgJkpS+J2Wx3ygPN3GsfERHRsGFDxZwiUP2Tp1ZJrE9d5NDZs2efeuqpnTt3MlMOsrrPC6MCBabG9/vqgXZSsw7k+/rrrz/99NMPOol9QaZCU3bu3BnGzGp+VTYiU3Rm0eqwmRkFQK/gCwEc5tMlZJ49WtagyHspWTxNZrXxDdTwzJkzq1evTq+UEyxWFry1jMlkH2RMx44dFyxYwBu0hwgJcNetWrWCG6P74SjfbyQmyVA13FABHvN4U6fscXOZb8WyR7sZ2K4kPdKE89GjR49Akdia21bFuYH2xTegFPz0hIQE9hyOMFYW/mSXGSx/s2bN1q5da5g9NpTg7aAYTZs2zZ8/vyawB8oa7jcSsy74utJp06Y9/PDDv/32Gze48W2klBz2aDcDSayJcrh27VqhQoUgH2k1mYs/rELXun79ui5dAoANHj58OHzHgwcPYsSgaaR0CRKJmXK9evWsh/XtIYIM1iHusX79+i+99BJv1h4oa7jfSMzGAD9A2ZMnT8LDmzt3bqKAAfg2sayASZHEV69eRVLjx4+n4bRIbI+TZfDpTkVe9ILSor8999xz69evd8pxOEzclktgqaaJ2atbt+6xY8eYkT1EkMFehBqoU6dOiRIlPDIlag+UNdxvJOYozCaBeeMJFSNHjvTI+bA8ucce5xZg05K1cXFxpUqVmjdvniKwfrLHyTJc8m4Yvk0DAzo8m+nTp6fKO6s1WUi3hovActeCLkrm1VdfDf05ggT7J1CjRo2KFSuyVu2Bsob7jcTkliobMik0YWwaN26syzwr5YSSZU2siiBGrPPnz8NaLFy4kKMeSZzFdG4KRXb0g7Vbt2596623Bg4cGCMrc0yWfp4VOBgk08WnrFSpElc6Ap7+78Iisf+78u83EhOsHVINdq5Jkyb4hBl2C7JYWVYKuDh9+jQMBhKxqt4e+ragOWdqBBgMFQEfDkYI4ykL5jbf52ePHwQ45PifkiVLaubcSGjy9YUuowEYXK1aNVaLPUTWcP+TGKLz888/hz2mbeb39gg3A4PpotuOHj2KnmBtWbwjEmvmOpxmzmST0/hp3bp16BtLly7lE9RUyVksnp9wyabkMmXKkMSqH/tvsg2SGHqvevXqYRLb4UtimBwoWpicX3/9NUWOUGf7/S4sEsNkwuV69913Dx06lA0SMzxlrmo+KI+S7NmzB87cqVOnODhYsMcPDlASlKFWrVqa6KWQ5WuBOaIYcDbq168fJrEdZAPrxS3TwytXrmzatOnq1at5PIU9wi2gi3CEg/jNN9/AnFtnPd1Rk6via1pnFNHFnDp1KoTE3r17HfIQKCew7TGDCWSK22nTpo0m2uaO7iggYI4oRqFChVq2bKn54Sjf/yTWzd1tuXPnfuedd7JohgldtmTAq/viiy9mzpx58eLFbJBYExXhlFPduUoHEwgViMHBKU/Rsf3uKE3/gfs6cuQInzy9KyRmTcLEvPDCC+3atQuT2A5fEtNhggEeP348tNfZs2ezOKvAdkVjnzx5cuDAgRs3bqS9vFMSUwErJiCvW7Vq9dFHH8FZpLbhwVwsLdO3JxEEJCcnb9++vU+fPiSxFtpxwDBJjKyfffZZ9qUwiW8Ci8rgCkbzgwcPduvWbcqUKSSTKtNwuthae0wBaxkhEbFHjx47d+5UMj5EbV3cCgzgka3udJ5wPWDAgGLFikFIuGW+QjE3vjDw7RP0H1YuIPHatWsHDRqEUqXJmwdCzGPWJDrwE0880a9fP3Zge6Cs4X4mMUEZ6pIZ4t9++y1fvnwwyZwKMORBfJdsVLBHM2cV8OuuXbuaN2+OuPyStW8PfTPo0oXozCmyufmHH37ImzcvX67BTENAXF+wSJqc6fb111+PGzdON5X6TSsheOBdoxgPP/zwqFGjss1g40EgsS7zOGQeLiIiIgoXLszdFIbJVHscAQd6BNiyZcurr74KGWBki8QOeY09LN+PP/6IdGbPns0H9dhsd4vECQkJcFUxLvH70Fti3jXcjD/+8Y9wOfzpQvc/iTleUzyArxjHa9WqNWvWLNhFqlW6XPZowlf8hKF26dKlRYsWhYQlfS0e/y75GJi5REdHV6xYsXfv3nzNOvsVw/xuOgGEVf64uDiIqwULFiiyVOYPh7IH1iFclD/84Q+LFy/2pwD3P4mpRDWxuB7ZMo/eX7x4cQxhikwXWCO7DU7zqKivvvrqmWee4WnmHnPZQhXY42SEFZL7h+bMmcOjO+lIkbuklD1m0GCRGJ0Kw8LPP/9MxyCUZSDYc6Kiov7yl7/wXeq/W5+3wv1PYsNcnUqVF2HziYmyZcs2btzYZT7RZI8goFaG4cRglydPHoy/3Jps8eB3G54hEWvbtm2FChW6fPkyGUMz7EvikBljq/BHjhwpUaIE37TO7+1Bgw9YhGPHjj300EN8AVmYxLeEboIW1yPP969atapRo0bQCfyTIel+6eIy0+iCdjVr1syVK9ff/vY3XPTt2xecZhh+WkRkXJoTTRbkkCzsLhJ5//33YYZPnDjB6Qj2DV/ShJJAukniX3/99Z///OeBAwc08wHbbHMoe2COO3fuzJ079549e9QH52jXbIONx5pS5IWso0ePbtWqlUeUhsUtNiRIzFViGNFixYphvIO1+N///d927dq5BZp5TJYieyEU8YoYXZEtwnAc6ReeP3++cuXKyAjX5D2j28sXKlgkhvF7+OGHjx8/roq3wL5nDx1MkMQYCuBvHDx4UH1gz2LLOqzGI9VQX9Cpzz77LNoSnFNkRY3fsy2pfUG4AQMGgL5//vOfO3XqhMAMSRIbpncCgO4w0mnySnuHPB6HAIcOHapRo8bYsWNh0RnFyt1evlDBqoc1a9b893//N/oYO1UoRwNCF1n1008/YYiD08z+bw+UNTwoJDZ8dAWpjBF/165dIBmkBQiN4d5XsCoyp4EL1O8f//hHKAq2Nw0wuWj1Ci4d60J6PmfvknU+jNf9+/enyeGyHLmihnbg9gVvH5g+ffqf/vQnX5luDxoS8O1J3JSiZXcoeIBIbPjwWJUDda5cuYKxDEp3zpw5sLgwpZr5CB2tpi4rW8WLF2/YsCG3I1MSuGTpxCKEW+bpqCt4gS8///zzjh07wnjzT8tya3fD7Fmwyjxy5MhHHnmEL57STYlvDx18zJ8//+233z579ixLZf85a3iwSGzBKU95xMTE1K9f/8knn/zDH/4A143v+CbnaD5J1sOHD0O0UfgqJjziEZK4jILwMNt8czqse0REBIy9w+fRaNpv9g17gUIFi8Svv/56wYIFubeOZbMHDT5QLdOmTRszZgxfi5vtMjygJNZl6J87d+7//d//QS3AdYPwBYkttmnmSp5lQTmjzJURRodCMKQl+HpGEGLcuHEDBw6EtwQB/cEHH4DEnJWjjM52IwUKFl9RmCZNmpQqVcpXQdlDBx+oui+++GLSpEkYEMIkvmO4ZPUOOhg6AZYYJIbrBjuK76EfVJG5qNnY2Nj9+/fv27fv6NGjsBYkKxnpkW3B169f53nuRJUqVeAtPfroo3Xq1MGvnKO4i3bXgmauNRris+IuypYtW6tWLRaPCsoeJ8hgefr167d161aeUpDtinpASazKUjDM5PLly3v16vVXATityksGVq5cOWHChDfffBMGFSxv0KBB06ZNu3Xr9t57782aNQsBENchoKGlJQMhnn/++f/6r/966KGHihUrBgXC9+1l/ZCA4MEiMQcEXFPou2RzKT/tcYIMVWZpunbtCgFGR8IeIst4QEnsEqim6gWVa9eu/d1338E4wdWrWLFiixYtwNdly5ZFRUXBQu/ZswfaY/To0dWqVcuTJ0+JEiV++OEHkB4mBMaYiyOw1hDWf//736FMChQoAKlHnynbBiaAIIl181AvfObLl6979+60wVyGtMcJMljzqHZqCXeWH+DNjAeUxJwUA//on40YMQLcRYXu3LmTr7FXZLs6zQNtGO0uoly+fPnChQs8kLRnz567du3i+hwEceHChWGto6Oj4+PjVVmypoC2Zx9a6OZqJY2fJlvYnnvuubFjx/LPu6J5qMrKlSvHjQBKlk9myowHlMR0uVBrUL0rVqyAixMZGblhwwYKXM4qcPA1zHkxjwn8xDlmeNaQDS1btoyJibl27dqMGTNgvOHVkTEOeXgOzmLo+WEDSczCKzLHcvbs2RdeeGGGvDTJMs8hLidlWEREBN0J8tgeKGt4UEisiufLdqJZVeTtWnXr1i1fvjwY6ZI1NtVcN/JeGwr+aYaqG5pupDewxWZNxCVMMvxrtMSxY8c4bUeVQrrQ2ISYHDcFi8RSKTJpWKhQoTVr1lgECnE52XMwXlWoUIEV5U/uDwSJddn9qMtcEquPbtnChQuhIqB0yT+P+f5QxnIbLvzzGF42a8YNv4f0dcv2N7fs8oGSnjRpEsybNV475MVkuulLWXHvIkhTUnbv3r0g8YEDB3R5itYwu3fw4Js+qwWf+/btQ9WlyLlH/tTS/U9iakHDVAXkMVpu5cqVuXLlgnPGiTNCFzCix4BGcyvCYMsSGz6zrQTSpEWBIOYeCQYgiX0TvIuwWKLJ2uH69etRWihjQ+onBIX0TV83fYwtW7Y0aNBA93u98P4nseGzL16VLROor2HDhlWsWHH37t00yTc1A2AjGelD4BvAt/jncHq3SZDHgwcP7tatGzQxJ4woS5ivPXLIwXvnJ7BkyZLSpUtTPpHW9giBRmYSo34WL17ctm1b3b/3+xoPCIk181XjTnncCH9Wq1atRo0aHvOVWzfnmSr/NPmXkcfCYJhnTVG9o7NDTpM4efIkfO2pU6cqPvsz7xES09qp5gL4vHnzUANUybroK3uEQCMziXExc+bMrl27KrLXShfciHAnuP9J7JYdDvx0yXFsmzZtat269bp169yydOwy33hnr0eP/FOExKbp5T8IDNEYXo5ST3P/+zvvvJM3b14M07q5Lk3LdyPNuwRdSEygnBMnTuzTpw+7Ge862D3Nt2KZHaxJ79694RZzKPOnlu5/EtMo8hQ24PTp06DatGnTOJVLOUFjbLWoGdPr3FkkJnHln+r9p6dHIY/d8sqCRYsWVa5cGW4Tv+EKtusWjz+FEr4kRtnGjBkzZMgQVdQw79ofDmUFmUkM/wFaYvbs2TTDSnbn14wHgcS6z7tn8Pn999//7W9/i4mJQa3RDDtv8X44zQVTa6SlOFweV4ozOcWT7DQcbsPlVJ1uTTScni4z2AeQOOwxfKYBAwZwtpgUz5jq3QE5ymEhLi4O3RjsYbWEgMGGtALBng9cvHjxlVde2bNnDwdJLTxPfBuo4tVZJO7Vq9eTTz559epV3dwWzF/t0WCIXYqmaKlpqUnO66Dv+cRzie4rTiPNoaS5NTGuplZmyoZIlwMHDtSvX3/z5s26KUNvmniIYZlb3OyFCxdQCT/++CO/JKXsEYIAdiFeoGYwXsG5PHr0KIdKzQ9Fcf+TmI2kyElWUA758uWDFCN3WXFsSNNS3IBieFLcsL5pFx0XTiQcbdat8Y9bFicZ11LUZKfi9NJXTSexN7BAF2OcJ0+eUaNGeeRVN+qtvMbQgrxhJZw4caJjx4779u3T5cazTZ07hUdgmF7KsGHDQGJuZ7Xq3x4na7j/SWyYk6NoLYzyRYsWXblyJdhsLX+QZDfIm16d+mXnpevG1SvGpQQj7kjiwfrdav/wy7yrxuVUPdmpOrwMVrw8ZtWznyiy46Jq1apt2rRRzBU7JbujZKDA2+Sdoh5++eWXZs2aQVBZ3diQ8tujBRS6j/hmW1SsWLF69eqsHD870oNCYtqA3bt3Fy9efOfOnVxsY82yHjMwWPeS+JI77qLnwtaozbsubNsVu7VKuwrfbfjmqpGQZqS6VKeXwR4vidk2TIGpNW7cuG7duoYpM+46iQ1zONKFQytWrGjUqBEkqTUtwJLb4wQUVvqqSBpknT9/fhSDM8SWOs8QJ8u4/0nM9nPIw5ubNm0qVqwYH29WzXkDl/l0gy8gh1ftX9mwV4P2g9p2HNKucb8Gkd2rL9w595pxxQX3Do4dSeydrUjvBswIFzDD5cqVU+VZj2CTI+sgX3ExefLkmjVrOmT3iG6uLPKn4IH1QKaiwi9dupQ7d254wDQuTnleJtvTOPc/icnXlJQUVR4QhyXmN1rGV2ko5kYq/gQSD5zxca7KuZcc/nHR/oXvT32vXvfIJTt/uGZchUr2OnaUE5rd78ZF27ZtS5Qokd4Z7gEzTHjMcy9Hjx5dp04d3qbhQy9b+MDCt348srnvmWeeGT9+PC0xSZztjnT/k5gMo71Zt25dmTJlTp8+bbUZa5ZsY/26ZWdPSlpq9R51243qEm2cO2VE7768p1aH6vM3zEk2rsESewyxGeYUG3NhUkinc+fOlSpVYrJspLsOFkYXi9unTx+IUVaLPVyQwUwVma1/8sknFy1aZNHaHvRO8ECQmDWFTzh2hQoVWrt2rWJuwaa9tOqR30MGXEu6XrFDjU5jesYYFy4YccdSj1VsUmH26m9TjOtuw+nxKombkxisxWDNN+fR+IWeKzaQNywGioSyoY+RT/agQQPrgVUE7NmzJyIiYteuXRwDwyT+HVg0VWQD8bPPPjtr1izN3E3BtiT5rMBeS5ya0rB3s9pvvXbGiD2adnxj1MYGnesv3Lgg2bju0r2LHV4CmPPEhg+JMTIWLVq0U6dOHpn+ZL6+5bkrYPH4CaezWrVqd5HEqKI1a9ZAdB05coRnBlDX2eNkGfc/iVlxqukUwwjVrl3bbb5qgHXnNt/gaQV2edyTln5VqlG5oV+PHDlr1OsDXq/TLnLJxkUpWjqJvbszb0biuLg4kHjatGlWJ7kXSGz40AhaomnTpiEmsSFVZEhVR0dHjxgxYvHixZcvX+YWQtoOLbtO8P1PYrYWKQX07NkTfnFiYiItJSuOk02GaYkBt8e9M2bvR1OG1H2j4duj3xk6ZUiX9zut3rYiTUv26C6P7vFOwt2MxCdPngRLVq9ezXRCz5WbQjfnH3DXr776avv27UNfMNYwzPDhw4ffeeed3bt3p6R4n0Fk5ZPK9jhZw/1PYlaQ5WDBt3vkkUf4WkVOM3HVg7BqU1GVa0ZKopF80Z1wWb18TU+86k5IVr1enaJ7VF3xklj+MWUa9djY2EmTJs2Ul4WlpqamyclXGUpz96CJnEB5ypcv37dvX/5pDxQ0UDDoMi7Nnj27dOnSMMO+ndy6yAbufxKTmtQPwIkTJ1577bX58+fzSXFuN7Oq2CIxkGykXTdSk4yUZCMpxUhK05OcRorbcKheEqu0xLDvimwk0kScbNu2rUWLFugnSUlJ1vmw9gLdDVi3BrNXpkyZ/v37h5jEtLK6DAiTJ09++eWXMRjaypDt8tz/JDZMOeiR6TPgzJkzGFKnTp3Kjb/cikkS3+Ax/A/D4zDcTsPlNBzeBQ4jzQMzbLjBYFnp95JYjHH624eQMhhcrlw5HkzIL5mgvUChBUvIT3StkiVLfvbZZyEmMU0D15V69+5dqlQprgT5liHb5bn/SczqM8wnhVB3uH799dcLFy6syevL+Q2RgceGrhr4RGSP6n1c1KUZbhhf/C6hvCQm+fmo47x58xo0aLB//362lmFqjHuBxG7z0Ynr169jKJ8+fXqISeydSJPtR5pMjzRs2JDN4VuGbJfn/icxG48OBPUD/lyxYkWTJk2gX1mVvoM+w+tCVU2IqnmfFfWAwXr6kx7e2rYsMdXI5s2bq1atCrXHXsFHRUhib+i7Ct+SQERVqlTpu+++uysk5r4rOL7dunVTzOdKrDDZLs/9T2KaVevJDlplfMbExGBgXbp06YULF2zGku2te02x7tUOmoJ/mg4Sy741mZIgid0u76TH+vXrixYtOmDAAG5bc5vnVzBrW+J3C+yu58+fR+9duXJliEnsrU4ZoODygsRTpkxRzScJfMP4xLgDPCgk5kDGisOXnDcYPHhwmzZtFixYwJBUxoYlKhSvNIYa8P7zPoykSEOkywlVAVlhWrwndb/33ntQw7t37/YVwYo58Zzttgks6NqePHmyffv2GzZsCHHBSGKUAQWAnMBIyHaxhfH9M+u4/0l8U+iiDkFluDhwMuCtX7p0SRd1C1Ji1OPbCXyjsNV1cY+SkpJI1u+//758+fJvvfUWkuJ0B7l7D4JddPv27W+//TaEe+hJzGEQSqZnz56o7QAW4AElsdt87T0EwNmzZ7t27VqsWDEItRMnTlC6+YoBUlMRVe2Sg4KgQIYMGdKoUaNmzZrNmDED1Od7QpmgPbN7AGQwACExZswYKqhAcSiL4FAA33fWrFmZtYQ/eEBJrMhZB27zKKqdO3eOHDmyQoUK/fr1g3MGKsMeqxmBSod5PnPmzMKFC4cNG1a5cmW0BzgBQrjkbV+cU+O8xD0FWkEOHXPnzoUexaARQA5lBZo551iiRImNGzfSOgSqAA8uia16BEGvXbtGQs+fP79Tp06PPPLIX//61xo1asDQQjd//PHHffr0iYyMLFu27F/+8pdq1aoNHz48ISEBUWJjYzm/ppuzsIFqmADCl8TofrhHOqChLCor/PLly/nz50cXou8bqAI8oCSmYeDcO6feyGmw+dy5c/PmzQNN69Sp88orrzzxxBNPPvnkiy++CHekYMGClSpVio6Oho/vkCMDkQgPJyYnQA5IbXtm9wBYPODdd99dtGhR6EnMCsc4Bg+ET9kEsAAPLolZiZo4yG5zh4NmzmBYrc5rAoYWVF6zZk18fDzViBVGNx2XDNncS6AoatWq1dq1az2ZFhqCCl26N7zh9evXw/FwmS9QC1QBHlAS3xSko2q6cWSzRVOSYPz48Z07d4aGTktL4ylV/MmQDsBB057uPQDdfIgQomjbtm3sk4Hi0O9Ck3n6uLi4r7766ssvv2TntwfyA2ES34CNr1ZLW99zW09ERAR0RXJyMp/b46/gNKMo9+oUG2+ncOHC+/btCz2Jge3bt7dt23b37t2Gz5R8QBAmcQb4Uta3mfmNKtP1iYmJQ4YMwbB49OhRh7zIg99b6iJjkvcKNOlgjz32WFRUFPtbyIqqye6577//Hp2fLwvUAjpehUmcARaJLfj+ZLmA+/fvL1OmzMCBA9PkFWCcVtNlyA5s8wQKvBd0uYcffhiea+hJDBU+ZsyYPHnywPGlgbAH8gNhEt8StjYmDzihBqO7ePHivHnzwknioa4cH+9NLWEV7NKlSyAxp8BDTGLkVadOnXr16pG+gc06TOJbIjOJnXJGtyoHwp49e3bKlClvvfUW/CRL4d2DKx2GlNwj2/RiY2P//ve/Qw7dFRJj7OrTp49hPuVhD+QHwiS+A+jmDnq+7/bq1atw9hs2bMg1Zyo/yxiL4U6ffcuYTEjBMmgi6H/77bfHH38cA3qwSWylzFwUeV9TjRo1tmzZQkFMexwohEl8Z+BGYfJVlVeAde3a9d133wWhoSv4k+HD4KByJSuwioRuBg4VKFCA4ieoBePtk77cbTJo0CDUki5+hS7OQwBzD5P4zqCZh1+heWCAcb1jxw443Zx9swW22tL2fSihmyRGgaHgrfO1QkBiRTaoQIBBwLRv337SpEksjEdewWaP4wfCJL4DqLKoISshXgODFsLQjIuJEyc2b95869atTjlTLHjkyAbIG1q+H374gS8lD8GKnS7PRLGi5syZg85z8eJFdh584/tImP8Ik/gOoJvjoC7DIv08GJVjx47lyZNnyJAhtD33goqwYBk/VfbydujQIQQktjLlZ9++fUuXLs3uzR5FRzNQCJP4zsCx2Ne/xgWExLJly/iwk+LzFmVr4M6YRkjBjueW9+JgxPjggw9YtqCSmDkyI/Tzp556qk+fPlQRwejhYRJnB75tQA8PumLkyJEQFVFRUbRAbCpyyCdqqEHjBzLB9RwzZszAgQM5ytvDBRSsAT7qcu7cuaeffvrrr7/mY44sTGA7dpjEfsEt+2JhbDzyho6mTZsWKVLkypUrPDbFcw+cimmN4NHR0YMGDZo3bx7IFOzHTzRZDwKQ0aZNm1Ate/bsIXE5OgW2TsIk9gtsLTRJQkJCUlISzPCnn37ar1+/w4cPczLuXrDEHNz37dvXtWvXo0ePcqncHi6gUEVxXb58Gd7Chx9+uGTJElhlOsTBqI0wif0Fl52dArQQePyf//xnypQpHlM3B3Y66U5BEqMM27dvb9OmzYULF6ja7eECCsoJ5Lt27dqWLVseOXKEQxM7vD203wiT2C/oMhuqyLOlmkweobUmTJhQtmzZNWvW6LJF0x4ntCCJUSq4nvXq1UuT84ADK0kzgxWCfCFgihUrBqHl+ysHKN9v/ESYxH5BNTfF072jkYP67N27d8+ePRXzrEF7tBDCkhPz58+vXbs2CxxYDmWGYi7Uvf766xUrVvQ1wGRwYAsQJnGAoctuGxClXLlyGMFBYresWpFMuszHBUMX3grMF5l+8cUXNWrU4J/2QIEGpyDAY1QCnIRgd+MwiQMMTYCLqVOndujQAZ4NtTL3DJDfwZakviBreUyMReLAGsJbYdeuXbD969atc5lnmAcJYRIHHmgzKEL449WrV69cuXJsbKxTTkHmojSFhz1O0KCbi2f9+/cHiQ2fbhY8sMd27NgRPYfT0kHtNmESBxikiEv2ZOJi4MCBXbp0OX36dGJiIswhH+gPNod8QRLjApSqWbMmixdUShkyfQ5n7vnnn4+KinLK8QD2EAFFmMQBhi4bXzR5RxAQExPz4osv9u3blxNM3OkWekuMi+bNm9OxC0HuyDQ+Pv6FF15Av6WzG1Qeh0kcYJA0Ltnjxhm3WbNmVatWbfPmzR6fDRX2aEEDy4N869Wr16RJE2rioFIKwLCzbNmykSNH0vAHW4WHSRxgkDRWy4HH0dHRn3/+OUQFZyo4rxyCMZ2wSBwZGdm6dWv2IiWgeyd0E9aNnzx5ctCgQStWrGBewe4zYRIHHhY7yR4MqZcuXSpatOjcuXN9h9fQ8JjcwidGA57PrgZ0JyTvUZdlHVxDCmPwmTZtWv78+SGlQnObYRIHHr4kpniAAY6LiytevDi8K8sQ6j5TtsFrZpIYFyDxRx99ZARaTlidhHd65coVDD41atRAduwtbtmTGcAcMyNM4sDDYiQbmCRG07Zt25ZvDeLhmfzJFiXg8CXxp59+apgPb9rD+QFd1t4105c9c+ZMRETEiBEj2F09gjCJcyp0AQ0SAFExderUNm3a7N69m6uylgGzxwwcSGKgZs2a3377LYtkD+QHmD56Ju4oKSkJJB4wYED37t05Wc4A9jiBRpjEwYLVeJp5QBtYe/DgwcceewxWigfCGuYTe74RAwuSDFnUqlVr/vz5AVTDBNPnPAyofPTo0Tp16qC3aPLCViMIhj8z/n975wJUVdnu8elqDjZpzailVN5vhRlISlJesFHUCrXQo8eDipemhITUzpwcqRSpvJva6JcFWSancRzSE5ooEX6akbdUFAUBQW5yZ7Nv63Ienr9rHVxg30ZA1+68/3H2rL33+661HX7rWf/3eZ/1LgFxq0viOWc7i2D6/vvvyVTEx8ejzgsXXGOflpPCc92lpaXBwcGJiYkI/8ZGzRZIpZ3PnTvXz8+PhneSllZrjcMZJCBudcFO6JljMhVRUVEzZ848fvw4vETrQayHyZycnJCQkOTk5FaKizLPbJPXp8HrlClTWukot5KAuNUla/f3SlycXudJFSUoKMjLywuPWbBzWYXcCkMfQExspaamhoWFnTx5Ep+37LFwFPISZ8+eHTBgAMV7AfHfTSAYXkIPjbiRicAifFvvSR84HJ0qX3/99fLly7EeprFRs0VHwUJe4eHhO3fuLCgoEBD/3aSDC4hhIeivnpaWRsH4ypUrNq75MnZrCeHQ169fX7Nmzdq1a0tKSlpjEKnwTAedikOHDj1z5gxmPVrpf9SoBMR3QvijypwlgHNwck3mhg0bQkNDU1JSWulPjoNSaKQYuX37didP1yksY9NmSOHZdYrBo0ePJpSRM27ZQ/y1BMStLpCk8MqwNl77FQ6SPEZ+fv4zzzxDHNcHq/l//vq7omNdu3aNDhEXF4dPlBa9uQOHKCsrW8xyarcbNv9/4boExHdHMot8ZHx8/MSJExMSEkpLS/EQENQJNSdlgZ0rXBSK1MS4cePoEMhJ41tjn6bIrj2BHYegE3LRokWjRo3Co4Vb8AxxUQLiuyMkK3B9P3/+/OOPP75s2TKk4RDbmmNesQdFeypZeno6udXD/BxPfNIczvSfB4JpV2S1Bw4cuGLFCn3/xj6tLAHx3ZGNhWBMG8OHD/fx8amsrLRzQT1CprFPUwSI8XrixIn+/fsfPXoUe5br1WzchiTtfmlFM0inTp0KCgrav38/mG7ONeT2JCC+O3Jo6604eYRXVVW1fPnyadOmJScnA4XmcKZqthiviYmJHTp0oHgscSmSsWkTpV8u8Dv37dv34osv0tgUVhgR2tinlSUgvjuya9XxGOHR67lz53x9fd9991181RzaEINVLR7v3r3bw8MjOztb5kyfsXUT5dTqoQHx0qVLu3fvnpGRYdeWwcSh76QExHdHCIr4e2ObtG3bthdeeCEtLY0Cs57HwIVbbUrWQtJGXbj0b9++vW3btngaA4KosYPLUrQVjwDxhQsXvL29Fy9ejEtKWVmZyhcZY7dWloDYRLpy5crWrVvnzZtHfKAEzMYVm2DRdf7s7LMxTUh9V61a1aZNGws/90lt9tM86YcBWdo/nXWBgYFZWVlOdvBw+cYOrS8BsVkE7AoLC8lUbNmypaioCPHYxutUWHhJeotrK7uhFy76JLIo3bp1A9C607htwTNUVFQQwfRTz58/j6iPY6ktXZjhigTEZpHCk7eEGnHs5+dH8RgVuoBY4uIhY59bCFd8IEt64403/P39EdHV5hX4KlpGIi8vz9PT88MPP4R1gR3Cbm9757ctAbFZpHA9LuCbNWvW4MGDKRIXFxfL2m0/NpdLLLAThEbqQlf8sWPH2rRn7Okh8/Zk59UzUlJS6Bfu379f4iU3cYbgnDF2aH0JiM0iRFw7j/YuXbq0YcOGqVOn0iAP7Cra9JuxW2MCu7qeffZZius4Q/DtbUOs8GCxoKCArhXp6ekO7TEcYFfhYR+276QExGaRpNUcO7i6/MyZM126dImKirLwXf4S3x7iInw6xNh++umnIyMj4TFAoYv7aVQUdxMTE4cMGYLpcQRg+G/sXED8/13gAMDt3r2bLtm7du1ycioAcdQVKTzMsnO+mVDr2LEjVq53cPKrSZDRfmiICSuCE2nr1q0BAQG///473krNm5RpEQmIzSXwJ7FUTroNGjQID7yw8VSZsUNjwh5wJtAIjCL6Dz/8gH3iKxcjsZUX88Su6LWsrIx+Sa9evWg8pwddF39Sq0pAbDrpHJeXl5PjnDRp0o4dO2iQB5KMrRsTm946UfuLFy/26NGDDAAghlyEGDkHWau4IKf++eefh4WFHTt2jICWtScEG7vdcQmITSfYWYWNJr1euHChX79+8+fPx6Okja0bk74HUmpqqq+vLzlsGG5AqbhMHjIP1dXVFRUVM2bM6N+/f2FhISY7UP8uIrFQ4wJ/CKXkIqZNm/bUU09dvny5Pp2QsSerfoMDBw4MHz4ck2oSp8MQpI19bi2kq8kEe3l5LVy4kH5PDT+IBFUfAmKhvxIWpqBXioI0MiOUDx06VB9Q5RYQg1eEXnLD48ePpygOdkGeixFdZYKJ2ujo6IEDBx48eBDngKKl0iorK40d7oYExOaVk5MSyAzQCG/06NELFiywc7EYYipggs2t3xFd0Cw2NpZcNQoe0BcDRFCosoG2a5NteoTGRcDOd20UFxcPHjx43LhxWCwQDdDe9ZOhVSUgNq8AqI3XOCOqdu3aFRwc/NNPP6F23skFDI2GZCenMpKSknbv3k0GYOLEieSM8/PzqT3CMAhW2HbjBADZNSxEcQc7ciL49ddf37hxY3Z2NkHcJB9yxyQgNrUweHLw0Ipez50798ADDyxZskRfhKXRggp8RR76wQcfvPfee9u1a9emTZsdO3aUlZVRe6QaZF5URdZW7kHoRV+J7/MjxcXFkZ/esmVLeXm5jWUGB9xQAmLzSg+Hdq20kqzt9OnTyZ6WlJQcZ+kxtX5HAFdaWtqzZ0/iuG3bth4eHhkZGTZeqRKmVuH77OElYJRlLplX2OnSRm5u7rBhw0aMGHHt2jWKx1Ze5MXp8oTLnZSA2NQCx6pW507bZAk++OADCpAPP/ywj48PDDEiK9BUuNAMWTAaC3bo0KF79+6bNm2CSUCKTWJLrXKkV/gkcfDtUgqHYbINZEL8/f03b95M4RypPSSqhZ0QapowtEK8dLIcvL7ld999RwSTrxg0aJBDK5mHwHQFizZWr15Nbd58802K3MQohneI7oCYYjBtXL16leyKVXtoZEJCQr9+/eg8KSwshH+gjgjVOKPMJgGxeYWwh+CKDWJo8eLFXbp0eeihhwji+++/n671Mq8ErHBeGX6glkUOOC8vb+fOnWQP8C3MAJyJxNPI9PrZZ58RsqdPn6YG27ZtCwgIGDlyJAVgCtKob8aJof+Ym3+jKSQgdicRTBQyibCIiIjevXsTx3/88QeCJfFK22QA6KtJkyZNmDCB7CxFU3IFtB0cHDx37tyYmJhff/0VDpjsAQX1kJAQGvndd999ZH8J39DQUNoDRXFqAxeBDIl+IplTAmJ3EoKxwnPR77//vq+v75EjRwji/Pz8L774Ijw8nMAlo0yDv7fffnvVqlVEbXR09OzZs1FlT1/Nnz8/MTExJyeHLERcXNwTTzxB4ZwGf3379sWSyVjfEi4ZAVtALNTCsvCzdckS4FqflZX15ZdftmvX7qOPPjp69ChuxUPKAi7Wyenk4uJiB6fS0tPT/fz8OnfuTMiSY6ZQ3bFjx3vuuWfKlCmHDh2y8ZSybk4wCjQ5waqA2L2E/AC9ks11cPKYIq63t/c777yTmZmJyQjk0ZxaaQ7SFA5OPmCYuHfv3qVLl3p6elLYpkAeFRX11ltvkZH4+eef6RygPUta7aVbEKwKiN1LxBMyD3TRj42NfeWVVxYtWkTw2fkWf4RnzlLcEFCGtcUJQIM5uIVz584tW7YsMDCQYjPgBu6yluIAwcZfYEoJiN1AejiUOKVAqJGLIFfQq1cvMseYhiAR3GgDEFVt+Upk04CmyoaklkuLKJCPGjWKfMjFixfRwM4PXnAXF6FLQGxqKdqigDpPMifUXn31VRrJ5ebm2rmIQmr62AsQk8aPH9+zZ08a56HSTU/AwY24hQTEphbQhCS2qgTu/PnzIyIinLzo/G2bV5gKAjc/P3/t2rVz5sxJTU1VtNk+HMvYx6wSEJtXsja/AFLha+Pj4/v06YNVKGu44gz2t6kQg1cE47y8PF9f308++YT2Q29hrI0dTCwBsXll5zJfRcsNE1gUNT08PN577z2kIPSvmoQvZOPKYImL7iker1y50t/fn/avnzMW15bMMoMExOaVU1vjDJaXUDt48GCPHj0OHTqEIArajN1cE9FfUlICZOlsOXbs2IwZMyjM67N0tY0VeZpTAmJTy6k9pZ7i4smTJyMjI3/55RfC18YLPvxFDG74leETB5fyOLUnHdHGgQMHhg0blpmZiYwbuujtzSwBsXkFs4t5CuIpJiaGrvj4BC7iVgkEB8/VYRvsKtrz8/QP/681i9pXVFR4eXmFhYXhEGJgJ9QCQox08MwcbcyePdvPz48+p7fg7FYQGwjGxr+EmL4dO3Zs7969QTCObmhmTgmITS1gh6KcoKCgWbNm0VvcWoevGuVM0coykdCAxwWaOtOGLjgr1q1b165du+LiYowpDW1MKwGxeaXHzhpeum/8+PHh4eEqT7nBaaCNoZfKRMJMI77atYcawYSot4CYunz77bft27fPzc1FqtjQxrQSEJtXum0ATzTqWrp0qapNLINI3TnUFxiV+H5PCy+qCe/x1xDTh0lJSW3btj179ixKiAxtTCsBsXlVyzd16jdrvPzyy6tWrVK0++wRaI19CFBVcap2h2IrKi/KyL6UnZ9dY7PYnDabw2Z33HjUjRFhbRCZlpZGEP/2229IQjdk3ZwSEJta4BVe9qWXXoqOjla1SIzYqXMM5uoitGpNK0xevydmROhL05ZNn7zozf/4z5m/XkytlKuqHTVWh63aUmux3hgR6r2gI0eOPPLII6dOnYKTFhALtYBAsJPnIyZMmLBkyRKFM2t1sN682LCOo1WtDVn974ERATlq+uXqM1dqL0x+Z9IzrzyXL5flOcrs1NAhq1YF0bg+xLQRFxfXqVOnnJwcFHbW+yGmloDY7EJWgWimgd3MmTPVeqtUqQ2yaYB4ekyw74yB//ZfQQti5kSuXuA3aegTPp65tqISpZoglmyS6rhhKQwQr1+/niJxQUEB3ioiEgs1UwDUzsWWtBESEjJy5Eh8oqcOGkLsVGtfn/fi0KkDNqZsiDm8fvXhzf9Iiv2f4/uqq6+r1lrVKVMUrqaON/eSOY8xderUrl274rQREAu1gBAO9exEVFRUQEAA8gz4pD5nOo42tfbVyJEj5r2Qq16+rF7MUjNzlbwi9Xqps7xKquGsm+q0GXvJXL9Gtvu1115T6505biEBsamFOTmZHfDRo0cpGOfn51u19VXr21YdR7IT78Ut9J727N7T/12lFlSpxXv+uWfvif2FalVdKJadskWqC8UN7ASN5/r27Xv16lXMcuv5OPNLQGxqAVYgRXitW7du4cKFxDHGdrjvyCBJte/947u3Y2a+PMv/3U2R4esjA2dP+GDN0kpbhdVmsdscNRa71aaQzVa1AiCZE3nbtm0LDg62a0/kxXGNezelBMSmlqJNL6sMXGZmpoeHx4oVKzCFgUTyzT3I7DrL1fxrjiuJJ/ZtiN/4j4Qv/3nxt8zr2bWqvdpqISptVqfN4rTb6hZypZ3QrsrKyjZv3jxmzJjLly87WPDEDXduTgmIzS6JBZpJa9as8fT0PH/+PObzIERNBE5ZlUul0mq1yq7UVFVfL60sKqoqqZAtxY7qUtlmkZwqeV0Htau7swMpvPLy8gEDBixYsEDm4R1hrXBxpvGnmFUCYrMLmEo8RUd4kZcIDAyMiYkBshjk6RxzDzIfdUXz5TXlFgq7qpP+VdktjrozQbXUWp0UqxWVoi2Wq6LXxMTEcePG/fjjjxW8CjeqfwTEQi0g0Km/xfWdCCspKRk1alRCQkJRURFCKUL1DYjppcopVdmt1Xa7U7ZLCv2TFHIjMhliK0FPjkKWrLa6W/PJUdBgsVOnTmQkMNWMHYraCaGWkW4V9A1gTUZi5cqVQUFBe/bsQS5MD8Z13eilRpUqJHuZXbXWOQeikUKvRZKqKcrKErV2suvF/U7PP/98aGhoLa/6CnBt2kM9DL/HtBIQu5MAFsFXWVkZHR3dvn37b775hqIpcslYMqKOd4dcF3sVBloD2ynLTiZYPxNSUlI6duz4559/Sm51R11DCYjdSQrn2mp5yWuikOwEmQE/P7+oqCg84pM4ps/REvEb3gCpZdyZd/r06U2bNg0ZMmTy5MmXLl2iUwIFypqldj8JiN1JHEbrVu6x8fKVhHJSUtLHH3/s4+Ozfv162i4uLq7lJaqcLDgQeANqTPH78OHDYWFhY8aMiYiIoJGclR+0iG8l96mCN0hA7E5y8FPoFC5kgwdAEK3m5TGfe+65Pn36eHt7f/rpp7GxsadZycnJX3311datWwncnj17UgP6ioZxsrYyC9Zxc5r1eRyuSEDsZiovLwe+FFb1JS6JwtLS0oyMjDlz5gwdOrRbt25du3Z99NFHH3vssc6dOz/55JPkfb28vOjb7OxshHAbPwoEYZvOBDcqvGwoAbE7CbYVM2pIJvDKaTfWsYSLIC4LCwuvXr1KYfj48eMnT57Mysoi92zlB9zCFtv5ViVVe35H3VDwFveJuIUExO4nmF29TAc4AmKp3k0fkpavAPo6uGiJbbxiFHjTMdxKAuK/oZQGMrb4e0lALOT2EhALub0ExEJuLwGxkNtLQCzk9hIQC7m9BMRCbi8BsZDb638BSNjuGLjzH1gAAAAASUVORK5CYII=>

[image28]: <data:image/png;base64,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>

[image32]: <data:image/png;base64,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>
