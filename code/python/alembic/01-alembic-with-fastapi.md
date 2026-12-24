---
title: Alembic 與 FastAPI
aliases: [Alembic, db session, Alembic FastAPI]
tags: [python, alembic, fastapi, sqlalchemy]
created: 2026-08-03
related: ["[[04-complicated-cases]]"]
---

# Alembic

- 類似 Entity Framework 的 migration
- 是連接 **Python model** 和**實際 database schema** 的 migration tool
- **沒有 Alembic 的話**：在 `User` model 加了 `phone_number` 欄位，但 database table 沒有這個欄位，應用程式就會 crash

---
# 搭配 FastAPI

## app/db/session.py

```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Create SQLAlchemy engine
# engine = create_engine(settings.DATABASE_URL)

engine = create_engine(
    settings.DATABASE_URL,
    echo=True,                  # Optional: Logs all SQL to your terminal
    future=True                 # Forces SQLAlchemy 2.0 behaviors
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---
## app/models/user.py

```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.schemas import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, nullable=False)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```
