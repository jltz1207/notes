---
title: SQLAlchemy Base
aliases: [DeclarativeBase, Base.metadata]
tags: [python, sqlalchemy, orm]
created: 2026-08-03
related: ["[[01-orm-vs-core]]"]
---

# Base

## Base

- ORM model 要繼承的 declarative base class

```python
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
```

**它做什麼：**

- 收集 model 的定義，例如 User、Post 等。
- 儲存 table 和 mapping 的 metadata。
- 讓 SQLAlchemy 知道這些 Python class 對應到 database table。
- 讓 `Base.metadata.create_all(engine)` 之類的功能可以使用。
