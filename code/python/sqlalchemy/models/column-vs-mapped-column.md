# 2.0 Setup

## Column vs mapped\_column

The core difference is that Column is the legacy syntax used in SQLAlchemy 1.x, while mapped\_column is the modern syntax introduced in SQLAlchemy 2.0 to fully support modern Python type hinting, IDE autocomplete, and strict type checkers like Mypy

---
### Column (old)

```python
from sqlalchemy import Column, Integer, String

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), nullable=False)
```

- The Problem: Your IDE (like VS Code or PyCharm) sees `id` and `username` as instances of the class `Column`. If you try to write code like `user.username.lower()`, your IDE will likely highlight it as an error or refuse to autocomplete it, because it doesn't understand that `user.username` will actually be a Python string at runtime.

---
### `mapped_column` (new)

```python
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50))
```

- The Solution: By combining `Mapped[str]` with `mapped_column()`, you explicitly tell Python, your IDE, and Pydantic: *"At runtime, this attribute is a real Python string."* Autocomplete, type verification, and refactoring tools now work perfectly.
