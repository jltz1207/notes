# Example

## `api.py` (The "Main Router Assembly")

This file is the **central hub**. Its only job is to import all the mini-routers from the `endpoints/` folder and "stitch" them together into one big versioned router.  
![][image33]

\-

## Endpoints/ (The "Individual Controllers")

![][image34]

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
![][image35]

**Flow**  
![][image36]

Success Status Code  
![][image37]

### Error Status Code

- 404

![][image38]

- status\_code=status.HTTP\_500\_INTERNAL\_SERVER\_ERROR,  
- status\_code=status.HTTP\_401\_UNAUTHORIZED	

[image33]: ../images/image33.png
[image34]: ../images/image34.png
[image35]: ../images/image35.png
[image36]: ../images/image36.png
[image37]: ../images/image37.png
[image38]: ../images/image38.png
