---
title: SQLAlchemy ORM Setup（FastAPI）
aliases: [ORM setup, database entity]
tags: [python, fastapi, sqlalchemy]
created: 2026-08-03
related: ["[[04-sqlalchemy-session]]", "[[sqlite-notes]]"]
---

# SQLAlchemy ORM Setup（說明）

## Database entity / database schema

在 `models/` 資料夾定義 **database schema**。

- 這些 class 代表 PostgreSQL 或 SQL Server 裡的 table。

  ```text
      ├── models/         # Database Entities (EF Entities)
      │   ├── user.py
      │   └── document.py
  ```

---
## SQLAlchemy ORM setup

```text
├── db/              # Data Access Layer
│   ├── session.py   # DB Connection / Engine
│   └── base.py      # Base class for Models
```

---
### db/session.py（SQLAlchemy 2.0）

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

# CHANGE HERE: Add 'future=True'
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}, # Specific for SQLite
    echo=True,                                 # Optional: Logs all SQL to your terminal
    future=True                                # Forces SQLAlchemy 2.0 behaviors
)

# This remains the same
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Your dependency for FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- **Engine**：管理 database 連線和 SQL 的執行
- **SessionLocal**：建立 database session 的 factory（類似 database cursor）
- **Base**：所有 table model 都要繼承的 parent class
- **get_db()**：FastAPI dependency，替每個 request 提供乾淨的 database session

---
### schemas/user.py

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.models import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    full_name = Column(String, nullable=True)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

- 在 database 建立 users table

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

#### Pydantic 裡的 enum

```python
import enum

class OTPType(str, enum.Enum):  # Inheriting from 'str' is the "Pro Tip"
    LOGIN = "LOGIN"
    PASSWORD_RESET = "PASSWORD_RESET"
    PAYROLL_VIEW = "PAYROLL_VIEW"
```

為什麼寫 `(str, enum.Enum)`？繼承 `str` 之後，Pydantic 和 FastAPI 在 serialize 成 JSON 時會自動當成字串，避免 "Object is not JSON serializable" 錯誤。

```python
from pydantic import BaseModel, Field

class OTPCreate(BaseModel):
    email: str
    # Use the Enum class here!
    type: OTPType = OTPType.LOGIN
```
