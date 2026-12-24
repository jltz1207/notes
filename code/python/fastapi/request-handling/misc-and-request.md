---
title: FastAPI Request object 與其他用法
aliases: [Request, request.state]
tags: [python, fastapi, request]
created: 2026-08-03
related: ["[[middleware-basics]]"]
---

# highlighted function

```python
user = dict(username="jose", age=25)
user = {"username": "jose", "age": 25}
```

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

```python
from fastapi import APIRouter, Depends, HTTPException, Request

@router.post("/login", response_model = UserDto)
async def login(loginModel: LoginModel, request:Request, db:Session = Depends(get_db)):
    ...
```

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

