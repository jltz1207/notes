---
title: SQLAlchemy session 設定
aliases: [sessionmaker, create_engine, create_all]
tags: [python, sqlalchemy, session]
created: 2026-08-03
related: ["[[04-sqlalchemy-session]]"]
---

# Setup

## 初始化 DBSession

- 設定 orm object（table）
- 建立 connection pool
- 建立 DBSession **callable object**（可以像 function 一樣呼叫的 object）

```python
# 导入:
from sqlalchemy import Column, String, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import declarative_base

# 创建对象的基类:
Base = declarative_base()

# 定义User对象:
class User(Base):
    # 表的名字:
    __tablename__ = 'user'

    # 表结构:
    id = Column(String(20), primary_key=True)
    name = Column(String(20))

# 初始化数据库连接:
engine = create_engine('mysql+mysqlconnector://root:password@localhost:3306/test')  # db url
# 创建DBSession类型:
DBSession = sessionmaker(bind=engine)
```

用 Base 初始化 table：

```python
class School(Base):
    __tablename__ = 'school'
    id = ...
    name = ...
```

---
## 開 session → 執行 transaction → 關 session

```python
# 创建Session:
session = DBSession()
# 创建Query查询，filter是where条件，最后调用one()返回唯一一行. 如果调用all()则返回所有行:
user = session.query(User).filter(User.id=='5').one()
# 打印类型和对象的name属性:
print('type:', type(user))
print('name:', user.name)
# 关闭Session:
session.close()
```

---
## 在 DB 建立所有 table（用 code）

app/main.py

```python
from app.models import Base  # Import to register models

# Create tables on startup (development only; use Alembic for production)
Base.metadata.create_all(bind=engine)
```

- **建立 table**：Base.metadata.create_all() 建立 model 裡定義的所有 table
- **註冊 model**：import Base 可以確保所有 model 都有註冊
