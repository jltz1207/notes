# env.py

## Notes for env.py 

- After setting up the Base, it has to import **app.models (to run the app.models.init)**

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

| app.models.\_\_init\_\_ `from app.db.session import Base` `from .user import User` `from .user_collection import UserCollection` run the file under models, registering all the table Alembic can see all metadata of these tables (inside the Base) |
| :---- |
