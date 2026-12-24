---
title: typing 常用型別
aliases: [Literal, Annotated, Optional, Final]
tags: [python, typing]
created: 2026-08-03
related: ["[[protocol]]"]
---

# Typing Library

- from typing import …

---
## Literal

- 欄位只能是幾個特定值的其中一個
- 把輸入限制在一組類似 enum 的選項

```python
from typing import Literal

class Server(BaseModel):
    status: Literal["up", "down", "maintenance"]
```

---
## Annotated

- 在型別上附加 metadata，不影響型別本身
- 定義可重用的型別

```python
from typing import Annotated
from pydantic import BaseModel, Field

# Define a reusable type: A string that is always 3-10 characters
Username = Annotated[str, Field(min_length=3, max_length=10)]

class User(BaseModel):
    account_name: Username
    nickname: Username  # Both fields now share the same validation logic
```

---
## Any

- 可以是任何東西
- Pydantic **不會驗證**這個欄位

```python
from typing import Any
from pydantic import BaseModel

class Webhook(BaseModel):
    event_type: str
    raw_data: Any  # Could be anything
```

---
## Optional

- 可以是 null（`None`）

---
## Final

- 常數

```python
_ATX_HEADING_RE: Final[re.Pattern[str]] = re.compile(r"^ {0,3}#{1,6}\s+\S")
```
