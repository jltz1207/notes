---
title: Compose 範例
aliases: [compose example]
tags: [docker, docker-compose, redis, postgresql, langgraph]
created: 2026-08-04
related: ["[[03-healthcheck]]", "[[02-env-and-depends-on]]", "[[04-operations]]"]
updated: 2026-10-29
---
# Compose 範例

## 1. langchain-academy：Redis + Postgres + LangGraph API

```yaml
volumes:
    langgraph-data:
        driver: local
services:
    langgraph-redis:
        image: redis:6
        healthcheck:
            test: redis-cli ping
            interval: 5s
            timeout: 1s
            retries: 5
        ports:
            - "6379:6379"
    langgraph-postgres:
        image: postgres:16
        ports:
            - "5432:5432"
        environment:
            POSTGRES_DB: postgres
            POSTGRES_USER: postgres
            POSTGRES_PASSWORD: postgres
        volumes:
            - langgraph-data:/var/lib/postgresql/data
        healthcheck:
            test: pg_isready -U postgres
            start_period: 10s
            timeout: 1s
            retries: 5
            interval: 5s
    langgraph-api:
        image: "my-image"
        ports:
            - "8123:8000"
        depends_on:
            langgraph-redis:
                condition: service_healthy
            langgraph-postgres:
                condition: service_healthy
        environment:
            REDIS_URI: redis://langgraph-redis:6379
            OPENAI_API_KEY: "your_openai_api_key"
            LANGSMITH_API_KEY: "your_langsmith_api_key"
            POSTGRES_URI: postgres://postgres:postgres@langgraph-postgres:5432/postgres?sslmode=disable
```

- **`image: redis:6`**：從官方 Redis 拉取，`6` 指的是 version 6。
- **`test: redis-cli ping`**：Redis 官方內建的 CLI 與指令，拿來當 healthcheck。
- **`ports: - "6379:6379"`**：左邊是 host，右邊是 container。
- `langgraph-api` 用 `condition: service_healthy` 等 Redis 和 Postgres 都 healthy 才啟動，見 [03-healthcheck.md](03-healthcheck.md)。
- 連線字串用 service 名稱當 hostname（`langgraph-redis`、`langgraph-postgres`），不是 `localhost`。

---
## 2. PostgreSQL 範例

Image：`postgres:16-alpine`，見 [Docker Hub: postgres](https://hub.docker.com/_/postgres)。

```yaml
version: '3.8'

services:
  postgres_db:
    image: postgres:16-alpine
    container_name: production-postgres
    restart: always  # 🔥 自動續命：如果伺服器重啟或資料庫意外崩潰，Docker 會自動幫它開機
    environment:
      POSTGRES_USER: jason        # 自訂管理員帳號（預設是 postgres）
      POSTGRES_PASSWORD: SecretPassword123  # 強烈建議線上環境要用複雜密碼
      POSTGRES_DB: core_hrmis     # 容器開機時，自動幫你建立好的預設資料庫名稱
    ports:
      - "5432:5432"
    volumes:
      - postgres_master_data:/var/lib/postgresql/data # 資料持久化地基
    networks:
      - backend_network

# ⚠️ 別忘了在最下面宣告你上面使用的 Volume 與 Network 命名空間
volumes:
  postgres_master_data:

networks:
  backend_network:
    driver: bridge
```

---
### 2.1 `environment` 怎麼變成資料庫設定

這些變數在 container 開機的那一瞬間，由 Docker engine 直接灌進 container 的記憶體（RAM）。

PostgreSQL 官方的程式（不限於 Docker）會讀這些變數，邏輯模擬如下：

```python
# 💡 這是在 PostgreSQL 官方原始碼（核心程式）裡的邏輯模擬：
user_env = os.getenv("POSTGRES_USER")
pass_env = os.getenv("POSTGRES_PASSWORD")

if 這是第一次開機:
    if pass_env is not None:
        # 軟體內部自動執行 SQL 指令
        execute_sql(f"ALTER USER {user_env ?? 'postgres'} WITH PASSWORD '{pass_env}';")
    else:
        print("錯誤：你沒給我密碼，老子拒絕開機！")
```

- PostgreSQL 的核心程式（PID 1）一開機，就去讀自己作業系統記憶體裡的 `POSTGRES_PASSWORD`。
- 發現值是 `SecretPassword123`，就在內部自動執行 `ALTER USER jason WITH PASSWORD 'SecretPassword123';`。
- 這一切都在 RAM 裡發生。

> 注意偽代碼的條件是「第一次開機」：volume 裡已經有資料時，之後改 `POSTGRES_PASSWORD` 不會更新既有的密碼（推論：依偽代碼條件，未實測）。

---
### 2.2 確認變數有沒有進去

方法一：進 container 印出環境變數。

```bash
# 1. 殺進容器的終端機
docker exec -it production-postgres sh

# 2. 印出容器內目前所有的環境變數
$ env
```

方法二：`docker inspect`，在輸出的 JSON 裡找 `"Env"` 欄位：

```bash
docker inspect production-postgres
```

```json
"Env": [
    "POSTGRES_USER=jason",
    "POSTGRES_PASSWORD=SecretPassword123",
    "POSTGRES_DB=core_hrmis",
    "PATH=/usr/local/sbin:/usr/local/bin..."
]
```

> 這也代表能執行 `docker inspect` 的人都看得到明文密碼（推論）。

---
### 2.3 修正安全問題：密碼移到 `.env`

```yaml
services:
  postgres_db:
    image: postgres:16-alpine
    container_name: production-postgres
    environment:
      # 🔥 告訴 Docker：開機時，去讀取 .env 檔案裡的對應數值！
      POSTGRES_USER: ${MY_DB_USER}
      POSTGRES_PASSWORD: ${MY_DB_PASSWORD}
      POSTGRES_DB: ${MY_DB_NAME}
```

- 執行 `docker compose up` 時，Compose 天生內建讀取 `.env` 的能力，不需要像 Python 一樣 `import os` 或呼叫 `load_dotenv()`。
- `.env` 的寫法見 [02-env-and-depends-on.md](02-env-and-depends-on.md) <u>Section 1</u>。
