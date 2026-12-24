---
title: Column 與 mapped_column
aliases: [Column, mapped_column, Mapped]
tags: [python, sqlalchemy, model]
created: 2026-08-03
related: ["[[default-vs-server-default]]"]
---

# 2.0 Setup

## Column vs mapped_column

核心差別：

- Column：SQLAlchemy 1.x 的舊語法。
- mapped_column：SQLAlchemy 2.0 的新語法，完整支援現代的 Python type hint、IDE autocomplete，以及 Mypy 之類嚴格的 type checker。

---
### Column（舊）

```python
from sqlalchemy import Column, Integer, String

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), nullable=False)
```

- **問題**：IDE（例如 VS Code 或 PyCharm）把 `id` 和 `username` 看成 `Column` class 的 instance。寫 `user.username.lower()` 時，IDE 可能標成錯誤，或不提供 autocomplete，因為它不知道 `user.username` 在 runtime 其實是 Python 字串。

---
### `mapped_column`（新）

```python
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50))
```

- **解法**：把 `Mapped[str]` 和 `mapped_column()` 合起來用，就是明確告訴 Python、IDE 和 Pydantic：*「在 runtime，這個 attribute 是真正的 Python 字串。」* Autocomplete、型別檢查和重構工具就都能正常運作。
