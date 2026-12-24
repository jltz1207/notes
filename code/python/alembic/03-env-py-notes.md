---
title: Alembic env.py
aliases: [env.py, target_metadata]
tags: [python, alembic]
created: 2026-08-03
related: ["[[02-core-workflow]]", "[[07-include-object]]"]
---

# env.py

## env.py 的注意事項

- 設定好 Base 之後，一定要 import **app.models（為了執行 app/models/`__init__.py`）**

```python
from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context
from app.db.session import Base
import app.models  # noqa: F401 — registers all OR

# this is the Alembic Config object, which provide
# access to the values within the .ini file in use

config = context.config
```

`app/models/__init__.py` 裡有：

- `from app.db.session import Base`
- `from .user import User`
- `from .user_collection import UserCollection`

作用：
- 執行 models 底下的檔案，註冊所有 table。
- Alembic 就能看到這些 table 的 metadata（在 Base 裡面）。
