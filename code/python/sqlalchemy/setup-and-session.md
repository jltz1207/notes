# Setup

## Initialize DBSession

- set up orm object (table)  
- create connectioon pool  
- create DBSession **callable object** (object being accessed by function)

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

| init table with Base ```python
class School(Base):
    __tablename__ = 'school'
    id = ...
    name = ...
```
 |
| :---- |

---

## Open session \=\> Run transaction \=\> Close session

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

## Create all Table in DB (in code)

app/main.py

from app.models import Base  \# Import to register models

\# Create tables on startup (development only; use Alembic for production)  
Base.metadata.create\_all(bind\=engine)

- **Table Creation:** Base.metadata.create\_all() creates all tables defined in your models  
- **Model Registration**: Importing Base ensures all models are registered

