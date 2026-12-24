---
title: Volume 裡該放什麼
aliases: [volume 用途, 資料持久化]
tags: [docker, volume, bind-mount, persistence]
created: 2026-08-04
related: ["[[02-bind-mounts]]", "[[01-volumes]]", "[[04-networking]]"]
updated: 2026-11-05
---
# Volume 裡該放什麼

## 1. Code 不該放進 volume

- **Code 屬於 image 的一部分**：你的程式碼（`main.py`、`test.py`）代表這個服務的「邏輯與大腦」。
    - 它在 `docker build` 結束的那一刻就應該被固定在唯讀層。
    - 把 code 放在 volume，就失去了 Docker「一次打包，到處執行（環境 100% 一致）」的優勢。
    - 開發時要即時同步 code，用 bind mount，見 [02-bind-mounts.md](02-bind-mounts.md)。
- **Volume 是外掛的硬碟**：volume 是 container 開機（`docker run`）之後才掛進去的。
    - 它是 container 的記事本和保險箱，用來記錄**執行期間產生的動態數據**，而不是裝程式碼本身。

> 本節的例子未實測：named volume「空的時候先複製 image 內容」引自官方文件，其餘輸出是依這條規則推論的示意。

---
### 1.1 例子： 把 code 目錄掛成 volume，改了 code 卻沒生效

`main.py`（v1）：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"version": "v1"}
```

`Dockerfile`：code 在 build 時被 `COPY` 進 image 的 `/app`：

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

`docker-compose.yml`：把 named volume 掛到 `/app`：

```yaml
services:
  loginapi:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - loginapi-appdata:/app

volumes:
  loginapi-appdata:
```

操作過程：

```bash
$ docker compose up -d --build
$ curl localhost:8000
{"version":"v1"}

# 把 main.py 改成回傳 "v2"，重新 build 再啟動
$ docker compose up -d --build
$ curl localhost:8000
{"version":"v1"}          # ⚠️ 還是 v1
```

每一步發生了什麼：
1. **第 1 次 `up`**：`loginapi-appdata` 是空的，Docker 先把 image v1 的 `/app`（含 `main.py` v1）複製進 volume，再掛上去。
2. **改 code、`--build`**：新 image 裡的 `/app` 確實是 v2。
3. **第 2 次 `up`**：volume 已經有內容，Docker **不再複製**
    - container 的 `/app` 是 volume 裡的 v1，`image 裡的 v2 被蓋住`。

```mermaid
flowchart LR
    subgraph P["⚠️ loginapi-appdata:/app"]
        I1["image v2 的 /app（main.py 回傳 v2）"] -.->|"被蓋住"| C1["container 的 /app"]
        V1["volume（第 1 次 up 複製進來的 v1）"] --> C1
    end
    subgraph F["✅ loginapi-uploads:/app/uploads"]
        I2["image v2 的 /app"] --> C2["container 的 /app（v2）"]
        V2["volume（使用者上傳的檔案）"] --> C3["container 的 /app/uploads"]
    end
```

- 左邊：volume 蓋住整個 `/app`，image 每次 build 的新 code 都進不來。
- 右邊：volume 只掛 `/app/uploads`，code 照樣來自 image，上傳的檔案照樣保留。

> Code 放進 volume 的後果：build 再多次，container 跑的都是第一次的 code，而且不會有任何錯誤訊息。

**該怎麼做**：

| 情境 | 寫法 | code 來自 |
|---|---|---|
| Production | `/app` 不掛任何東西 | image（每次 build 都是新的） |
| 開發時要熱重載 | bind mount `.:/app` 加 `--reload`，見 [02-bind-mounts.md](02-bind-mounts.md) <u>Section 1.1</u>、<u>Section 1.2</u> | host 上正在編輯的檔案 |
| `/app` 底下有執行期資料要保留 | 只掛子目錄 `loginapi-uploads:/app/uploads` | image；只有 `uploads/` 來自 volume |

> [!warning] 已經卡在舊 code 時，不要直接 `docker compose down -v`
> `-v` 會刪掉這個 Compose 專案的**所有** named volume，包括資料庫的 `db_data`。只刪有問題的那一個：`docker volume rm <專案名稱>_loginapi-appdata`（專案前綴見 [01-volumes.md](01-volumes.md) <u>Section 2.4</u>）。

---
### 1.2 為什麼被蓋住後，Docker 就不再複製

> 未實測（查證日期：2026-11-05，本機沒有 Docker）：「named volume 空的時候才複製 image 內容」引自官方文件；「為什麼這樣設計」是推論。

<u>Section 1.1</u> 的現象其實是兩個獨立的機制疊在一起：

1. **「蓋住」是 Linux mount 的行為，不是 Docker 特有的規則**
    - 任何東西 mount 到 `/app`，container 就只看得到 mount 進來的內容。
    - image v2 的 `/app` 沒有被刪，還在 image layer 裡，只是被擋在 mount point 後面讀不到；就像把一張紙貼在海報前面。
2. **「只複製一次」是 Docker 刻意的設計**
    - 只有 named volume **是空的**時候，Docker 才把 image 裡該目錄的內容複製進去，當作初始值。
    - Volume 的用途就是讓資料**撐過 image 更新**：如果每次 `up` 都用 image 覆蓋 volume，`db_data:/var/lib/postgresql/data` 每次重啟都會被清空。
    - Docker 分不出 volume 裡哪些是「image 帶來的 code」、哪些是「執行期產生的資料」，也不做 merge，最安全的做法就是：**有內容就完全不碰**。

所以對 Docker 來說，`loginapi-appdata` 裡的 `main.py` v1 和資料庫檔案沒有分別，都是「要保護的資料」。這條規則保護了資料庫，套在 code 上卻讓 container 永遠卡在 v1。

補充：
- **bind mount**（`.:/app`）完全不複製，蓋住後看到的就是 host 目錄的內容，見 [02-bind-mounts.md](02-bind-mounts.md)。
- named volume 可以加 `nocopy` 選項（例如 `loginapi-appdata:/app:nocopy`），連第 1 次的複製也關掉。

---
## 2. 該放進 volume 的四種資料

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
