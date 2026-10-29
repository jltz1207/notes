---
tags: [docker, cli, container]
created: 2026-08-04
updated: 2026-10-29
---
# Container 生命週期

建立 container、暫停它、用完丟掉的指令。

---
## 1. `docker run`：建立並執行 container

```bash
docker run <image_name/image_id> [override_command]
```

- 流程：下載／讀取 image 範本 → 建立新 container → 啟動它。
- `override_command` 會覆蓋 image 內原本的啟動指令（`CMD`），見 [../03-dockerfile/01-instructions.md](../03-dockerfile/01-instructions.md) <u>Section 6</u>。

常見寫法：

```bash
$ docker run -it [image-id] [bash]     # 根據 image「建立」並「執行」container
$ docker run -p 8080:8080 <image-id>   # port mapping: localhost port:container port
$ docker run -d redis                  # 讓該 container 在背景執行
$ docker run -d -p 8080:8080 --name my-container <image-id>
```

> **Run container 和 run app 是同時發生的**：
>
> 1. **Image**：躺在硬碟裡的唯讀檔案，裝著作業系統底座、Python code、要灌進去的變數規格（`.env`）。像 App 的安裝光碟，還沒開始執行。
> 2. **Container**：執行 `docker run` 或 `docker compose up` 時，Docker engine 把唯讀的 image 解開，在 RAM 裡劃出一塊完全隔離的空間，這就是 container。
> 3. **Your App**：container 建好的那一瞬間，裡面的作業系統立刻執行你的啟動指令（PID 1，例如 `python main.py`），App 就在 container 的 RAM 裡跑起來了。

---
### 1.1 `--rm`：用完即丟

Container 停止後自動刪除。

---
### 1.2 `-d`：背景執行（detached mode）

- **前台模式（不加 `-d`）**：
    - Terminal 立刻被 container 綁住，container 輸出的 log 會一直刷你的螢幕。
    - 無法再輸入其他指令，除非按 `Ctrl + C` 把 container 強制關閉。
    - 適用於剛寫好新環境、想親眼看它開機有沒有報錯（debug）時。
- **背景模式（加上 `-d`）**：
    - Docker 啟動 container 後只印出一行長長的 Container ID，然後立刻把 terminal 還給你。
    - Container 在背景執行，你可以繼續打別的指令。

---
### 1.3 `-p`：port mapping

```bash
-p host_port:container_port
```

`-p 8080:80` 把 host 的 port `8080` 連到 container 內的 port `80`。

- Container 的 port 80 **不等於** host 的 port 80；沒有 mapping，外面連不進去。

```text
[ 你的實體電腦瀏覽器 ]
        │
        ▼ (敲擊本機的 Port 8080)
┌──────────── host ────────────┐
│ Local Computer (Port 8080)   │
└──────────────────────────────┘
        │  <- Docker 橋樑 (Port Mapping)
┌───────▼──── container ───────┐
│ Nginx Container (Port 80)    │
└──────────────────────────────┘
```

Port mapping 也能避免 **port 衝突**。在同一台電腦測試 3 個獨立的 Nginx 網站，它們在 container 內都必須用 port 80：

```bash
docker run -p 8001:80 nginx   # 網站 A
docker run -p 8002:80 nginx   # 網站 B
docker run -p 8003:80 nginx   # 網站 C
```

> 瀏覽器輸入 `localhost:8001`、`localhost:8002` 就各自連到不同 container，互不干擾。

---
### 1.4 `-it`：開一個互動式 terminal

```bash
docker run -it <image_id/image_name> bash
```

- **`-i`（interactive）**：保持標準輸入開啟，讓你能輸入指令。
- **`-t`（tty）**：配一個虛擬終端機，讓你看到類似 Linux 的操作畫面。
- **`-it`**：兩者合體。
- **`bash`**：
    - 只下 `docker run -it ubuntu`，Docker 會啟動 Ubuntu，但沒說進去要做什麼，它可能啟動完就沒事做而關閉。
    - 加上 `bash` 是明確告訴 Docker：打開 Ubuntu 的 terminal，把鍵盤接進去，我要在裡面打 Linux 指令。

---
### 1.5 `--restart`：crash 後怎麼復活

Container 崩潰（crash）或 Docker 服務重啟時，container 該如何自我復活：

1. **`no`**：預設值。死了就死了，絕不自動重啟。
2. **`on-failure`**：只有程式異常退出（exit code 不為 0，代表壞掉了）時才自動重啟。
3. **`always`**：不管為什麼停止（哪怕是正常結束），Docker 都會無限次嘗試重啟它。
    - Docker 服務（Daemon）重啟時，它也會跟著自動啟動。
4. **`unless-stopped`**：跟 `always` 幾乎一樣。
    - 唯一差別：如果你手動下了 `docker stop`，Docker 服務重啟時它就**不會**再自動起來。

---
## 2. `docker exec`：進入執行中的 container

Container 已經用 `-d` 在背景順利執行，突然遇到問題時，用 `docker exec -it` 開後門溜進去檢查、敲指令。

```bash
$ docker exec -it <container-name> bin/bash
$ docker exec -it <container-id | container-name> sh
```

- **`bin/bash`**（完整版 terminal）
    - 完整路徑 `/bin/bash`（Linux 上 `bash` 執行檔通常放在 `bin` 底下）。
    - 功能強大：支援 `Tab` 自動補齊、上下鍵切換歷史指令、彩色文字。
    - Container 以 Ubuntu、Debian、CentOS 等較大的系統做底層時，直接選 `bin/bash`。
- **`sh`**（精簡版 terminal，Bourne Shell）
    - Linux 祖先級的 shell，功能陽春：通常不支援 `Tab` 補齊、沒有彩色字，上下鍵有時會出現 `^[[A` 亂碼。
    - **`bin/bash` 進不去時改用它**：很多輕量 image（例如只有 5MB 的 Alpine Linux）為了瘦身會刪掉 `bash`；但 `sh` 是 Linux 基本骨架，一定內建。

---
## 3. 開關與狀態控制

- **`docker start [container-id]`**
    - 喚醒已經存在的 container。
    - 不建立新 container，而是讓之前被 `stop` 的 container 原地復活，裡面的檔案和修改都保留。
- **`docker stop [container-id]`**
    - 溫和地停止執行中的 container（送出 SIGTERM），讓程式有時間存檔、斷開連線。
- **`docker restart [container-id]`**
    - 等同先 `stop` 再 `start`。通常在修改了 container 內某個設定檔後使用。

---
## 4. 刪除：`docker rm`

```bash
docker rm my-container
```

- 刪除 container，它的生命就此結束，裡面沒保存的暫存資料也會消失。
- 必須先 `stop` 才能 `rm`。
- 要保留資料，用 volume，見 [../04-storage-and-networking/01-volumes-and-bind-mounts.md](../04-storage-and-networking/01-volumes-and-bind-mounts.md)。
