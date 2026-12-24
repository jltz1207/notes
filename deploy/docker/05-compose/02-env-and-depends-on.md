---
title: 環境變數與啟動順序
aliases: [env_file, depends_on]
tags: [docker, docker-compose, env, depends-on]
created: 2026-08-04
related: ["[[05-examples]]", "[[03-healthcheck]]", "[[01-compose-file]]"]
updated: 2026-12-20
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
>
> - 前三步都在 host 上完成，container 只會看到替換後的結果。
> - 同名變數以 shell 環境變數為準，會蓋過 `.env`。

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
### 1.5 `env_file`、`environment:`、`${VAR}` 各管什麼

> [!note] 查證
> 實測日期 2026-12-20，Docker 29.6.2、Docker Compose v5.3.1（Docker Desktop on Windows），image `alpine:3.21`。`<lab>` 代表 scratchpad 裡的拋棄式資料夾。

三個寫法看起來都在「設定環境變數」，但作用的時間點不同：
- **`${VAR}`**：Compose 在 host 上、建立 container **之前**替換 YAML 的文字，值來自 shell 環境變數或專案目錄的 `.env`（<u>Section 1.2</u>）。
- **`env_file:`**：建立 container 時，把檔案裡的每一行 `KEY=VALUE` 設成這個 container 的環境變數。
- **`environment:`**：直接寫在 YAML 裡的 container 環境變數。

兩條規則：
- **`env_file` 不會用來替換 `${VAR}`**：只有 `.env`、`--env-file` 和 shell 環境變數會。
- **同一個變數兩邊都有時，`environment:` 優先**，會蓋掉 `env_file` 的值。

---
**實測：`${VAR}` 變成空字串，蓋掉 `env_file`**

`<lab>/.env.docker` 裡有 `DB_USER=from_env_docker`，專案目錄**沒有** `.env`：

```yaml
services:
  only-env-file:
    image: alpine:3.21
    env_file: [.env.docker]
    command: sh -c 'echo "DB_USER=[$$DB_USER]"'
  env-file-plus-environment:
    image: alpine:3.21
    env_file: [.env.docker]
    environment:
      DB_USER: ${DB_USER}          # ← 想沿用 env_file 的值
    command: sh -c 'echo "DB_USER=[$$DB_USER]"'
```

```text
$ docker compose run --rm -q only-env-file
level=warning msg="The \"DB_USER\" variable is not set. Defaulting to a blank string."
DB_USER=[from_env_docker]

$ docker compose run --rm -q env-file-plus-environment
level=warning msg="The \"DB_USER\" variable is not set. Defaulting to a blank string."
DB_USER=[]
```

`docker compose config` 印出替換後的設定，可以看到 `env_file` 被合併進 `environment`，而 `DB_USER` 是空字串：

```yaml
  env-file-plus-environment:
    environment:
      DB_PASS: s3cret          # 來自 env_file
      DB_USER: ""              # environment 的 ${DB_USER} 替換成空字串，蓋掉 env_file
```

```mermaid
flowchart LR
    F["env_file：.env.docker<br>DB_USER=from_env_docker"] --> M["合併成 container 的環境變數"]
    E["environment：DB_USER=${DB_USER}<br>沒有 .env → 替換成 空字串"] -->|"environment 優先"| M
    M --> R1["❌ DB_USER=[]"]
    F2["只留 env_file"] --> R2["✅ DB_USER=[from_env_docker]"]
```

- 只有一行 warning，container 照樣啟動；資料庫帳密這樣變成空的，要到連線失敗才會發現。

同一個 service，換兩種方式讓 `${DB_USER}` 有值：

```text
$ docker compose --env-file .env.docker run --rm -q env-file-plus-environment
DB_USER=[from_env_docker]

$ DB_USER=from_shell docker compose run --rm -q env-file-plus-environment
DB_USER=[from_shell]
```

**該怎麼寫**：
- 變數已經在 `env_file` 裡 → **不要**再用 `environment: KEY: ${KEY}` 重寫一次，直接刪掉那一行。
- 真的要在 YAML 裡用 `${VAR}`（例如拼字串、選 image tag）→ 值放 `.env`，或執行時加 `--env-file`。

> [!warning] `variable is not set` 不是無害的 warning
> 看到 `The "X" variable is not set. Defaulting to a blank string.`，就代表某個 `${X}` 已經被替換成空字串，container 照樣會啟動。用 `docker compose config` 找出是哪一行，再決定刪掉或補上值。

---
### 1.6 同一份 `.env` 不能同時給 host 和 container 用

`DATABASE_URL` 的 host 要看程式**在哪裡跑**：
- 在 host 直接跑（`uv run uvicorn`）：資料庫的 port 有對應到 host，寫 `@localhost:5432`。
- 在 Compose 的 container 裡跑：`localhost` 是 container 自己，要寫資料庫的 **service 名稱**，例如 `@loginapi-postgres:5432`。

**實測**（Docker 與 Compose 版本見 <u>Section 1.5</u>）：`web` 在 port 8000 提供網頁，`client` 分別用 `localhost` 和 service 名稱去連：

```yaml
services:
  web:
    image: busybox:1.37
    command: sh -c 'echo hello-from-web > /index.html && httpd -f -p 8000 -h /'
  client:
    image: alpine:3.21
    depends_on: [web]
    command: >-
      sh -c 'sleep 1;
      echo "--- localhost:8000"; wget -qO- -T 3 http://localhost:8000/index.html 2>&1 || echo "FAILED (exit $$?)";
      echo "--- web:8000"; wget -qO- -T 3 http://web:8000/index.html 2>&1'
```

```text
client-1  | --- localhost:8000
client-1  | wget: can't connect to remote host: Connection refused
client-1  | FAILED (exit 1)
client-1  | --- web:8000
client-1  | hello-from-web
```

所以兩種跑法要各一份 env 檔，只差 `DATABASE_URL` 的 host：

| 檔案 | 給誰用 | `DATABASE_URL` |
|---|---|---|
| `.env.dev` | host 上直接跑 | `postgresql+psycopg://...@localhost:5432/AsistAi` |
| `.env.docker` | Compose 的 `env_file` | `postgresql+psycopg://...@loginapi-postgres:5432/AsistAi` |

- `.env.docker` 也要加進 `.gitignore`。若 `.gitignore` 是逐個列出 `.env.dev`、`.env.prod`，新檔名**不會**自動被排除。
- 資料庫 service 需要的 `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` 也放進 `.env.docker`，值和 `DATABASE_URL` 一致；它們只在資料 volume 是空的時候生效，見 [05-examples.md](05-examples.md) <u>Section 2.1</u>。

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
