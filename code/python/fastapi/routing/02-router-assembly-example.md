---
title: Router 組合例子
aliases: [APIRouter example, api.py]
tags: [python, fastapi, routing]
created: 2026-08-03
related: ["[[01-router-structure-and-tags]]"]
---

# 例子

## `api.py`（組合主要的 router）

這個檔案是**中心**。唯一的工作是 import `endpoints/` 資料夾裡的所有小 router，組合成一個有版本的大 router。

```python
from fastapi import APIRouter
from app.api.v1.endpoints import users, ai_tasks

# This is the "Master Router" for Version 1
api_router = APIRouter()

# We "Include" the sub-routers and give them a prefix (URL path)
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(ai_tasks.router, prefix="/ai", tags=["AI Engineering"])
```

---
## Endpoints/（各個 controller）

例子（`app/api/v1/endpoints/users.py`）：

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

---
## 連接（在 [`main.py`](http://main.py)）

```python
# app/main.py
from fastapi import FastAPI
from app.api import users, items  # Import your modules

app = FastAPI()

# Include the routers with prefixes and tags
app.include_router(
    users.router,
    prefix="/users",
    tags=["Users"]
)

app.include_router(
    items.router,
    prefix="/items",
    tags=["Items"]
)

@app.get("/")
async def root():
    return {"message": "Main Entry Point"}
```

---
## Query parameters

- url: http://127.0.0.1:8000/api/v1/users/info?id=1&value=data

```python
@router.get("/info")
async def getInfo(
    id:int = 0,
    value:str | None = None
):
    return {"id": id, "value": value}
```

---
## Status code

### raise HTTPException(...)

一般 function 用 `return` 回傳資料。但出錯時（例如找不到 user），你不是要回傳資料，而是要**中斷整個流程**，直接跳到錯誤的 response。

```python
# 1. Client asks for User 99
# 2. Code checks DB... not found.
raise HTTPException(status_code=404, detail="Not Found")

# 3. Everything below this line is CANCELLED.
# 4. Client receives:
#    HTTP/1.1 404 Not Found
#    { "detail": "User with ID 99 was not found" }
```

**流程**

1. **立刻停止**：Python 立刻停止執行目前的 function。`raise` *之後*的 code **永遠不會**執行。
2. **往上傳**：exception 一層層往上傳（Services -> Routers），直到 **FastAPI exception handler**。
3. **轉成 JSON**：FastAPI 接住這個 `HTTPException` object，轉成標準的 JSON response。
4. **網路回應**：server 把 HTTP response 送給瀏覽器 / client，status code 是 404，body 裡是你的 `detail` 訊息。

成功的 status code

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
### 錯誤的 status code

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

- status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
- status_code=status.HTTP_401_UNAUTHORIZED
