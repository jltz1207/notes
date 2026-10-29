---
tags: [docker, volume, bind-mount, persistence]
created: 2026-08-04
updated: 2026-10-29
---
# 資料持久化：Volume 與 Bind Mount

---
## 1. 為什麼需要

Container 本質上是短暫的（transient）。

- Container 被刪除（`docker rm`）或崩潰時，它存活期間產生的所有新檔案、資料庫紀錄、log 都會立刻消失。

兩種保存策略：
- **Volume**：Docker 管理的獨立硬碟 → 正式環境、資料庫首選
- **Bind Mount**：實體路徑直接對綁 → 本地開發、熱重載首選

---
## 2. Volume：Docker 管理的獨立硬碟

Volume 是由 Docker engine 全面接管的一塊專屬儲存空間。

- Docker 在你的實體硬碟深處劃出一塊區域，專門存放 volume。
    - Linux 上通常是 `/var/lib/docker/volumes/`。
- **特點**：非 Docker 的應用程式（例如本機的檔案總管）很難直接改動這塊區域，只有 Docker container 可以安全地讀寫它。
- **最佳場景（Production）**：掛載正式環境的資料庫（PostgreSQL、MySQL）或 Redis。
    - 安全、效能高、完全由 Docker 管理，容易備份與轉移。

---
### 2.1 例子：用 volume 掛載資料庫資料

```bash
$ docker run -d \
  --name my-db \
  --mount type=volume,source=db_data,target=/var/lib/postgresql/data \
  postgres:latest
```

- **`type=volume`**：告訴 Docker 要用 Docker 管理的專屬 volume。
- **`source=db_data`**：這個 volume 的名字叫 `db_data`。Docker 發現它不存在時會自動建立。
- **`target=...`**：container 內資料庫儲存資料的官方路徑。

> 就算 `my-db` container 明天被砍了，只要 `db_data` 還在，下一個新 container 掛載它，所有使用者資料依然完好。

---
### 2.2 用 CLI 管理 volume

```bash
# 1. 手動建立一個名為 agent_log 的專屬資料卷
$ docker volume create agent_log

# 2. 列出目前這台電腦上所有由 Docker 託管的 Volumes 列表
$ docker volume ls
DRIVER    VOLUME NAME
local     db_data
local     agent_log

# 3. 查看某一個 Volume 的詳細資訊（包含它隱藏在你實體硬碟的哪個真實路徑）
$ docker volume inspect agent_log

# 4. 刪除一個不再使用的 Volume（注意：如果還有容器連著它，會拒絕刪除）
$ docker volume rm agent_log

# 5. 一鍵大掃除：刪除所有目前「沒有被任何容器使用」的孤兒 Volumes（清理硬碟空間大絕招）
$ docker volume prune
```

> 想知道 volume 在 host 上的確切路徑，用 `docker volume inspect <你的Volume名稱>`。

---
### 2.3 Compose 裡的 volume 路徑：左邊 host、右邊 container

```yaml
volumes:
  - loginapi-data:/var/lib/postgresql/data
```

- **左邊**：volume 名稱（host 端）。
    - 在外面（host）：Docker 自動在硬碟角落（`/var/lib/docker/volumes/loginapi_data/_data`）挖出一個空間。
- **右邊**：container 內的路徑。
    - 在裡面（container）：這個空間被掛載（mount）成 container 內的 `/var/lib/postgresql/data`。

不同 service 用不同的 volume 時，在 top-level `volumes:` 各自宣告：

```yaml
volumes:
  loginapi-appdata:
  loginapi-pgdata:
```

Top-level 宣告的規則見 [../05-compose/01-compose-file.md](../05-compose/01-compose-file.md) <u>Section 3.3</u>。

---
## 3. Bind Mount：實體路徑直接對綁

Bind mount 不經過 Docker 管理的區域，而是把你電腦上一個看得到、摸得到的真實資料夾路徑（例如 `C:\Users\Jason\projects\my-agent`），直接塞進 container 內的某個目錄。

- **特點**：兩邊完全同步，是雙向鏡面。
    - 在本機用 VS Code 改一行 code，container 內部的檔案在同一毫秒內同步改變。
- **最佳場景（Development）**：本地開發與熱重載（hot-reloading）。
    - 不需要因為改了一行 prompt 就跑去重新 build。
    - 原始碼資料夾掛進 container 後一存檔，container 內的 Python 服務就偵測到變化並自動重載（例如 Uvicorn 或 nodemon 的 reload 功能）。

> [!warning]
> Bind mount 只用在開發環境，絕對不要用在 production。

---
### 3.1 例子：用 bind mount 做程式碼熱重載（開發專用）

```bash
$ docker run -d \
  --name dev-agent \
  --mount type=bind,source=$(pwd),target=/app \
  my-agent:latest
```

- **`type=bind`**：告訴 Docker 要直接綁定本機資料夾。
- **`source=$(pwd)`**：`$(pwd)` 是 Linux/Mac 的快捷寫法，代表「目前 terminal 所在的實體目錄」。
    - Windows 用 `%cd%` 或 `${PWD}`。
- **`target=/app`**：container 內工作目錄的路徑。

