# Alembic



- similar to Entity framework  
- is the "migration tool" that bridges the gap between your **Python models** and your **actual database schema**.  
- **Without Alembic**, if you add a `phone_number` column to your `User` model, your app will crash because the database table doesn't have that column.

---
# With FastAPI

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
