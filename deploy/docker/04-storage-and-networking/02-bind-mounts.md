---
tags: [docker, bind-mount, persistence]
created: 2026-08-04
updated: 2026-11-05
---
# Bind Mount：實體路徑直接對綁

## 1. Bind Mount 是什麼

Bind mount 不經過 Docker 管理的區域（volume 見 [01-volumes.md](01-volumes.md)），而是把你電腦上一個看得到、摸得到的真實資料夾路徑（例如 `C:\Users\Jason\projects\my-agent`），直接塞進 container 內的某個目錄。

- **特點**：兩邊完全同步，是`雙向鏡面`。
    - 在本機用 VS Code 改一行 code，container 內部的檔案在同一毫秒內同步改變。
- **最佳場景（Development）**：本地開發與熱重載（hot-reloading）。
    - 不需要因為改了一行 prompt 就跑去重新 build。
    - 原始碼資料夾掛進 container 後一存檔，container 內的 Python 服務就偵測到變化並自動重載（例如 Uvicorn 或 nodemon 的 reload 功能）。

> [!warning]
> Bind mount 只用在開發環境，絕對不要用在 production。

---
### 1.1 例子：用 bind mount 做程式碼熱重載（開發專用）

```bash
# --mount 寫法
$ docker run -d \
  --name dev-agent \
  --mount type=bind,source=$(pwd),target=/app \
  my-agent:latest

# -v 寫法：同一件事，左邊是路徑所以被當成 bind mount（兩者差異見 Section 2）
$ docker run -d \
  --name dev-agent \
  -v $(pwd):/app \
  my-agent:latest
```

> 兩種寫法的意思都是：把你`目前所在的資料夾`，bind mount 到 **container 的 /app**。

- **`type=bind`**：告訴 Docker 要直接綁定本機資料夾。
- **`source=$(pwd)`**：`$(pwd)` 是 Linux/Mac 的快捷寫法，代表「目前 terminal 所在的實體目錄」。
    - Windows 用 `%cd%` 或 `${PWD}`。
- **`target=/app`**：container 內工作目錄的路徑。

> **Image 裡已經有 code，為什麼還要 bind mount**（推論，依 bind mount 的覆蓋行為，未實測）：
>
> Build 時的 `COPY . .` 已經把 code 放進 image 的 `/app`。Bind mount 不是把 code「加進去」，而是把 image 裡的 `/app` 蓋住：
>
> ```text
> image 的 /app（build 時 COPY 進去的舊 code）
>         ▲
>         │ 被蓋住，看不到，但還在 image 裡
>         │
> host 的 $(pwd) ──bind mount──▶ container 的 /app   ← container 實際看到的是這個
> ```
>
> - Image 裡的 code 沒有被刪掉；不加 bind mount 跑同一個 image，看到的還是 build 時的 code。
> - 同一個 image 有兩種用法：
>
><br/>
>
> | | 開發 | Production |
> |---|---|---|
> | 指令 | `docker run --mount type=bind,source=$(pwd),target=/app my-agent` | `docker run my-agent` |
> | container 看到的 code | host 上正在編輯的檔案 | image 裡 build 時的 code |
> | 改 code 後 | 不用重新 build | 要重新 build |
>
> - Production 不會有 bind mount（見 <u>Section 1</u> 的 warning），所以 image 裡一定要有 code。
>
> Image 裡的 code 給 production 用；bind mount 是開發時暫時蓋上去的。

---
### 1.2 熱重載還要加 `--reload`

> [!warning] 檔案同步了，程式卻還在跑舊 code
> `my-agent` image 的 `CMD` 是 `uvicorn main:app --host 0.0.0.0 --port 8000`（見 [../03-dockerfile/01-instructions.md](../03-dockerfile/01-instructions.md) <u>Section 6.1</u>），沒有 `--reload`。
> - 改了 `main.py`，container 裡的 `/app/main.py` 會馬上變成新版。
> - 但已經在跑的 uvicorn 不會重新載入，程式還是用舊 code，要重啟 container 才生效（推論，未實測）。

開發時要真的熱重載，在 image 名稱後面接指令覆蓋 `CMD`，加上 `--reload`：