> 本機程式碼與 container 內部即時打通，不需重新 build，改 code 馬上生效。

---
### 3.2 兩個特性：雙向同步、覆蓋

- **雙向即時同步**：不是在開機時複製一次檔案，而是兩邊共用同一個實體硬碟區域。
    - 在 Windows 用 VS Code 改了 `main.py` 並存檔，container 內 `/app/main.py` 在同一毫秒內改變。
    - 反過來，在 container 內執行 `alembic revision --autogenerate`，container 內自動產生的 migration 檔，也會立刻出現在你的 Windows 資料夾裡。
- **覆蓋（鳩佔鵲巢）**：Docker 執行這行指令時，以左邊（你電腦的內容）為主。
    - Image 內部原本在 `docker build` 時已經有一些舊檔案，一旦 container 啟動並掛載了 `.:/app`，你電腦當前的檔案會瞬間覆蓋並隱藏 container 原本 `/app` 資料夾裡的所有東西。

---
### 3.3 陷阱：`.venv` 被覆蓋

Compose 裡的寫法：

```yaml
volumes:
  - .:/app         # 蟲洞管道：即時同步程式碼
  - /app/.venv/    # 【超重要】匿名資料卷：保護容器內的 Linux 套件不被你電腦的 .venv 覆蓋
```

如果不寫第二行，會發生什麼事：
1. **`docker build` 時（container 內）**：Docker 在虛擬的 Linux 環境裡執行 `pip install`，把下載好的 Linux 版套件存放在 container 內的 `/app/.venv/`。
    - 這個 `.venv` 裡的套件是**為 Linux 編譯的**。
2. **在你的實體電腦上（host）**：你平常在 Windows 或 Mac 用 VS Code 開發時，可能也用 `python -m venv .venv` 建了本地虛擬環境。
    - 這個 `.venv` 裡的套件是**為 Windows 或 Mac 編譯的**。
3. **執行 `docker compose up` 時**：因為寫了 `- .:/app`，你電腦上的所有檔案會強行蓋掉 container 內的 `/app`。
    - 你電腦上 Windows 版的 `.venv`，會把 container 內好不容易裝好的 Linux 版 `.venv` 直接覆蓋掉。

> `- /app/.venv/` 等於在 container 內插上一塊「請勿改動」的保護牌：專案依賴的 `.venv` 保持 Linux 版本，兩邊互不干涉。

---
## 4. Named Volume

```yaml
volumes:
  - loginapi-appdata:/app
```

- 平時（非開發熱重載時）的寫法。
- 交給 Docker engine 在硬碟底層開一塊空間，名字叫 `loginapi-appdata`，並把它對齊到 container 的 `/app`。

> [!note]
> 這個例子把 named volume 掛在 `/app`（程式碼目錄），和 <u>Section 5</u>「code 不該放進 volume」的原則有衝突；原筆記沒有說明這樣做的理由（推論：可能是為了保留 runtime 寫進 `/app` 的檔案）。

---
## 5. Volume 裡該放什麼

### 5.1 Code 不該放進 volume

- **Code 屬於 image 的一部分**：你的程式碼（`main.py`、`test.py`）代表這個服務的「邏輯與大腦」。
    - 它在 `docker build` 結束的那一刻就應該被固定在唯讀層。
    - 把 code 放在 volume，就失去了 Docker「一次打包，到處執行（環境 100% 一致）」的優勢。
    - 開發時要即時同步 code，用 bind mount。
- **Volume 是外掛的硬碟**：volume 是 container 開機（`docker run`）之後才掛進去的。
    - 它是 container 的記事本和保險箱，用來記錄**執行期間產生的動態數據**，而不是裝程式碼本身。

---
### 5.2 該放進 volume 的四種資料

1. **資料庫的實體數據（Database Files）**：volume 最核心的用途。
    - 例如 PostgreSQL 的 `/var/lib/postgresql/data`、MySQL 的 `/var/lib/mysql`。
    - 裡面是系統所有真實使用者的帳號密碼、訂單紀錄、權限設定（例如 HeCAN 使用者權限或 HRMIS2 系統數據），隨系統運作不斷寫入、變動的 binary 檔。
2. **應用程式的 log**
    - 例如 `/var/log/nginx/`，或 Python agent 輸出的 `agent_debug.log`。
    - 系統跑了一整個月的伺服器軌跡、錯誤報表（error log）放進 volume，container 崩潰重啟後，維運工程師（Ops）依然能調出死前的 log 排查原因。
3. **使用者上傳的檔案（Uploaded Assets / Media）**
    - 例如 `/app/uploads/`。
    - 用戶上傳的大頭貼、PDF 合約、發票照片如果直接存在 container 的可寫層，container 一死就沒了，所以必須外接 volume 存到實體硬碟。
4. **AI agent 的長期記憶與 cache（AI Model Cache & Long-term Memory）**
    - 例如跑 LangGraph 或 LangChain agent 時下載的 embedding model（`/root/.cache/huggingface`），或嵌入式向量資料庫（ChromaDB / Faiss 的本機檔案）。
    - 裡面是好幾 GB 的模型權重檔；不用 volume 存下來，每次重開 container 都要重新花 10 分鐘下載好幾 GB 的模型。
