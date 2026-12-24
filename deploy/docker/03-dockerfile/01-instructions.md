---
title: Dockerfile 指令
aliases: [Dockerfile, CMD, ENTRYPOINT]
tags: [docker, dockerfile]
created: 2026-08-04
related: ["[[02-minimal-base-images]]", "[[02-layers-and-caching]]", "[[02-container-lifecycle]]"]
updated: 2026-10-29
---
# Dockerfile 指令

## 1. `FROM`：選基底

- 每份 Dockerfile 的第一行指令必定是 `FROM`。
- 告訴 Docker 用什麼做基底：
    - 跑 Python 專案，抓官方的 `python`。
    - 跑前端，抓 `node`。

```dockerfile
# 1. 選擇地基
FROM python:3.11-slim
```

> 推薦用帶 `-slim` 或 `-alpine` 尾巴的版本（例如 `python:3.11-slim`）。它們是刪掉不必要工具的極輕量 Linux，能讓 image 從約 1GB 降到約 100MB。為什麼這也提高安全性，見 [../06-production/02-minimal-base-images.md](../06-production/02-minimal-base-images.md)。

---
## 2. `WORKDIR`：切換工作目錄

- 相當於 Linux 的 `mkdir /app` + `cd /app`。
- 在 container 內建立 `/app` 資料夾，之後所有指令（`COPY`、`RUN`、`CMD`）都在這個資料夾裡執行。

```dockerfile
# 2. 建立並切換工作目錄
WORKDIR /app
```

> 為什麼不用 `RUN cd /app`？Dockerfile 裡每一行指令都是獨立的；這行 `RUN cd /app`，下一行又會回到根目錄。所以切換目錄一律只能用 `WORKDIR`。

<br/>

> **Linux 路徑：絕對 vs 相對**：
>
> Container 內部跑的都是精簡版 Linux。Linux 的檔案系統只有一個起點 `/`，所有硬碟、資料夾、套件都掛載（mount）在這棵樹的某個分支底下。
>
> - **絕對路徑**：以 `/` 開頭，代表從樹根出發，例如 `/app`、`/var/lib/postgresql/data`、`/etc/nginx`。
> - **相對路徑**：不以 `/` 開頭，從目前所在的目錄出發。
>
> 慣例：
> - 第一個 `WORKDIR` 用絕對路徑，固定不動。
> - 後面的指令（`COPY`、`RUN`…）都用相對路徑（例如 `COPY . .`），自動對齊 `WORKDIR` 的位置。
>
> `WORKDIR` 本身也可以接相對路徑，會疊在前一個 `WORKDIR` 上：
>
> ```dockerfile
> WORKDIR /a
> WORKDIR b
> WORKDIR c
>
> RUN pwd
> ```
>
> `pwd` 印出 `/a/b/c`（推論：依相對路徑疊加規則，未實測）。

---
## 3. `COPY` vs `ADD`

### 3.1 `COPY`

- 把本機檔案原封不動複製一份到 container 內部。
- 99% 的情況用它。

```dockerfile
# 把本機的 requirements.txt 複製到容器的當前目錄（也就是 /app/）
COPY requirements.txt ./
```

`COPY . .`：把本機目前目錄下的所有檔案，複製到 container 內的工作目錄（`/app`）。

---
### 3.2 `ADD`

除了複製，`ADD` 多了兩個功能：
1. **自動解壓縮**：丟一個 `.tar.gz` 或 `.zip` 給它，搬進 container 的瞬間會自動解壓成資料夾。
2. **支援遠端網址**：給它一個 URL，它會上網把檔案抓下來放進 container。

```dockerfile
ADD source.tar.gz ./
```

**為什麼不常用**：
- 自動解壓縮有時會弄亂目錄。
- 從網路抓檔案無法控制 cache。

> Docker 官方明確指引：除非真的需要自動解壓縮 tar 檔，否則一律用 `COPY`。

---
## 4. `RUN`：build 期間執行指令

