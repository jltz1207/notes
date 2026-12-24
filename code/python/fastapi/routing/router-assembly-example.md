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

