# config (.env)

## core/config.py

- split up env to .env.prod & .env.dev  
- centralizes all app configuration, making it easy to switch databases or environments.

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
import os

class Settings(BaseSettings):
    # Database - PostgreSQL (URL-encode special chars in password: @ - %40)
    DATABASE_URL: str = "postgresql://postgres:P%40sssword@localhost:5432/AsistAi"

    # Optional: JWT secret, etc.
    SECRET_KEY: str = "a-string-secret-at-least-256-bits-long"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # ChromaDB settings
    CHROMA_PERSIST_DIRECTORY: str = "./chroma_data"
    CHROMA_COLLECTION_NAME: str = "users_knowledge"

    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_API_KEY: str = ""

    model_config = SettingsConfigDict(env_file=None)

app_env = os.getenv("APP_ENV", "dev")

if app_env == "prod":
    settings = Settings(_env_file=".env.prod")  # docker
else:
    settings = Settings(_env_file=".env.dev")  # local
```

\_env\_file (argument)

- comes from **BaseSettings**  
- passing a configuration argument to **BaseSettings.\_\_int\_\_**

can’t comment out keys \-\> keys have to match with .env’s

| Run的時候 | Docker yml |
| :---- | :---- |
| <pre># 🟢 想要跑 Dev 環境：<br>$env:APP_ENV="dev"; python main.py<br><br># 🚀 想要跑 Prod 環境：<br>$env:APP_ENV="prod"; python main.py</pre> | <pre>services:<br>  asist_ai_api:<br>    image: asist_ai:v1<br>    environment:<br>      - APP_ENV=dev  # 灌入</pre> |

---

## Priority

| priority | description | code/cmd |
| :---- | :---- | :---- |
| 1 | 手動直接傳入  | Settings(\_env\_file=”.env”) , Settings(DATABASE\_URL="postgresql://tester:Pass111@localhost:5432/TestDB") |
| 2 | 由 Linux、Windows 或 Docker environment: 灌進去的變數 | <pre># 1. 先在作業系統記憶體裡寫入變數<br>$env:DATABASE_URL="postgresql://docker_user:Pass222@prod-server:5432/ProdDB"<br><br># 2. 執行程式<br>python main.py</pre> |
| 3  (沒有1&2，就無敵） | .env file  |  |
| 4 | python variable | <pre>from pydantic_settings import BaseSettings<br><br>class Settings(BaseSettings):<br>    # Database - PostgreSQL (URL-encode special chars in password: @ = %40)<br>    DATABASE_URL: str = "postgresql://postgres:P%40ssw0rd@localhost:5432/AsistAi<br><br>    # Optional: JWT secret, etc.<br>    SECRET_KEY: str = "a-string-secret-at-least-256-bits-long"<br>    ALGORITHM: str = "HS256"</pre> |

---

## Why BaseSettings from pydantic?

- Inherantance to BaseSettubgs  
- BaseSettings has a custom \_\_init\_\_ method that performs a "Scanning Phase":
  1. **System Scan:** It looks at `os.environ` (your computer's global variables).
  2. **File Scan:** It looks for the `.env` file you defined in `Config`.
  3. **Merging:** It merges them. If `DATABASE_URL` is in your `.env` and also in your code, it **overwrites** the code's value with the `.env` value.

### Pydantic’s Pros

| Feature | `.env` Only | `config.py` |
| :---- | :---- | :---- |
| Type Validation | ❌ | ✅ |
| IDE Autocomplete | ❌ | ✅ |
| Default Values | ❌ | ✅ |
| Error Messages | ❌ (vague) | ✅ (clear) |
| Documentation | ❌ | ✅ |

(A) Automatic .env Loading

- It automatically looks for a file named `.env`  
- It reads the keys (like `DATABASE_URL`).  
- If it finds them in `.env`, it uses those values.  
- If it **doesn't** find them, it falls back to your defaults (like `"sqlite:///./test.db"`)

(B) Type Validation 

- allows type like int instead of just string in .env  
- .env always strings

