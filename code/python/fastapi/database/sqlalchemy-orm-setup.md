# SQLAlchemy ORM Setup (Explaination)

## Database Entity/Database Schema

In the `models/` folder, you define the **Database Schema**. 

- These classes represent your tables in PostgreSQL or SQL Server.  
    
  ```text
      ├── models/         # Database Entities (EF Entities)
      │   ├── user.py
      │   └── document.py
  ```

---

## SQLAlchemy ORM Setup

```text
├── db/              # Data Access Layer
│   ├── session.py   # DB Connection / Engine
│   └── base.py      # Base class for Models
```

---
### db/session.py (SQLAlchemy version 2.0)

from sqlalchemy import create\_engine  
from sqlalchemy.orm import sessionmaker, Session  
from sqlalchemy.ext.declarative import declarative\_base

SQLALCHEMY\_DATABASE\_URL \= "sqlite:///./test.db"

\# CHANGE HERE: Add 'future=True'  
engine \= create\_engine(  
    SQLALCHEMY\_DATABASE\_URL,   
    connect\_args={"check\_same\_thread": False}, \# Specific for SQLite  
    echo=True,                                 \# Optional: Logs all SQL to your terminal  
    future=True                                \# Forces SQLAlchemy 2.0 behaviors  
)

\# This remains the same  
SessionLocal \= sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base \= declarative\_base()

\# Your dependency for FastAPI  
def get\_db():  
    db \= SessionLocal()  
    try:  
        yield db  
    finally:  
        db.close()

- **Engine**: Manages database connections and SQL execution  
- **SessionLocal**: Factory for creating database sessions (like database cursors)  
- **Base**: Parent class that all table models inherit from  
- **get\_db()**: FastAPI dependency that provides a clean database session per request

---

### schemas/user.py

from sqlalchemy import Column, Integer, String, Boolean, DateTime  
from sqlalchemy.sql import func  
from app.models import Base

class User(Base):  
    \_\_tablename\_\_ \= "users"

    id \= Column(Integer, primary\_key\=True, index\=True)  
    email \= Column(String, unique\=True, index\=True, nullable\=False)  
    first\_name \= Column(String, nullable\=True)  
    last\_name \= Column(String, nullable\=True)  
    full\_name \= Column(String, nullable\=True)  
    hashed\_password \= Column(String, nullable\=False)  
    is\_active \= Column(Boolean, default\=True)  
    created\_at \= Column(DateTime(timezone\=True), server\_default\=func.now())  
    updated\_at \= Column(DateTime(timezone\=True), onupdate\=func.now())

- create a users table in database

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

#### Enum in Pydantic

```python
import enum

class OTPType(str, enum.Enum):  # Inheriting from 'str' is the "Pro Tip"
    LOGIN = "LOGIN"
    PASSWORD_RESET = "PASSWORD_RESET"
    PAYROLL_VIEW = "PAYROLL_VIEW"
```

Why `(str, enum.Enum)`? By inheriting from `str`, Pydantic and FastAPI will treat it as a string automatically when serializing to JSON. This prevents "Object is not JSON serializable" errors.

```python
from pydantic import BaseModel, Field

class OTPCreate(BaseModel):
    email: str
    # Use the Enum class here!
    type: OTPType = OTPType.LOGIN
```
