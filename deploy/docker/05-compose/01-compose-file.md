---
tags: [docker, docker-compose, yaml]
created: 2026-08-04
updated: 2026-10-29
---
# Compose 檔案（`docker-compose.yml`）

## 1. 為什麼需要 Compose

實際開發時，系統可能包含：
- 一個 Python LangGraph API container
- 一個 PostgreSQL 資料庫
- 一個 Redis cache

每天開機都在 terminal 手動敲三條長長的 `$ docker run ...` 很痛苦；更糟的是順序一錯（例如 agent 比資料庫先開機，連線失敗），整個系統就崩潰。

> 寫一個 `docker-compose.yml`，把要用的 image 和 container 之間的關係都寫進去，一條 `docker compose up` 就把所有 container 跑起來。

---
## 2. 入門步驟

### 2.1 安裝 Docker Compose

原筆記的安裝方式（Compose v1 的獨立執行檔）：

```bash
# cd /usr/bin
# wget https://github.com/docker/compose/releases/download/1.18.0/docker-compose-Linux-x86_64
# mv docker-compose-Linux-x86_64 docker-compose
# chmod 755 docker-compose
```

> [!note]
> 這是 Compose v1（`docker-compose`，有連字號）的裝法。本資料夾其他筆記用的是 `docker compose`（v2，Docker CLI 的子指令，隨 Docker Desktop 附帶）。兩者指令用法相同（推論，未實測）。

---
### 2.2 撰寫 `docker-compose.yml`

啟動 2 個 container：一個 MySQL，另一個是管理 MySQL 的 web UI（adminer）。

```yaml
version: '2'
services:
  db:
    image: mysql
    environment:
      MYSQL_ROOT_PASSWORD: 123456
  admin:
    image: adminer
    ports:
      - 8080:8080
```

---
### 2.3 啟動所有 container

```bash
$ docker-compose up -d
```

- 依照 `docker-compose.yml` 的設定，用各 image 啟動 container。
- `-d` 代表在背景執行。

---
### 2.4 查看 container 狀態

```bash
$ docker-compose ps
```

```text
       Name                    Command              State           Ports
------------------------------------------------------------------------------------
composetest_admin_1   entrypoint.sh docker-php-e ...   Up      0.0.0.0:8080->8080/tcp
composetest_db_1      docker-entrypoint.sh mysqld      Up      3306/tcp
```

- `admin` 有 `ports`，所以 host 的 8080 對應到 container 的 8080。
- `db` 沒有 `ports`，3306 只在 container 網路內開放。

---
## 3. `docker-compose.yml` 結構

YAML 語法，核心由三大區塊組成：
- **`services`**：要啟動哪些 container。
- **`volumes`**：要開放哪些資料卷。
- **`networks`**：要拉哪些虛擬網路。

---
### 3.1 完整例子：AI agent + PostgreSQL

```yaml
version: '3.8'

services:
  # ------------------------------------------------------------
  # 服務一：我們的 AI 智能體 API（需要讀取本地原始碼）
  # ------------------------------------------------------------
  ai-agent:
    build:
      context: .                  # 告訴 Compose，去目前這個目錄下找 Dockerfile
      dockerfile: Dockerfile      # 指定要使用的 Dockerfile 檔名
    container_name: my-ai-agent   # 容器啟動後的名稱
    ports:
      - "8000:8000"               # 埠映射 [實體電腦Port]:[容器內部Port]
    environment:
      - DATABASE_URL=postgresql://postgres:mysecret@my-postgres-db:5432/mydb
      - REDIS_HOST=localhost
    volumes:
      - .:/app                    # 使用 Bind Mount！開發時本機 Code 改變，容器立刻熱重載
    networks:
      - agent-network             # 牽一條虛擬網路線到這個專屬網路
    depends_on:
      - my-postgres-db            # 【關鍵大招】告訴指揮官：必須等資料庫開好機，我才能開機！

  # ------------------------------------------------------------
  # 服務二：後端專屬的 PostgreSQL 資料庫
  # ------------------------------------------------------------
  my-postgres-db:
    image: postgres:latest        # 不用自己打包，直接去 Docker Hub 拉取官方映像檔
    container_name: my-postgres-db
    environment:
      - POSTGRES_PASSWORD=mysecret
      - POSTGRES_DB=mydb
    volumes:
      - db_data:/var/lib/postgresql/data  # 使用 Docker Volume，確保資料庫刪除後數據還在
    networks:
      - agent-network             # 加入同一個網路，這樣 ai-agent 就能用名稱連線

# ------------------------------------------------------------
# 全局資源宣告：在這裡統一向 Docker 申請註冊
# ------------------------------------------------------------
volumes:
  db_data:                        # 宣告一個由 Docker 託管的專屬資料卷

networks:
  agent-network:                  # 宣告一個自訂的橋接網路（User-Defined Bridge Network）
```

> [!warning]
> `REDIS_HOST=localhost` 在 bridge 網路裡指的是 `ai-agent` container 自己，連不到別的 container；要連 Redis 應該寫 Redis service 的名稱（推論：依 [../04-storage-and-networking/04-networking.md](../04-storage-and-networking/04-networking.md) <u>Section 1.2</u> 的服務發現規則；這個例子也沒有定義 Redis service）。