```bash
$ docker run -d \
  --name dev-agent \
  --mount type=bind,source=$(pwd),target=/app \
  my-agent:latest \
  uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

- 最後一行取代了 image 的 `CMD`（覆蓋規則見 [../03-dockerfile/01-instructions.md](../03-dockerfile/01-instructions.md) <u>Section 6.1</u>）。
- `--reload` 讓 uvicorn 監看檔案，存檔後自動重新載入。

> Bind mount 負責「檔案即時同步」，`--reload` 負責「程式跟著重新載入」；兩個都要有，改 code 才會馬上生效。

---
### 1.3 兩個特性：雙向同步、覆蓋

- **雙向即時同步**：不是在開機時複製一次檔案，而是兩邊共用同一個實體硬碟區域。
    - 在 Windows 用 VS Code 改了 `main.py` 並存檔，container 內 `/app/main.py` 在同一毫秒內改變。
    - 反過來，在 container 內執行 `alembic revision --autogenerate`，container 內自動產生的 migration 檔，也會立刻出現在你的 Windows 資料夾裡。
- **覆蓋**：Docker 執行這行指令時，以左邊（你電腦的內容）為主。
    - Image 內部原本在 `docker build` 時已經有一些舊檔案，一旦 container 啟動並掛載了 `.:/app`，你電腦當前的檔案會瞬間覆蓋並隱藏 container 原本 `/app` 資料夾裡的所有東西。

---
### 1.4 陷阱：`.venv` 被覆蓋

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

第二行只寫 container 路徑、沒有名字，所以是 anonymous volume，見 [01-volumes.md](01-volumes.md) <u>Section 3</u>。

---
## 2. `--mount` vs `-v`

> 本節引自官方文件，未實測，查證日期 2026-11-05。

[01-volumes.md](01-volumes.md) 的 <u>Section 2.1</u> 和 <u>Section 2.2</u> 用了兩種寫法，做的是同一件事：把一個 named volume 掛到 container 上。

```bash
# 01-volumes.md Section 2.1
docker run -d --name my-db \
  --mount type=volume,source=db_data,target=/var/lib/postgresql/data \
  postgres:latest

# 01-volumes.md Section 2.2
docker run -d -v agent_log:/app/logs my-agent
```

兩種語法可以互換：

```bash
--mount type=volume,source=db_data,target=/var/lib/postgresql/data
-v db_data:/var/lib/postgresql/data
```

| 面向 | `--mount` | `-v` |
|---|---|---|
| **例子：volume 名稱** | `db_data` | `agent_log` |
| **例子：container 內路徑** | `/var/lib/postgresql/data` | `/app/logs` |
| **例子：image** | `postgres:latest` | `my-agent` |
| **例子：container 名稱** | `--name my-db` | 沒寫，Docker 隨機取 |
| 格式 | `key=value`，每個欄位都有名字 | `來源:目標`，靠位置判斷 |
| 掛載類型怎麼決定 | 明確寫 `type=volume` 或 `type=bind` | 從左邊推斷：路徑是 bind mount，名字是 volume（規則見 [01-volumes.md](01-volumes.md) <u>Section 2.4</u>） |
| 可讀性 | 較長，但一眼看得懂 | 較短，但容易誤判類型 |
| 官方建議 | 推薦 | 簡單場合常用 |
| named volume 不存在時 | 自動建立（[01-volumes.md](01-volumes.md) <u>Section 2.2</u>） | 自動建立，行為相同 |
| bind mount 來源路徑不存在時 | **直接報錯** | **默默建立一個空資料夾** |

- 前四列（粗體）只是兩個例子剛好不同，和語法無關。
- 真正會造成行為差異的只有最後一列。

```bash
-v /home/me/data:/data
# /home/me/data 不存在 → 自動建立空資料夾，路徑打錯也不會發現

--mount type=bind,source=/home/me/data,target=/data
# /home/me/data 不存在 → 報錯，馬上發現
```

> 寫法不同，結果相同；`--mount` 較明確、容易除錯，`-v` 較短，但 bind mount 路徑打錯時不會提醒你。
