# Base

## Base

- the declarative base class that your ORM models inherit from

```python
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
```

| What it does: Collects model definitions like User, Post, etc. Stores metadata about tables and mappings Lets SQLAlchemy know these Python classes correspond to database tables Enables things like Base.metadata.create\_all(engine) |
| :---- |

