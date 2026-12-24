---
title: Compose 檔案（docker-compose.yml）
aliases: [docker-compose.yml, docker compose]
tags: [docker, docker-compose, yaml]
created: 2026-08-04
related: ["[[04-networking]]", "[[04-operations]]", "[[01-volumes]]", "[[02-env-and-depends-on]]"]
updated: 2026-11-05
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

> 本節未實測，查證日期 2026-11-05。

現在用的是 Compose v2：`docker compose`（空格），是 Docker CLI 的 plugin。

- **Windows / macOS**：Docker Desktop 已內建，不用另外裝。
- **Linux**：已經用 Docker 官方 apt repo 裝了 Docker Engine 的話：

```bash
$ sudo apt-get install docker-compose-plugin
$ docker compose version
```

> [!note] 歷史做法：Compose v1（已停止維護）
> 原筆記的裝法是下載 v1 的獨立執行檔，指令是 `docker-compose`（連字號）。v1 已停止維護，新專案不要再用：
>
> ```bash
> # cd /usr/bin
> # wget https://github.com/docker/compose/releases/download/1.18.0/docker-compose-Linux-x86_64
> # mv docker-compose-Linux-x86_64 docker-compose
> # chmod 755 docker-compose
> ```
>
> 本資料夾其他筆記一律用 v2 的 `docker compose`。

---
### 2.2 撰寫 `docker-compose.yml`

啟動 2 個 container：一個 MySQL，另一個是管理 MySQL 的 web UI（adminer）。

