---
title: FastAPI Middleware
aliases: [middleware, BaseHTTPMiddleware]
tags: [python, fastapi, middleware]
created: 2026-08-03
related: ["[[02-di-concept-and-lifecycle]]", "[[misc-and-request]]"]
---

# Middleware

---
# Middleware

- 是一個 function，每個 request 到達 path operation 之前都會執行

---
## 生命週期

Request 進到 FastAPI server 時，依這個順序執行：

1. **Request 階段**：middleware 收到原始的 request。可以修改 header、檢查 cookie，或記錄來源 IP。
2. **呼叫下一層**：middleware 呼叫 `call_next(request)`，把 request 往裡面傳（下一個 middleware，或真正的 route 邏輯）。
3. **處理**：route function（例如 `@app.get("/")`）執行，產生 response。
4. **Response 階段**：response *經過* middleware 往回傳。使用者看到之前，middleware 可以修改 response（例如加上自訂的安全 header，或計算執行時間）。

---
## 結構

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
## Middleware vs dependencies

| 項目 | Middleware | Dependencies（`Depends`） |
| --- | --- | --- |
| **範圍** | **每個** request 都執行 | 只在**特定**的 route 執行 |
| **控制** | 全域、範圍廣 | 細部、針對性 |
| **複雜度** | 較難存取 DB 或特定 route 的邏輯 | 容易存取 DB、auth 和 path parameter |
| **Response** | 容易修改送出的 Response object | 不是設計來直接修改 Response object |

---
## CORS middleware

- FastAPI 已經內建

```python
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

origins = [
    "http://localhost:3000",  # Your React/Frontend URL
    "https://yourdomain.com",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```
