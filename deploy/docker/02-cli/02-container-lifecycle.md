---
title: Container 生命週期
aliases: [docker run, docker stop, docker exec]
tags: [docker, cli, container]
created: 2026-08-04
related: ["[[01-instructions]]", "[[02-engine-architecture]]", "[[01-volumes]]", "[[01-images]]"]
updated: 2026-10-30
---
# Container 生命週期

建立 container、暫停它、用完丟掉的指令。

---
## 1. `docker run`：建立並執行 container

```bash
docker run <image_name/image_id> [override_command]
```

- 流程：
    - 1. 下載／讀取 image 範本
    - 2. 建立新 container
    - 3. 啟動它
    
- `override_command` 會覆蓋 image 內原本的啟動指令（`CMD`），見 [../03-dockerfile/01-instructions.md](../03-dockerfile/01-instructions.md) <u>Section 6</u>。

常見寫法：

```bash
$ docker run -it [image-id] [bash]     # 根據 image「建立」並「執行」container
$ docker run -p 8080:8080 <image-id>   # port mapping: localhost port:container port
$ docker run -d redis                  # 讓該 container 在背景執行
$ docker run -d -p 8080:8080 --name my-container <image-id>
```

<br/>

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

```mermaid
flowchart TD
    B["瀏覽器<br>http://localhost:8080"]
    subgraph HOST["host（你的電腦）"]
        HP["host port 8080"]
        subgraph CT["container：nginx"]
            CP["container port 80<br>Nginx 在這裡聽"]
        end
    end
    B -->|"① 連 localhost:8080"| HP
    HP ==>|"② -p 8080:80 轉送"| CP
    B --x|"⚠️ 沒有 -p：host 上沒有對應的 port，連不進去"| CP
    classDef ok fill:#dfd,stroke:#090,color:#060
    class CP ok
```

- 瀏覽器只看得到 host 的 port；container 的 port 80 在 container 自己的網路裡，要靠 `-p` 從 host port 轉送進去（②）。
- 冒號左邊是 host（`8080`，瀏覽器要連的），右邊是 container（`80`，Nginx 實際在聽的）。

>Port mapping 也能避免 **port 衝突**。在同一台電腦測試 3 個獨立的 Nginx 網站，它們在 container 內都必須用 port 80：
>
>- 三個不同的container
>
>```bash
>docker run -p 8001:80 nginx   # 網站 A
>docker run -p 8002:80 nginx   # 網站 B
>docker run -p 8003:80 nginx   # 網站 C
>```
>
> 瀏覽器輸入 `localhost:8001`、`localhost:8002` 就各自連到不同 container，互不干擾。

---
### 1.4 `-it`：開一個互動式 terminal

```bash
docker run -it <image_id/image_name> bash
```

`-it` 是 `-i` 和 `-t` 兩個 flag 寫在一起（跟 `ls -la` 一樣），各自解決一個問題：

| flag | 全名 | 做什麼 | 少了它會怎樣 |
| :---- | :---- | :---- | :---- |
| `-i` | `--interactive` | 把你的鍵盤輸入（stdin）接進 container | 打的字送不進去；`bash` 讀到 stdin 已結束就直接退出 |
| `-t` | `--tty` | 給 container 一個 terminal（TTY） | 指令能跑，但沒有 `root@abc123:/#` 這種 prompt，也不能用方向鍵、Tab 補全 |

四種組合的結果（推論，未實測）：

```bash
docker run ubuntu bash        # 兩個都沒有：bash 一啟動就退出，container 跟著停止
docker run -i ubuntu bash     # 只有 -i：可以打 ls 看到結果，但沒有 prompt，像在打字給一個沒畫面的程式
docker run -t ubuntu bash     # 只有 -t：看得到 prompt，但打的字送不進去，畫面卡住
docker run -it ubuntu bash    # 兩個都有：正常的互動式 shell
```

> 一句話：`-i` 管「輸入送得進去」，`-t` 管「看起來像一個 terminal」；要像平常一樣操作 shell，兩個都要。

**結尾的 `bash` 是什麼**

- 它是 container 要執行的程式，會蓋掉 image 預設的 `CMD`。
- `ubuntu` image 的預設 `CMD` 就是 `bash`，所以 `docker run -it ubuntu` 不加 `bash` 也會進到 shell（未實測）。
    - 會「啟動完就關閉」的是**沒加 `-it`** 的 `docker run ubuntu`：bash 沒有 stdin 可讀，馬上結束。
- image 的預設 `CMD` 不是 shell 時（例如 `nginx` 預設是啟動 web server），才一定要加 `bash` 或 `sh`。

**怎麼離開**

- 輸入 `exit` 或按 Ctrl+D：container **跟著停止**，因為 `bash` 就是這個 container 的主程式。
- 想離開但讓 container 繼續跑：按 Ctrl+P 再按 Ctrl+Q（detach）。

---
### 1.5 `--restart`：crash 後怎麼復活

Container 崩潰（crash）或 Docker 服務重啟時，container 該如何自我復活：

```bash
docker run -d --restart unless-stopped nginx
```

---
**四種 container 會停下來的情況**：

