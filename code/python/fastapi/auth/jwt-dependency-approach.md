---
title: JWT（dependency 做法）
aliases: [JWT, python-jose, get_current_user]
tags: [python, fastapi, auth, jwt]
created: 2026-08-03
related: ["[[02-di-concept-and-lifecycle]]"]
---

# JWT (Dependency Approach)

## 做法一：Security dependencies

- 用 dependency 的做法
- **缺點**：每個 request 都要傳入 dependency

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

## 1. uv add "python-jose[cryptography]"

---
## 2. createToken function（jwtService）

```python
from datetime import datetime, timedelta, timezone
from jose import jwt
from core import settings

class JwtService:
    @staticmethod
    def create_token(payload: dict) -> str:

        to_encode = payload.copy()
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

jwt_service = JwtService()
```

---
## 3. get_current_user function

- 處理登入之後的 request
- 從 request header 取出 token

---
### **做法一：Security dependencies（建議，RECOMMEND）**

```python
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import get_db # Assuming you have a get_db dependency

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

SECRET_KEY = "your-super-secret-key-change-me"
ALGORITHM = "HS256"

async def get_current_user(token: str = Depends(oauth2_scheme), db:Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        payloadEmail: str = payload.get("sub")
        if payloadEmail is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.execute(select(User).where(User.email == payloadEmail)).scalars().first()

    return user
```

- 用 dependency 的做法
- **2. 它會在 Swagger docs 產生「鎖頭」圖示**

  `tokenUrl="token"` 專門給互動式文件（`/docs`）使用。
  - **「Authorize」按鈕**：在 Swagger 頁面上方加一個按鈕。
  - **登入流程**：按下按鈕並輸入 username / password 後，瀏覽器會對你定義的 URL（`/token`）送出 `POST` request，取得 JWT。
  - **自動保存**：在 docs「登入」之後，Swagger 會把 token 自動附加到之後從 UI 送出的每個 request。
- **oauth2_scheme**：route 用了這個 dependency 時，它會檢查 request 的 header：找到 `Authorization`，確認開頭是 `Bearer`，再回傳後面的字串。
* **輸入**：Authorization: Bearer abc123xyz
* **輸出**：abc123xyz

---
## 4. Routes

```python
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Depends, HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.jwtService import JwtService

@app.post("/token")
async def login(loginModel: UserLogin, db: Session = Depends(get_db)):

    ...
  # after success
    jwtToken = JwtService.create_token({"sub": loginModel.email})

    return {
        "jwtToken": jwtToken,
        "token_type": "bearer"
    }

#################################################

@app.get("/users/me")
async def read_users_me(current_user: dict = Depends(get_current_user)):
    """
    A protected route that requires a valid JWT.
    """
    return {"message": "Success!", "user": current_user}
```
