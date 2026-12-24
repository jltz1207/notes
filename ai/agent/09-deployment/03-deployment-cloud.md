---
title: Deployment（Cloud）
aliases: [langgraph build, LangGraph Platform, Docker deployment]
tags: [langgraph, agent, deployment, docker, redis, postgres]
created: 2026-08-17
related: ["[[04-host-connecting-and-threads]]", "[[02-langgraph-json-and-agent]]"]
updated: 2026-10-28
---
# Deployment（Cloud）

## 1. 課程 notebook 的學習順序

**① `creating.ipynb`（從這裡開始）**
- **內容**：LangGraph application 怎麼從本地 script 轉成 production-ready 的 container service。
  - 帶你設定 config 檔（例如 `langgraph.json`）和 dependency。
- **為什麼先學**：要先學會把 graph 打包，才能透過 server 和它互動。

**② `connecting.ipynb`**
- **內容**：知道怎麼初始化 deployment 後，學怎麼在 Python script 裡用 `langgraph-sdk` 遠端連上它、開始對話 thread、透過 cloud 讀回 state。
- **為什麼接著學**：把 graph 當成真正的 API backend。
- 見 [04-host-connecting-and-threads.md](04-host-connecting-and-threads.md)。

**③ `double-texting.ipynb`**
- **內容**：agent 還在跑背景 loop 時，真實 user 又送了第二則 message 會怎樣。
  - 教你 server 怎麼用 `enqueue`、`interrupt` 或 `reject` 這類選項維持乾淨的資料界線。
- **為什麼接著學**：在做真正的 app 之前，並發控制非常重要。

**④ `assistant.ipynb`（在這裡結束）**
- **內容**：總結性的檔案，教你用「Assistants」設定功能。
  - 讓你對**同一個正在執行的 graph 結構**，即時套用完全不同的 backend 變化（改指示、model 或設定）。
- **為什麼最後學**：整合前三個 notebook 學到的東西。

---
## 2. Docker

### 2.1 Build Docker image

```bash
$ cd module-6/deployment
$ langgraph build -t my-image
```

LangGraph CLI 讀取專案目錄裡的設定檔（通常是 `langgraph.json`），執行一個多步驟的 build 自動化 pipeline：

```text
    [ Your Code Directory ]
   (langgraph.json + graphs + code)
              |
              ▼
+----------------------------+
| langgraph build -t ...     |
+----------------------------+
              | 1. Generates custom Dockerfile
              | 2. Installs dependencies
              | 3. Embeds LangGraph API server
              ▼
   [ Final Docker Image ]
        ("my-image")
```

- **產生自訂的 Dockerfile**：動態產生一個專門最佳化、能有效率執行 LangGraph 架構的 Dockerfile。
- **安裝系統與 Python dependency**：讀 `requirements.txt` 或 `pyproject.toml`，把所有 package（例如 `langchain`、`pydantic`、`psycopg`）裝進 container 的隔離層。
- **嵌入 LangGraph Server API**：自動把官方 LangGraph API server 的 code 注入 image。
  - 這把你的 Python graph code 變成一個現成的 web service，開放 `/threads`、`/runs`、`/stream` 這類 endpoint。

---
### 2.2 用 yml 建 Docker container

用提供的 `docker-compose.yml`，依定義的 service 建出三個獨立的 container：
- **`langgraph-redis`**：用官方 Redis image 建一個新 container。
- **`langgraph-postgres`**：用官方 Postgres image 建一個新 container。
- **`langgraph-api`**：用你預先 build 好的 image 建一個新 container。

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

- `langgraph-api` 對外是 port `8123`（container 內是 `8000`），要等 Redis 和 Postgres 的 healthcheck 都通過才會啟動。

---
## 3. Recompile：server 幫你換上 production 的 persistence

### 3.1 Redis recompile（給 checkpointer）

用 `langgraph build -t my-image` 時，**LangGraph compiler 會拿掉你本地的設定，自動注入它自己的 production 等級 Redis checkpointer**。

**本地架構**

```python
# Your local code:
graph = builder.compile()
```

