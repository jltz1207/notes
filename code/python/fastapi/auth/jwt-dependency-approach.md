# JWT (Dependency Approach)

## First Approach: Security Dependencies

- dependencies approach  
- **Cons:** need pass dependencies in every request

![][image54]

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
- ![][image55]  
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

[image54]: ../images/image54.png
[image55]: ../images/image55.png