- 在 **image 打包階段（build 期間）** 執行，負責把環境建好。
- 開發時需要安裝的套件（`npm install`、`apt-get install`、`pip install`）都寫在 `RUN` 後面。

```dockerfile
# 4. 安裝套件
RUN pip install --no-cache-dir -r requirements.txt
```

**Cache 最佳化**：Docker 打包時一行一行往下執行並做 cache。
- `requirements.txt` 沒變時，遇到 `RUN pip install` 會直接跳過（Using cache），0.1 秒完成 build。
- 這就是為什麼要先 `COPY` 依賴清單、再 `RUN` 安裝，最後才 `COPY` 剩餘原始碼。

Docker 判斷這一行能不能用 cache，只需確認兩件事：
1. **上一步沒變**：`requirements.txt` 檔案指紋一致。
    - `requirements.txt` 是在上一個指令（上一層）處理的，檢查它非常簡單、快速。
2. **這一步的文字沒變**：依然是那行安裝指令。

細節見 [02-layers-and-caching.md](02-layers-and-caching.md)。

---
## 5. `EXPOSE`：寫給人看的備忘錄

- 寫給人類、也給 Docker 參考的備忘錄，代表「這個 agent 啟動後會在裡面監聽 port 8000」。

```dockerfile
# 6. 備忘錄：通知大家這隻程式聽 8000 port
EXPOSE 8000
```

> [!warning] `EXPOSE 8000` 不等於 `-p 8000:8000`
> 它完全沒有打通網路對應的功能。執行 container 時仍然**必須**手動加上 `docker run -p 8000:8000`，外面的電腦才連得進去。見 [../02-cli/02-container-lifecycle.md](../02-cli/02-container-lifecycle.md) <u>Section 1.3</u>。

---
## 6. `CMD` vs `ENTRYPOINT`

> container啟動後，自動run的指令

兩個指令都在定義「container 開機（`docker run`）那一瞬間要執行的主程式」。

**寫法規則（exec form）**：指令中遇到空格或 flag，就用逗號切開，變成陣列裡的一個獨立字串。
- 例如：`uvicorn main:app --host 0.0.0.0`
- 要切成：`["uvicorn", "main:app", "--host", "0.0.0.0"]`

---
### 6.1 `CMD`：預設指令，`隨時可被覆蓋`

```dockerfile
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

這行設定了開機後的預設指令。執行時如果在 image 名稱後面接了指令：

```bash
docker run my-agent python test.py
```

container 開機就**不會**執行 uvicorn，而是改執行 `python test.py`。

---
### 6.2 `ENTRYPOINT`：container 的本質，`不會被覆蓋`

`ENTRYPOINT` 不會被手動指令覆蓋，而是把手動指令**當作參數塞在它後面**。

兩者組合：

```dockerfile
ENTRYPOINT ["python"]
CMD ["main.py"]
```

- 不給手動參數：開機執行 `python main.py`。
- 使用者手動輸入 `$ docker run my-agent debug.py`：
    - container 開機執行 `python debug.py`。
    - 使用者輸入的 `debug.py` 取代了 `CMD`，變成 `ENTRYPOINT` 的參數。

> `ENTRYPOINT` 固定「用什麼程式跑」，`CMD` 提供「預設跑什麼」，使用者只能換後者。

---
## 7. 完整範例

```dockerfile
# 1. 地基：輕量 Python
FROM python:3.11-slim

# 2. 客廳：切換工作目錄
WORKDIR /workspace

# 3. 搬運依賴清單（為了善用 Docker 快取層，不輕易重新 install）
COPY requirements.txt .

# 4. 安裝套件
RUN pip install --no-cache-dir -r requirements.txt

# 5. 搬運剩下的專案程式碼（例如 main.py, agents 資料夾等）
COPY . .

# 6. 備忘錄：通知大家這隻程式聽 8000 port
EXPOSE 8000

# 7. 開機一鍵啟動服務
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```
