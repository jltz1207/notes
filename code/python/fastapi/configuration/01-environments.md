---
title: FastAPI 設定與環境
aliases: [pydantic-settings, dev vs prod]
tags: [python, fastapi, config]
created: 2026-08-03
related: ["[[02-pydantic-settings-deep-dive]]"]
---

# Configuration and Environments

## 總覽

| 項目 | ASP.NET Core（.NET） | FastAPI（Python） |
| :---- | :---- | :---- |
| **儲存** | appsettings.json | .env 檔 |
| **對應的 class** | public class AzureOptions { ... } | class Settings(BaseSettings): ... |
| **存取方式** | `IOptions<AzureOptions>` | get_settings() dependency |
| **驗證** | `AddOptions<T>().Validate(...)` | Pydantic 原生的驗證 |

---
## pydantic-settings

Step 1：建立 .env

```ini
# .env
DATABASE_URL=postgresql://user:pass@localhost:5432/vector_db
OPENAI_API_KEY=sk-xxxx...
DEBUG_MODE=true
MAX_AI_RETRIES=3
```

Step 2：建立 Settings model（相當於 "Options" class）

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

- Pydantic 會比對環境變數名稱（`OPENAI_API_KEY`）和 class attribute 名稱（`openai_api_key`），預設不分大小寫。

---
## 實作不同環境（Dev vs Prod）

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
