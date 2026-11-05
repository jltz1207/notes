---
tags: [docker, docker-compose, env, depends-on]
created: 2026-08-04
updated: 2026-10-29
---
# 環境變數與啟動順序

## 1. 用 `.env` 管理設定與機密

### 1.1 為什麼

- **安全性**：`docker-compose.yml` 變成純粹的「架構規格書」，裡面沒有任何一行明文密碼。
    - 可以安全地把 Compose 檔分享給同事，或推上 Git。
- **靈活性**：從本地開發環境（dev）搬到正式環境（prod）時，完全不需要改 `docker-compose.yml`。
    - 只要在不同的伺服器上準備不同的 `.env`。

---
### 1.2 怎麼用

**① 建立 `.env`**

```bash
# .env 檔案（記得把這個檔案加入 .gitignore，絕對不能推上 GitHub！）
POSTGRES_USER=jason_admin
POSTGRES_PASSWORD=SuperSecretPassword2026
DB_NAME=hrmis2_db
GEMINI_API_KEY=AIzaSyYourActualSecretKeyHere
```

**② 在 `docker-compose.yml` 用 `${VAR}` 引用**

```yaml
services:
  ai-agent:
    build: .
    container_name: my-ai-agent
    environment:
      # 將 .env 裡的 API Key 注入給 Python 智能體使用
      - GEMINI_API_KEY=${GEMINI_API_KEY}
      - DATABASE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@my-postgres-db:54...
    networks:
      # ...
```

- `DATABASE_URL` 那行在原截圖中被截斷（`@my-postgres-db:54...`）。

同樣寫法也用在資料庫 service 本身：

```yaml
environment:
  POSTGRES_USER: ${POSTGRES_USER}
  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
  POSTGRES_DB: ${POSTGRES_DB}
```

> `docker compose up` 時，Compose 會自動讀取同目錄的 `.env`，不需要像 Python 一樣 `import os` 或呼叫 `load_dotenv()`
>
> - Compose 讀 `.env` 會經過以下四步，全部在 host 上、container 建立之前完成：
>
>```mermaid
>flowchart LR
>    A["① 解析 .env<br>POSTGRES_USER=jason_admin"] --> B["② 和 shell 環境變數合併<br>shell 有同名就用 shell 的"]
>    B --> C["③ 替換 YAML 裡的 ${VAR}<br>${POSTGRES_USER} → jason_admin"]
>    C --> D["④ 用替換後的 YAML 建 container<br>environment 才進 container"]
>```

<br/>

> **為什麼 `.env` 要放在 `docker-compose.yml` 旁邊**（引自官方文件，未實測，查證日期 2026-11-05）：
>
> Compose 只會到**專案目錄**找一個名字剛好叫 `.env` 的檔案；專案目錄預設就是 `docker-compose.yml` 所在的目錄。不用另外設定，也不會找別的檔名。
>
> ```text
> /home/me/my-agent/
> ├── docker-compose.yml
> └── .env
> ```
>
> ```bash
> $ cd /home/me
> $ docker compose -f my-agent/docker-compose.yml up
> ```
>
> - 專案目錄是 `my-agent/`（YAML 所在的位置），所以讀的是 `my-agent/.env`，不是 `/home/me/.env`。
> - `.env` 和 YAML 綁在一起，從哪個目錄執行，替換出來的值都一樣（推論）。
> - 舊版 Compose（v1 和早期 v2）是從 terminal 目前所在的目錄找 `.env`，換個目錄執行就可能讀不到。
>
> | 做法 | 效果 |
> |---|---|
> | `--env-file .env.prod` | 改讀這個檔案，不讀預設的 `.env`（見 <u>Section 1.3</u>） |
> | `--project-directory <dir>` | 換一個專案目錄，就去 `<dir>/.env` 找 |
> | 什麼都不加 | 讀 YAML 旁邊的 `.env`；找不到也不報錯，沒定義的 `${VAR}` 會變成空字串並發出警告 |
>
> `.env` 會被讀到，只是因為 Compose 預設去「YAML 旁邊」找這個固定檔名，不是什麼通用機制。

---
### 1.3 指定別的 env 檔

不同環境用不同檔案時，用 `--env-file` 指定：

```bash
docker compose --env-file .env.prod up -d
```

---
### 1.4 `environment:` 有沒有 `-`：list 和 map 兩種寫法

> 本節引自官方文件，未實測，查證日期 2026-11-05。

`environment:` 有兩種寫法：
- 有 `-` 的是 YAML 的 **list（陣列）**。
- 沒有 `-` 的是 YAML 的 **map（key-value）**。

> 兩種 Compose 都接受，效果一樣。

<u>Section 1.2</u> 的兩個 service 剛好各用一種：

```yaml
# ai-agent：list 寫法，每一項是一個 "KEY=VALUE" 字串
environment:
  - GEMINI_API_KEY=${GEMINI_API_KEY}

# 資料庫：map 寫法，KEY: VALUE
environment:
  POSTGRES_USER: ${POSTGRES_USER}
```

---
## 2. `depends_on`：控制啟動順序

Docker Compose 預設**同時**啟動所有服務。為了避免 AI agent 因為資料庫還沒準備好而閃退，在 `ai-agent` 底下加上 `depends_on`：

```yaml
depends_on:
  - my-postgres-db
```

執行 `$ docker compose up -d` 時：
1. Compose 看到 `ai-agent` 依賴 `my-postgres-db`。
2. 先去啟動 `my-postgres-db`。
3. 等 `my-postgres-db` 的 container 建立並跑起來後，才啟動 `ai-agent`。

---
### 2.1 陷阱：`depends_on` 不保證服務已經 ready

> [!warning]
> `depends_on` 只保證 **container 開機（Running）的順序**，不保證 **container 裡的軟體已經準備好（Ready）**。

- PostgreSQL container 雖然啟動了（Running），但內部要花 3–5 秒初始化資料夾、建立系統資料表。
- 這 5 秒內資料庫其實還無法接受連線。
- `ai-agent` 緊接著開機，依然可能連不上而報錯。

---
#### 兩種解法：

> **做法 A：程式碼層面的重試機制（resilience），最佳實踐**

在 Python（或 C#）連線程式碼加入 retry loop：
  - 不要一連線失敗就直接死掉，而是「每隔 2 秒重試一次，最多重試 5 次」。

```python
# Python 虛擬偽代碼
import time

for i in range(5):
    try:
        connect_to_db()
        break
    except ConnectionError:
        print("資料庫還在熱身，2秒後重試...")
        time.sleep(2)
```

> **做法 B：Compose 進階健康檢查（healthcheck）**

在 Compose 3.8+ 可以升級 `depends_on`，強制等資料庫通過健康檢查才放行：

```yaml
services:
  ai-agent:
    build: .
    depends_on:
      my-postgres-db:
        condition: service_healthy   # 升級：不只要開機，還要健康才放行！

  my-postgres-db:
    image: postgres:latest
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]   # 檢查指令
      interval: 5s
      timeout: 5s
      retries: 5
```

`healthcheck` 各參數的意義見 [03-healthcheck.md](03-healthcheck.md)。