```yaml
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

> [!note] 不用再寫 `version:`
> 原筆記的檔案開頭有 `version: '2'`（3.1 是 `version: '3.8'`），這裡已經刪掉。Compose v2 改用 Compose Specification，會忽略 top-level 的 `version`，寫了只會出現 warning：`the attribute version is obsolete`（引自網路資料，未實測，查證日期 2026-11-05）。

---
### 2.3 啟動所有 container

```bash
$ docker compose up -d
```

- 依照 `docker-compose.yml` 的設定，用各 image 啟動 container。
- `-d` 代表在背景執行。

---
### 2.4 查看 container 狀態

```bash
$ docker compose ps
```

輸出（示意，未實測；專案資料夾叫 `composetest`）：

```text
NAME                  IMAGE     COMMAND                  SERVICE   STATUS         PORTS
composetest-admin-1   adminer   "entrypoint.sh docke…"   admin     Up 9 seconds   0.0.0.0:8080->8080/tcp
composetest-db-1      mysql     "docker-entrypoint.s…"   db        Up 9 seconds   3306/tcp, 33060/tcp
```

- Container 名稱是 `<專案名稱>-<service>-<編號>`，v2 用連字號；原筆記 v1 的輸出是底線（`composetest_admin_1`）。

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
services:
  # ------------------------------------------------------------
  # 服務一：我們的 AI 智能體 API（需要讀取本地原始碼）
  # ------------------------------------------------------------
  ai-agent:
    build:
      context: .                  # build context：docker-compose.yml 所在的目錄（不是執行指令時的目錄）；COPY 以這裡為起點
      dockerfile: Dockerfile      # 相對於 context 的檔名；預設就是 Dockerfile，這行可省略
    container_name: my-ai-agent   # 容器啟動後的名稱
    ports:
      - "8000:8000"               # 埠映射 [實體電腦Port]:[容器內部Port]
    environment:
      - DATABASE_URL=postgresql://postgres:mysecret@my-postgres-db:5432/mydb
      - REDIS_HOST=localhost
    volumes:
      - .:/app                    # Bind Mount：本機 code 一改，container 立刻看得到；要自動重載還需 uvicorn --reload
    networks:
      - agent-network             # 牽一條虛擬網路線到這個專屬網路
    depends_on:
      - my-postgres-db            # 只保證 my-postgres-db 先啟動，不保證它已能接受連線（見 3.3）

  # ------------------------------------------------------------
  # 服務二：後端專屬的 PostgreSQL 資料庫
  # ------------------------------------------------------------
  my-postgres-db:
    image: postgres:17            # 固定大版本；不用 latest，見下方 warning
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

> [!warning] 不要用 `postgres:latest`
> 原筆記寫的是 `postgres:latest`。依 docker-library 官方文件（查證日期 2026-11-05，未實測），PostgreSQL 18 的 image 改了資料路徑：
> - `PGDATA` 從 `/var/lib/postgresql/data` 改成 `/var/lib/postgresql/18/docker`，image 宣告的 volume 也改成 `/var/lib/postgresql`。
> - `latest` 一旦指到 18，`db_data:/var/lib/postgresql/data` 就掛錯位置，可能讓 container 起不來。
> - 所以這裡固定用 `postgres:17`；要用 18 時，掛載路徑改成 `db_data:/var/lib/postgresql`。

> [!warning] `container_name` 的代價
> 例子裡兩個 service 都寫了 `container_name`：
> - 名稱被寫死成 `my-ai-agent`，不會變成 `<專案名稱>-ai-agent-1`；同一台機器上另一個專案也用這個名字就會衝突。
> - 不能用 `docker compose up --scale ai-agent=3`：三個 container 不能同名（見 [04-operations.md](04-operations.md) <u>Section 3</u>）。
> - Service 之間用 service name（`my-postgres-db`）就能連線，不需要 `container_name`；這個例子剛好把兩者取成同名。

---
### 3.2 這份檔案背後做了什麼

- **本地 build image（`build:`）**（引自 Compose 文件，未實測，查證日期 2026-11-05）
    - `ai-agent` 用了 `build:`，image 不從 Docker Hub 拉，而是在本機用 Dockerfile 建出來。
    - 等於 `docker build -t <專案名稱>-ai-agent -f Dockerfile .`；沒寫 `image:` 時，Compose 自動把 image 命名為 `<專案名稱>-ai-agent`。
    - `context: .` 是相對於 `docker-compose.yml` 所在的目錄；這個目錄（扣掉 `.dockerignore` 排除的）會整包送進 build，Dockerfile 的 `COPY` 以它為起點。
    - 只用預設值時可以簡寫成 `build: .`。
    - **只有 image 不存在時才會自動 build**：

| 指令 | 會不會 build |
|---|---|
| 第 1 次 `docker compose up` | 會：image 還不存在 |
| 之後再 `docker compose up` | **不會**：直接用舊 image，改了 code 也一樣 |
| `docker compose up --build` 或 `docker compose build` | 會重新 build |

> [!note] 3.1 為什麼看得到最新 code
> 原筆記說 `up` 時會「把最新的 Python code 打包好」，只有第 1 次成立。3.1 的 container 看得到最新 code，靠的是 `.:/app` bind mount 蓋住了 image 裡的 `/app`，不是靠 build；拿掉 bind mount 後，改了 code 要 `--build` 才會生效。

---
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

---
- **依賴順序控管（`depends_on`）**
    - 微服務最怕小弟比大哥先開機。`depends_on` 讓 Compose 依序啟動，先把 `my-postgres-db` 啟動，才拉起 `ai-agent`。
    - 原筆記說這「徹底根治了 Connection Refused」，但 `depends_on` 只保證啟動順序、不保證資料庫已能接受連線，見 [02-env-and-depends-on.md](02-env-and-depends-on.md) <u>Section 2.1</u>。

---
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
-  讓 host 連到container的 `ports` 

| 從哪裡連 | 有 `"8000:8000"` | 省略 `ports` |
|---|---|---|
| host 的瀏覽器或 `curl localhost:8000` | ✅ 連得到 | ❌ 連不到（connection refused） |
| 同網段其他機器連 `http://<你的IP>:8000` | ✅ 預設綁在 `0.0.0.0`，所以連得到 | ❌ 連不到 |
| 同一個 Compose network 裡的 container，例如連 `http://ai-agent:8000` | ✅ | ✅ 一樣連得到 |
| `ai-agent` 連 `my-postgres-db:5432` | ✅ | ✅ 不受影響 |

---
### 3.3 Top-level sections：宣告共用資源

- 例子中的 `db_data`、`agent-network` 是在最外層申請並註冊的`共用資源`。
- 在檔案裡宣告了，上面的 `services` 才能使用。
- Compose 解析 YAML 時只認縮排與階層，不認前後順序。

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
# 1. 一鍵通電（核心大招）：image 不存在時自動 build、自動建網路/Volume、並按順序把所有容器在背景啟動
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