- Python 檔裡沒傳任何 checkpointer，所以在本地是完全「stateless」地執行，code 一跑完就忘了對話歷史。

**Docker 架構**

條件一，安裝 package：

```text
langgraph-checkpoint-redis>=0.1.0
redis>=5.0.0
```

條件二，環境變數：`-e REDIS_URI="foo"`

執行 `langgraph build`、並用 `REDIS_URI="foo"` 啟動 Docker container 時，LangGraph Cloud / Platform server 會在幕後動態**重新 compile** 你的 graph，實際上強迫它這樣執行：

```python
# What the LangGraph Docker server executes behind the scenes for you:
from langgraph.checkpoint.redis import RedisSaver
from redis import Redis

# 1. It extracts your 'REDIS_URI' environment variable
production_redis = Redis.from_url(os.environ["REDIS_URI"])
production_checkpointer = RedisSaver(production_redis)

# 2. It automatically attaches it to YOUR graph definition
graph = builder.compile(checkpointer=production_checkpointer, store=your_postgres_store)
```

---
### 3.2 Postgres recompile（給 MemoryStore）

同樣地，`langgraph build -t my-image` 時，**LangGraph compiler 會拿掉你本地的設定，自動注入它自己的 Postgres store**。

要讓 container 自動為跨 thread 的 long-term memory（也可以包含 short-term checkpointer）注入 PostgreSQL，一樣要滿足兩個條件：

條件一，安裝 package：

```text
langgraph-checkpoint-postgres>=0.1.0
psycopg[binary]>=3.1.0
```

條件二，環境變數：

```text
-e DATABASE_URI="postgresql://postgres:password@localhost:5432/my_agent_db"
```

```python
# What the Docker container executes behind the scenes by combining your variables:
from langgraph.checkpoint.redis import RedisSaver
from langgraph.store.postgres import PostgresStore
from redis import Redis
from psycopg_pool import ConnectionPool

# 1. Container configures Redis for Short-Term (MessagesState)
redis_client = Redis.from_url(os.environ["REDIS_URI"])
production_checkpointer = RedisSaver(redis_client)

# 2. Container configures Postgres for Long-Term (store.put / store.search)
pg_pool = ConnectionPool(conninfo=os.environ["DATABASE_URI"])
production_store = PostgresStore(pg_pool)
production_store.setup()  # Automatically runs migrations to create tables

# 3. It compiles YOUR clean Python script with BOTH production plumbing pieces
graph = builder.compile(
    checkpointer=production_checkpointer,
    store=production_store
)
```

> [!note] 環境變數名稱不一致
> <u>Section 2.2</u> 的 `docker-compose.yml` 用的是 `POSTGRES_URI`，這裡用的是 `DATABASE_URI`。原筆記沒有說明哪個才是 server 實際讀的名稱，使用前要對照你 lock 的版本確認。

---
### 3.3 `langgraph build` 裡的魔法

`langgraph build` 會建立一個 Docker image：

```text
[ Your Python File ]  ──▶  langgraph build  ──▶  [ Docker Image ]
   (The Blueprint)                                (The Complete Factory)
                                                   Contains:
                                                   • Your code
                                                   • Production server engine
                                                   • Database adapters
```

這個 image 被寫死成會去找環境變數：
- image 裡內建的 server 引擎被明確設計成會讀取它所在機器的環境變數。
- 用 `docker run` 啟動 image、並提供 `-e REDIS_URI="..."` 和 `-e DATABASE_URI="..."` 時，image 裡的 server 引擎醒來後，執行的啟動流程如下：

```text
Docker Container Starts
        |
        ▼
Is REDIS_URI present in env?
├──▶ YES: Instantiate RedisSaver()
        |
        ▼
Is DATABASE_URI present in env?
├──▶ YES: Instantiate PostgresStore()
        |
        ▼
[ Automatically inject both into your Graph ]
```

> 所以 `agent.py` 裡不要自己傳 checkpointer（見 [02-langgraph-json-and-agent.md](02-langgraph-json-and-agent.md) <u>Section 2.4</u>），交給 server 依環境變數注入。
