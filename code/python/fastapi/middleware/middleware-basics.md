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

