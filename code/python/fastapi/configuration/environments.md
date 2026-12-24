# Configuration and Environments

## Overview

| Feature | ASP.NET Core (.NET) | FastAPI (Python) |
| :---- | :---- | :---- |
| **Storage** | appsettings.json | .env files |
| **Mapping Class** | public class AzureOptions { ... } | class Settings(BaseSettings): ... |
| **Access Pattern** | IOptions\<AzureOptions\> | get\_settings() Dependency |
| **Validation** | AddOptions\<T\>().Validate(...) | Native Pydantic Validation |

---
## pydantic-settings

Step 1: Create the .env

```ini
# .env
DATABASE_URL=postgresql://user:pass@localhost:5432/vector_db
OPENAI_API_KEY=sk-xxxx...
DEBUG_MODE=true
MAX_AI_RETRIES=3
```

Step 2: Create the Settings Model (The "Options" Class)

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr, HttpUrl

class Settings(BaseSettings):
    # Pydantic validates these types automatically
    database_url: str
    openai_api_key: SecretStr  # SecretStr hides the value in logs/print
    debug_mode: bool = False
    max_ai_retries: int = 3

    # Tell Pydantic to read from the .env file
    model_config = SettingsConfigDict(env_file=".env")

# Global instance (Singleton pattern)
settings = Settings()
```

- Pydantic looks for a match between the environment variable name (`OPENAI_API_KEY`) and your class attribute name (`openai_api_key`). It ignores case by default.

---
## Implementing Environments (Dev vs. Prod)

```python
import os
from functools import lru_cache

@lru_cache() # Caches the settings so we don't re-read the file every time
def get_settings():
    env = os.getenv("APP_ENV", "dev")
    if env == "prod":
        return Settings(_env_file=".env.prod")
    return Settings(_env_file=".env.dev")
```
