# highlighted function

user \= dict(username="jose", age=25)  
user \= {“username”: “jose”, “age”: 25}

- to py dictionary

# request

## pass request (without pydantic model)

![][image59]  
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

![][image60]

---

## 

[image59]: ../images/image59.png
[image60]: ../images/image60.png