---
### 3.2 這份檔案背後做了什麼

- **自動打包（build context）**
    - `ai-agent` 用了 `build:` 區塊，啟動 Compose 時會自動在本地（`context: .`）執行 `docker build`，把最新的 Python code 打包好，不需手動下 build 指令。
- **網路與資料對接（networks & volumes）**
    - 最下方的全局宣告區只寫了 `agent-network:`，Compose 就會在背景建立一個 user-defined bridge。
    - 兩個 service 都加入了 `networks: - agent-network`，自動服務發現生效。
    - 所以 `ai-agent` 的環境變數裡，資料庫網址可以直接寫 `@my-postgres-db`。

    > **不寫 `networks:` 也通：Compose 會自動建立 default network**
    >
    > Compose 會替整個專案建立一個 default network，所有沒指定 network 的 service 都會加入（引自官方文件，未實測）。
    > - 名稱是 `<專案名稱>_default`，driver 是 `bridge`；專案前綴規則和 volume 一樣，見 [../04-storage-and-networking/01-volumes.md](../04-storage-and-networking/01-volumes.md) <u>Section 2.4</u>。
    > - 它是 user-defined network，所以照樣能用 service name 做 DNS：把例子裡兩處 `networks: - agent-network` 和最下方的 `networks:` 全刪掉，`@my-postgres-db` 依然連得到（推論）。
    > - 自己宣告的 `agent-network` 實際名稱也會加前綴，變成 `<專案名稱>_agent-network`（推論，未實測）。
    > - service 之間互連不需要 `ports`；`ports: "8000:8000"` 只是讓 host 連進 `ai-agent`。
    > - 不同 Compose 專案的 default network 預設互相隔離；要接到別的專案的 network，用 `external: true`。
    > - `docker compose down` 會刪掉這個 network；volume 要加 `-v` 才會刪。
    > - 對照 `docker run`：不指定 `--network` 時接到內建的 `bridge` network，那裡**不能**用 container name 做 DNS 解析，見 [../04-storage-and-networking/04-networking.md](../04-storage-and-networking/04-networking.md) <u>Section 1.1</u>。
    > - 什麼時候還要自己宣告 `networks:`：要分層隔離時，例如分成 `frontend` / `backend`，讓 Nginx 碰不到資料庫。

- **依賴順序控管（`depends_on`）**
    - 微服務最怕小弟比大哥先開機。`depends_on` 讓 Docker engine 排隊，先把 `my-postgres-db` 啟動，才拉起 `ai-agent`。
    - 原筆記說這「徹底根治了 Connection Refused」，但 `depends_on` 只保證啟動順序、不保證資料庫已能接受連線，見 [02-env-and-depends-on.md](02-env-and-depends-on.md) <u>Section 2.1</u>。
- **`environment`**：把變數載入 container 的記憶體。
    - 也可以用 `env_file` 一次載入整份 `.env`：

```yaml
services:
  langgraph-api:
    image: my-image
    env_file:
      - .env   # 大招：直接把整張 .env 清單的所有變數通通無腦灌進去！
```

---
### 3.3 Top-level sections：宣告共用資源

- 例子中的 `db_data`、`agent-network` 是在最外層申請並註冊的共用資源。
- 在檔案裡宣告了，上面的 `services` 才能使用。
- Docker engine 只認縮排與階層，不認前後順序。

**為什麼 `image:` 或 `ports:` 不需要在底下宣告？** 判斷標準是資源是否獨立於單一 container 存在：
- **屬於個別 container 的設定（不需宣告）**
    - `ports` 是分配給個別 container 的 port 對應。
    - `image` 是個別 container 自己的映像檔。
    - bind mount（例如 `ai-agent` 的 `.:/app`）：左邊是 host 路徑，不是 Docker 管理的資源。
    - 直接寫在 service 內部即可。
- **獨立於 container 存在的資源（必須在底下宣告）**
    - `networks`：要讓 AI agent 和資料庫同時插上去互相溝通。
    - named volume（例如 `db_data`）：**就算只有一個 service 用也必須宣告**，否則 Compose 會報 undefined volume 的錯誤（引自官方文件，未實測）。
        - 它的生命週期獨立於 container：container 刪了，volume 還在。
        - 也可以同時掛給不同 container（例如 Nginx 和網頁後端讀同一個圖片上傳資料夾）。

> 要不要宣告看的是「是不是獨立的資源」，不是「有沒有共用」。

---
## 4. 常用 CLI

```bash
# 1. 一鍵通電（核心大招）：自動打包、自動建網路/Volume、並按順序把所有容器在背景啟動
$ docker compose up -d

# 2. 查看這個專案大樓裡，目前有哪些容器正在跑、通訊埠開在哪裡
$ docker compose ps

# 3. 即時監控整棟大樓所有容器聯合輸出的 Log 紀錄檔（Debug 聖品）
$ docker compose logs -f

# 4. 一鍵拆除（優雅退場）：把所有容器停機、砍掉，並把虛擬網路拆除乾淨（但 Volume 資料會保留）
$ docker compose down

# 5. 強制全面重蓋：如果改了 Dockerfile，想要徹底重新打包並重啟
$ docker compose up -d --build
```

`up -d`、`down -v`、`--scale` 的細節見 [04-operations.md](04-operations.md)。
