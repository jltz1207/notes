---
title: pydantic-settings 深入：config 與 .env
aliases: [BaseSettings, settings priority]
tags: [python, fastapi, config, pydantic]
created: 2026-08-03
related: ["[[02-env-and-depends-on]]", "[[01-environments]]"]
---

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
| 1 | 手動直接傳入欄位值 | Settings(DATABASE\_URL="postgresql://tester:Pass111@localhost:5432/TestDB") |
| 2 | 由 Linux、Windows 或 Docker environment: 灌進去的變數 | <pre># 1. 先在作業系統記憶體裡寫入變數<br>$env:DATABASE_URL="postgresql://docker_user:Pass222@prod-server:5432/ProdDB"<br><br># 2. 執行程式<br>python main.py</pre> |
| 3  (沒有1&2，就無敵） | .env file  |  |
| 4 | python variable | <pre>from pydantic_settings import BaseSettings<br><br>class Settings(BaseSettings):<br>    # Database - PostgreSQL (URL-encode special chars in password: @ = %40)<br>    DATABASE_URL: str = "postgresql://postgres:P%40ssw0rd@localhost:5432/AsistAi<br><br>    # Optional: JWT secret, etc.<br>    SECRET_KEY: str = "a-string-secret-at-least-256-bits-long"<br>    ALGORITHM: str = "HS256"</pre> |

> [!note] 和原筆記的差異
> 原表格把 `Settings(_env_file=".env")` 也列在第 1 級。實測不是：`_env_file` 只是**指定第 3 級讀哪個檔**，環境變數（第 2 級）仍然優先，見下一節的實測輸出。

---
## Docker 裡的優先順序：環境變數一定贏過 `.env` 檔

> [!note] 查證
> 實測日期 2026-12-20，Python 3.14.6、python-dotenv 1.2.4、pydantic-settings 2.16.4。`<lab>` 代表 scratchpad 裡的拋棄式資料夾。

Compose 的 `env_file:` / `environment:` 送進 container 的值，對 app 來說就是**作業系統的環境變數**（[../../../../deploy/docker/05-compose/02-env-and-depends-on.md](../../../../deploy/docker/05-compose/02-env-and-depends-on.md) <u>Section 1.5</u>）。app 啟動時再讀 `.env` 檔，同名變數會怎樣？

**實測**：`<lab>/.env.dev` 寫的是 host 用的值，環境變數模擬 compose 送進來的值：

```text
# .env.dev
DATABASE_URL=postgresql://u:p@localhost:5432/AsistAi
ONLY_IN_DEV=dev_value

# 環境變數（像 compose 的 env_file 送進 container）
DATABASE_URL=postgresql://u:p@loginapi-postgres:5432/AsistAi
```

```python
load_dotenv(".env.dev")                  # python-dotenv，預設 override=False
load_dotenv(".env.dev", override=True)
Settings(_env_file=".env.dev")           # pydantic-settings
```

```text
load_dotenv           DATABASE_URL = postgresql://u:p@loginapi-postgres:5432/AsistAi
load_dotenv           ONLY_IN_DEV  = dev_value
load_dotenv(override) DATABASE_URL = postgresql://u:p@localhost:5432/AsistAi
BaseSettings          DATABASE_URL = postgresql://u:p@loginapi-postgres:5432/AsistAi
BaseSettings          ONLY_IN_DEV  = dev_value
```

- `load_dotenv()` 預設**不覆蓋**已存在的環境變數，只補上沒有的（`ONLY_IN_DEV`）。
- `override=True` 才會讓檔案蓋過環境變數；這時 container 會連到 `localhost`，連不上資料庫。
- `Settings(_env_file=...)` 也一樣：環境變數優先，檔案只補上缺少的。

> [!warning] bind mount 會把 host 的 `.env.dev` 帶進 container
> Compose 寫了 `- .:/app` 時，host 上的 `.env.dev`、`.env.prod` 都會出現在 container 的 `/app`。程式用 `APP_ENV` 選檔（`APP_ENV` 沒設就讀 `.env.dev`）時：
> - `env_file` 有的變數：用 `env_file` 的值（上面的實測）。
> - `env_file` 沒有、`.env.dev` 有的變數：**默默用 dev 的值補上**，不會有任何錯誤或警告。
>
> 要避免混用：`env_file` 裡寫明 `APP_ENV`，讓程式讀的檔和 compose 送進來的是同一套設定（推論：依上面的優先順序）。

---
## Why BaseSettings from pydantic?

- Inherantance to BaseSettubgs  
- BaseSettings has a custom \_\_init\_\_ method that performs a "Scanning Phase":
  1. **System Scan:** It looks at `os.environ` (your computer's global variables).
  2. **File Scan:** It looks for the `.env` file you defined in `Config`.
  3. **Merging:** It merges them. If `DATABASE_URL` is in your `.env` and also in your code, it **overwrites** the code's value with the `.env` value.

---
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