| 欄 | 發生了什麼 | 例子 |
| :---- | :---- | :---- |
| **exit 0（正常結束）** | container 裡的主程式自己跑完、正常退出 | 一個 `python backup.py` 跑完備份就結束 |
| **exit code 不為 0（壞掉）** | 主程式出錯退出 | Python 丟出沒有被處理的 exception、連不上 DB 就 `sys.exit(1)` |
| **Docker daemon 重啟時** | container 本來在跑，Docker 服務本身重啟了 | 主機重開機、`systemctl restart docker` |
| **手動 `docker stop` 後，daemon 重啟** | 你自己 `docker stop` 了它，之後 Docker 服務又重啟 | 你先把 container 停掉維修，晚上主機重開機 |

> **exit code 是什麼**：程式結束時回報的數字，`0` 代表成功，其他數字代表失敗。Docker 就是靠這個數字判斷 container 是「做完了」還是「壞掉了」。

<br/>

> **Docker daemon 是什麼**：在背景常駐的 Docker 主程式（`dockerd`），實際做事的都是它。
> - 你打的 `docker run`、`docker stop` 只是 client，負責把指令轉成 API request 送給 daemon。
> - daemon 才真正去 build image、建網路、啟動和監看 container（見 [../01-fundamentals/02-engine-architecture.md](../01-fundamentals/02-engine-architecture.md) <u>Section 1.2</u>）。
>
> ```text
> 你打 docker run nginx
>    │  docker CLI（client）：只負責傳話
>    ▼
> dockerd（daemon）：真正建立、啟動、監看 container
>    │
>    ▼
> nginx container
> ```
>

<br/>

> **負責重啟 container 的就是 daemon**：container 停下來時，由 daemon 依 `--restart` 決定要不要再把它啟動。所以「Docker daemon 重啟」指的是 daemon 本身停掉又起來，例如：
> - 主機重開機（Linux 上 daemon 通常由 systemd 在開機時自動啟動）
> - 手動 `sudo systemctl restart docker`
> - Windows / Mac 上關掉再打開 Docker Desktop（推論，未實測）
>
> daemon 停掉時，它管的 container 一般也跟著停；daemon 起來後，再依每個 container 的 policy 決定要不要拉起來，也就是表格最後兩欄在比較的情況。
>
> 一句話：daemon 是 Docker 在背景的「管理者」，restart policy 是你交代它「container 停了之後怎麼辦」的規則。

---

下面的 policy 表格回答一個問題：
- 「遇到這個情況，Docker 會不會自動把 container 再啟動？」✅ 代表會，❌ 代表不會。

| Policy | 一句話 | exit 0（正常結束） | exit code 不為 0（壞掉） | Docker daemon 重啟時 | 手動 `docker stop` 後，daemon 重啟 |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **`no`** | 預設值；死了就死了 | ❌ | ❌ | ❌ | ❌ |
| **`on-failure`** | 只有異常退出才重啟；可用 `on-failure:5` 限制次數 | ❌ | ✅ | ❌ | ❌ |
| **`always`** | 不管為什麼停都重啟，不限次數 | ✅ | ✅ | ✅ | ✅ |
| **`unless-stopped`** | 跟 `always` 幾乎一樣 | ✅ | ✅ | ✅ | ❌ |

```mermaid
flowchart TD
    STOP["container 停止了"]
    Q{"為什麼停？"}
    E0["會重啟：always、unless-stopped<br>不重啟：no、on-failure"]
    E1["會重啟：on-failure、always、unless-stopped<br>不重啟：no"]
    MS["當下都不重啟"]
    DR["always：會起來<br>unless-stopped：不會起來<br>no、on-failure：不會起來"]
    STOP --> Q
    Q -->|"exit 0<br>例如 script 正常跑完"| E0
    Q -->|"exit code 不為 0<br>例如 Python 丟出未處理的 exception"| E1
    Q -->|"手動 docker stop"| MS
    MS -->|"之後 Docker daemon 重啟"| DR
    classDef diff fill:#fff3cd,stroke:#b8860b,color:#5c4400
    class DR diff
```

- `always` 和 `unless-stopped` 唯一的差別在黃色那格：手動 `docker stop` 過的 container，daemon 重啟後 `always` 會把它拉起來，`unless-stopped` 不會。
- 手動 `docker stop` 一律不會觸發重啟；policy 要等 daemon 重啟或你手動 `docker start` 才再生效。
- 啟動不到 10 秒就掛掉的 container，restart policy 不會生效（Docker 要它先「成功啟動」）。

> [!note] 和原筆記的差異
> 原筆記沒提 `on-failure` 在 daemon 重啟時的行為；官方文件寫明：「It doesn't restart the container if the daemon restarts.」所以表格裡 `on-failure` 的「daemon 重啟時」是 ❌。
>
> 查證日期：2026-10-30，引自 [Docker docs: Start containers automatically](https://docs.docker.com/engine/containers/start-containers-automatically/)，未實測。

---
## 2. `docker exec`：開後門 進入執行中的 container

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
- 要保留資料，用 volume，見 [../04-storage-and-networking/01-volumes.md](../04-storage-and-networking/01-volumes.md)。
