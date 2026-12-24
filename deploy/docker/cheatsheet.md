---
title: Docker 重點速記
aliases: [docker key points, docker recall]
tags: [docker, cheatsheet, recall]
created: 2026-12-20
related: ["[[cmd]]", "[[deploy/docker/README]]"]
---
# Docker 重點速記

> 用來快速回想本資料夾每篇筆記的重點，不是新內容：沒有另外實測，查證狀態（實測／引自官方文件／推論）以原筆記為準。指令速查見 [cmd.md](cmd.md)。

---
## 0. 全貌：Dockerfile、image、container、storage

```mermaid
flowchart LR
    DF["Dockerfile<br>FROM python:3.11-slim<br>RUN pip install ...<br>COPY . ."] -->|"docker build -t my-agent:v1 ."| IMG

    subgraph IMG["image my-agent:v1：唯讀 layers"]
        L3["COPY . .（code）"]
        L2["RUN pip install（套件）"]
        L1["FROM python:3.11-slim"]
    end

    IMG -->|"docker run"| CA
    IMG -->|"docker run"| CB

    subgraph CA["container A：production"]
        WA["writable layer<br>docker rm 後消失"]
    end

    subgraph CB["container B：開發"]
        WB["writable layer<br>docker rm 後消失"]
    end

    V["named volume agent_log<br>Docker 管理，rm 後還在"] <-->|"-v agent_log:/app/logs"| CA
    H["host 專案資料夾 ./<br>自己管理，雙向同步"] <-->|"bind mount .:/app"| CB
```

- 同一個 image 跑出的 container 共用唯讀 layers，各自只有一層 writable layer；`docker rm` 會連它一起刪，要留的資料放 volume（<u>Section 4.1</u>）。
- Bind mount 蓋住 image 裡的 `/app`，開發時 container 看到的是 host 上正在改的 code（<u>Section 4.2</u>）。

---
## 1. 01-fundamentals：基礎概念

### 1.1 [01-what-is-docker.md](01-fundamentals/01-what-is-docker.md)

- Docker 把 app 和它需要的一切（Python 版本、driver、設定、套件）包成 container，到哪都一樣跑。
- VM vs container：
    - VM：每台自帶 Guest OS，經 Hypervisor，GB 級、開機數分鐘。
    - Container：共用 host 的 **kernel**，MB 級、毫秒啟動。
- 「共用 OS」只共用 kernel；user space（glibc、apt）都在 image 裡。
- Mac / Windows 跑 Linux container，靠背景的輕量 Linux VM（Windows 用 WSL2）。
- **One container = one service**：故障隔離、獨立擴展、log 不混在一起。

---
### 1.2 [02-engine-architecture.md](01-fundamentals/02-engine-architecture.md)

- 三個元件：
    - **Client**（`docker` 指令）：只負責把指令轉成 REST API request。
    - **Daemon**（`dockerd`）：真正 build、建網路、建 volume、跑 container。
    - **Registry**：存 image，預設 Docker Hub。
- Client 和 Daemon 走 UNIX domain socket（Windows 是 named pipe），不經網路。
- `docker run ubuntu` 四步：Client 送 request → Daemon 查本機 → 沒有就從 registry pull → 建可寫層並啟動。

---
### 1.3 [03-components-and-workflow.md](01-fundamentals/03-components-and-workflow.md)

- Dockerfile（文字指令）→ `build` → Image（唯讀模板）→ `run` → Container（執行中的 process）。
- 多個 container 共用同一疊唯讀 layer，各自只有最上面一層 writable layer。
- Image 不可變：**改了 code 要重新 `docker build`**，再用新 image 起 container。
- Python 不用編譯，`docker build` 也不產生 `.pyc`；它是「組裝環境 + code + 套件」。
    - 例外：套件含 C 原始碼（`bcrypt`、DB driver）時，`pip install` 會在背景呼叫 GCC 編譯。
- 含密碼的 `.env` 不要 build 進 image，要在 runtime 注入。

---
## 2. 02-cli：基本指令

### 2.1 [01-images.md](02-cli/01-images.md)

- `docker build -t name:tag .`：`.` 是 build context，也是找 Dockerfile 的地方。
- 常用 flag：
    - `--file`：Dockerfile 不叫 `Dockerfile` 時。
    - `--secret`：傳 build 用的憑證，不寫進 layer。
    - `--progress=plain`：印完整 log 找錯。
- 改 code 後：`stop` + `rm` 舊 container → 重新 `build` → 用新 image `run`。
- `docker rmi`：有 container 在用（即使已停止）就刪不掉。

---
### 2.2 [02-container-lifecycle.md](02-cli/02-container-lifecycle.md)

- `docker run <image> [cmd]`：結尾的 cmd 會覆蓋 image 的 `CMD`。
- Flag：
    - `--rm`：停止後自動刪除。
    - `-d`：背景執行。
    - `-p host:container`：沒有 `-p`，container 的 port 從 host 連不進去。
    - `-it`：`-i` 管輸入送得進去，`-t` 管像 terminal；兩個都要。
- `exit` 會停掉以 `bash` 為主程式的 container；Ctrl+P、Ctrl+Q 才是離開但不停。
- Restart policy：

| Policy | exit 0 | exit 非 0 | daemon 重啟 | 手動 stop 後 daemon 重啟 |
|---|---|---|---|---|
| `no`（預設） | ❌ | ❌ | ❌ | ❌ |
| `on-failure` | ❌ | ✅ | ❌ | ❌ |
| `always` | ✅ | ✅ | ✅ | ✅ |
| `unless-stopped` | ✅ | ✅ | ✅ | ❌ |

- 手動 `docker stop` 當下一律不重啟；啟動不滿 10 秒就掛的 container，policy 不生效。
- `docker exec -it <name> bash`；Alpine 這類沒有 bash 的 image 改用 `sh`。
- `stop` 送 SIGTERM，保留 container；`rm` 才刪，刪了沒存在 volume 的資料就沒了。

---
### 2.3 [03-container-inspection.md](02-cli/03-container-inspection.md)

- `docker ps`（執行中）、`docker ps -a`（含已停止）。
- `docker logs -f`：讀的是 host 上的 `-json.log`，不是進 container 讀。
- `docker inspect`：靜態規格（IP、env、`Mounts`、`Ports`、`State.OOMKilled`）。
- `docker top`：動態狀態，container 裡現在跑哪些 process。
- 看所有環境變數：`docker exec -it <name> sh` 後跑 `printenv`。

---
## 3. 03-dockerfile：撰寫與發佈 image

### 3.1 [01-instructions.md](03-dockerfile/01-instructions.md)

- `FROM`：第一行，選 base；推薦 `-slim` / `-alpine`。
- `WORKDIR`：等於 `mkdir` + `cd`；`RUN cd` 無效，因為每行獨立。
    - 第一個用絕對路徑，之後 `COPY . .` 這類用相對路徑。
- `COPY` vs `ADD`：一律用 `COPY`；`ADD` 只在要自動解壓 tar 時用。
- `RUN`：build 期間執行，用來裝套件。
- `EXPOSE`：只是備忘錄，**不等於 `-p`**。
- `CMD` vs `ENTRYPOINT`：
    - `CMD`：預設指令，`docker run image xxx` 會整個覆蓋。
    - `ENTRYPOINT`：固定「用什麼程式跑」，使用者的參數接在它後面。
    - `ENTRYPOINT ["python"]` + `CMD ["main.py"]`，`docker run my-agent debug.py` → `python debug.py`。
- 用 exec form：`["uvicorn", "main:app", "--host", "0.0.0.0"]`。

---
### 3.2 [02-layers-and-caching.md](03-dockerfile/02-layers-and-caching.md)

- 每個指令一層唯讀 layer，只記和下一層的差異；後面的層刪不掉前面層的內容。
- Cache 判斷：
    - `COPY`：比對檔案內容的 hash。
    - `RUN`：不看檔案，只看上一層有沒有用 cache、這行文字有沒有變。
- **雪崩效應**：某層 cache 失效，之後所有層都重做。
- 排序原則：最少變動的放上面。
    - 好順序：`COPY requirements.txt` → `RUN pip install` → `COPY . .`。
    - 壞順序：先 `COPY . .`，改一行 code 就重裝全部套件。
- `docker history <image>`：看每層的指令與大小。

---
### 3.3 [03-image-references.md](03-dockerfile/03-image-references.md)

- 完整名稱：`registry/namespace/repository:tag`，只有 repository 必填。
    - 預設：`docker.io`、`library`、`latest`。
    - `python:3.11-slim` = `docker.io/library/python:3.11-slim`。
    - 第一段含 `.`、`:` 或是 `localhost`，才當成 registry。
- `latest` 只是預設字串，**不會自動指向最新版**。
- `-t v1.0.1` 只寫 tag 是陷阱：`v1.0.1` 會被當成 repository 名稱。
- 三種指定方式：

| 方式 | 會不會變 | 範圍 | 用途 |
|---|---|---|---|
| name:tag | 會，可被重新 push 覆蓋 | 本機 + registry | 日常溝通 |
| digest `@sha256:...` | 不會 | 本機 + registry | 固定 base image、確保部署同一份 |
| image ID | 不會 | 只在本機 | 本機指令，不要寫進 Dockerfile |

- Tag 是 pointer：多個名字可以指向同一個 image，一個名字同時只指一個。
- `docker tag` 只是多貼一個名字，不複製檔案；名字的前綴決定 push 去哪個 registry / 帳號。
- 不加 `-t` 的 build 會產生 `<none>:<none>`（dangling image）。

---
### 3.4 [04-distributing-images.md](03-dockerfile/04-distributing-images.md)

- Production 不要只用 `latest`，看不出線上跑哪一版。
- Tag 策略混用：
    - SemVer：`v1.0.1`（最推薦）。
    - Git commit SHA：`git-a1b2c3d`（CI/CD 常用，方便追溯）。
    - 環境：`staging`、`prod`。
- Registry：Docker Hub（公開）、AWS ECR、GHCR。
- 流程：`docker login` → `build -t jerrychang/my-agent:v1.0.1` → `push`；舊 tag 留著可回滾。

---
## 4. 04-storage-and-networking：資料與網路

### 4.1 [01-volumes.md](04-storage-and-networking/01-volumes.md)

- Container 是短暫的，`rm` 後可寫層的資料全消失；要保留就用 mount。
- 三種 mount：
    - named volume：有名字，Docker 管位置。
    - anonymous volume：沒名字（隨機 hash），Docker 管。
    - bind mount：host 路徑，自己管。
- Volume 不用先 create，`-v agent_log:/app/logs` 不存在時會自動建立。
    - 例外：要指定 driver（如 NFS），或 Compose 寫 `external: true`。
- Windows + Docker Desktop：volume 在 `docker-desktop` distro 裡，不在你的 Ubuntu。
- Compose：
    - service 底下 `volumes:` 是掛載（list），top-level `volumes:` 是宣告（map）。
    - 用到 named volume 就**必須** top-level 宣告。
    - 冒號左邊以 `/`、`./`、`../`、`~` 開頭是 bind mount，否則是 named volume。
    - 實際名稱會加專案前綴：`db_data` → `my-agent_db_data`。
- Anonymous volume：`down` 再 `up` 會換新的空 volume，舊的變孤兒 → **資料庫不要用**。
- `docker volume prune`：清掉沒被使用的 volume。
- Non-root user 寫 named volume：
    - Volume 第一次建立時沿用 image 裡那個目錄的**擁有者**，所以要在 Dockerfile 先 `mkdir` + `chown`。
    - Image 裡沒有那個目錄 → volume 屬於 root → `Permission denied`。
    - Docker Desktop 上 Windows 資料夾的 bind mount 是 `root` + `777`，寫得進去。

---
### 4.2 [02-bind-mounts.md](04-storage-and-networking/02-bind-mounts.md)

- Bind mount：host 資料夾和 container 目錄雙向即時同步，**只用在開發**。
- 它會蓋住 image 裡同一路徑的內容（image 的 code 還在，只是看不到）。
- 熱重載要兩個都有：
    - bind mount：檔案同步。
    - `uvicorn ... --reload`：程式重新載入（要覆蓋 `CMD` 加上）。
- `.venv` 陷阱：`.:/app` 會讓 host 的 Windows 版 `.venv` 蓋掉 container 的 Linux 版。
    - 解法：多加一行 anonymous volume `- /app/.venv/`。
    - 副作用：`up` 重建 container 時沿用舊的 `.venv`，改了依賴要加 **`-V`**（`--renew-anon-volumes`）。
- 巢狀 mount：比較精確的路徑優先；`/app` 是 bind mount、`/app/chroma_data` 是 volume 時，host 的 `chroma_data/` 看不到。
- `--mount` vs `-v`：結果相同；唯一行為差異是 bind mount 路徑不存在時，`--mount` 報錯、`-v` 默默建空資料夾。

---
### 4.3 [03-what-to-store.md](04-storage-and-networking/03-what-to-store.md)

- **Code 不該放進 volume**：code 屬於 image。
- 陷阱：`loginapi-appdata:/app` 掛了 named volume：
    - 第 1 次 `up`：volume 是空的，Docker 把 image 的 `/app`（v1）複製進去。
    - 之後再 `--build`：volume 有內容就不再複製，container 永遠跑 v1，而且沒有錯誤訊息。
- 正確做法：
    - Production：`/app` 不掛任何東西。
    - 開發：bind mount + `--reload`。
    - 要保留執行期資料：只掛子目錄，例如 `/app/uploads`。
- 卡在舊 code 時不要 `down -v`（會刪掉所有 named volume），只 `docker volume rm` 那一個。
- 該放 volume 的四種資料：資料庫檔案、log、使用者上傳檔案、AI model cache / 向量庫。

---
### 4.4 [04-networking.md](04-storage-and-networking/04-networking.md)

- 三種 driver：
    - **Bridge**（預設）：每個 container 有虛擬 IP。
    - **Host**：直接用 host 的 IP 和 port。
    - **None**：只有 loopback，完全斷網。
- Default `bridge` 只能用 IP 互連，IP 重啟會變。
- **User-defined bridge** 才能用 container 名稱當 DNS：`postgresql://...@my-postgres-db:5432/mydb`。
- Host 模式：
    - 效能好（不經 NAT），container 之間用 `localhost` 溝通。
    - 不能做 port mapping，兩個 container 搶同一個 port 會 `Address already in use`。
- None 模式：處理敏感資料、純運算批次工作。
- `-p 80:6379`：host 的 80 轉到 container 的 6379，不用改 Redis 設定。

---
## 5. 05-compose：多 container 編排

### 5.1 [01-compose-file.md](05-compose/01-compose-file.md)

- 用一個 `docker-compose.yml` 取代多條 `docker run`，一條 `docker compose up` 全部起來。
- 用 v2 的 `docker compose`（空格）；不用再寫 `version:`。
- 三大區塊：`services`、`volumes`、`networks`。
- `build:` 的行為：
    - `context: .` 相對於 YAML 所在目錄。
    - **只有 image 不存在時才自動 build**；改了 code 要 `up --build`。
- 不寫 `networks:` 也通：Compose 自動建 `<專案名稱>_default`，可以用 service name 互連。
- 要 top-level 宣告的是獨立於 container 的資源（named volume、network）；`ports`、`image`、bind mount 不用。
- `ports` 只影響 host 連進來；service 之間互連不需要 `ports`。
- 坑：
    - bridge 裡的 `localhost` 是 container 自己，連別的 service 要寫 service name。
    - 不要用 `postgres:latest`：PostgreSQL 18 改了資料路徑，固定用 `postgres:17`。
    - `container_name` 寫死會和其他專案衝突，也不能 `--scale`。

---
### 5.2 [02-env-and-depends-on.md](05-compose/02-env-and-depends-on.md)

- `.env` 放機密，YAML 用 `${VAR}` 引用；`.env` 要加進 `.gitignore`。
- Compose 自動讀 **YAML 旁邊**的 `.env`，在 host 上、建 container 之前完成替換。
    - shell 有同名變數時，shell 的優先。
    - 找不到 `.env` 不報錯，沒定義的 `${VAR}` 變空字串並警告。
- 換檔：`docker compose --env-file .env.prod up -d`。
- `environment:` 的 list（`- KEY=VALUE`）和 map（`KEY: VALUE`）寫法效果一樣。
- `env_file`、`environment:`、`${VAR}`：
    - `env_file` **不會**用來替換 `${VAR}`。
    - 同名變數 `environment:` 優先；`KEY: ${KEY}` 讀不到 `.env` 時變空字串，**蓋掉** `env_file` 的值。
- Host 和 container 各一份 env 檔：`DATABASE_URL` 在 host 用 `localhost`，在 container 用 service 名稱（如 `.env.dev` / `.env.docker`）。
- **`depends_on` 只保證啟動順序（Running），不保證 Ready**。
    - 解法 A：程式加 retry loop。
    - 解法 B：`condition: service_healthy` + 被依賴的 service 定義 `healthcheck`。

---
### 5.3 [03-healthcheck.md](05-compose/03-healthcheck.md)

- 沒有 healthcheck：只看 PID 1 還在不在（Running / Exited）。
- 有 healthcheck：多了 `starting` → `healthy` / `unhealthy`。
- 判斷只看檢查指令的 exit code：`0` healthy、`1` unhealthy、`2` 保留不要用。
- 參數：
    - `interval`：多久檢查一次（預設 30s）。
    - `timeout`：單次等多久就算失敗。
    - `retries`：連續失敗幾次才 unhealthy（預設 3）。
    - `start_period`：開機寬限期，期間失敗不計。
- 前提：image 要有 `curl`（slim 沒有，可改用 `python -c urllib...`），app 要真的有 `/healthz`。
- `/healthz` 應該檢查依賴（Redis、模型是否載入），失敗回 500。
- `condition` 三個值：`service_started`（預設）、`service_healthy`、`service_completed_successfully`（一次性任務，如 migration）。
- **unhealthy 不會自動重啟**：
    - restart policy 只在 process 結束時觸發。
    - 單機要靠外部工具（watchdog script、autoheal），集群交給 Kubernetes / Swarm + load balancer。

---
### 5.4 [04-operations.md](05-compose/04-operations.md)

- `up -d`：建 network / volume → 需要時 build → 依 `depends_on` 順序啟動 → 背景執行。
- `down`：刪 container 和 network，**保留 volume**。
- `down -v`：連 named volume 永久刪除（資料庫資料也沒了）。
- `up -d --scale ai-agent=3`：水平擴展。
    - `ports` 不能寫死 host port，改寫 `"8000"`，讓 Docker 隨機分配。
    - `container_name` 也要拿掉。

---
### 5.5 [05-examples.md](05-compose/05-examples.md)

- langchain-academy：`langgraph-api` 用 `service_healthy` 等 Redis（`redis-cli ping`）和 Postgres（`pg_isready`）。
- 連線字串用 service name 當 hostname（`langgraph-redis`、`langgraph-postgres`），不是 `localhost`。
- `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` 只在**第一次開機**（volume 空的）時生效。
- 能跑 `docker inspect` 的人看得到 `Env` 裡的明文密碼；密碼改放 `.env` 用 `${VAR}` 引用。

---
## 6. 06-production：production 最佳化

### 6.1 [01-multi-stage-builds.md](06-production/01-multi-stage-builds.md)

- 問題：`gcc`、`make` 這類編譯工具留在最終 image，體積大又給攻擊者工具。
- 解法兩個 stage：
    - builder：完整版 image 裝 `gcc`，`pip wheel` 編成 `.whl`。
    - final：`python:3.11-slim`，`COPY --from=builder` 只搬成品，`pip install --no-index --find-links`。
- 同一個 stage 裡裝完再刪沒用：刪除只是加一個 **whiteout** 標記，前面那層照樣佔空間。
- 只有「從沒放進最終那疊 layer」的東西才不佔空間。
- 要裝 `gcc` 的訊號：`command 'gcc' failed`、`Failed building wheel`。

---
### 6.2 [02-minimal-base-images.md](06-production/02-minimal-base-images.md)

- `python:3.11`：完整 Debian，約 1GB，漏洞多。
- `python:3.11-slim`：精簡 Debian，約 100 多 MB。
- Alpine：約 5MB，沒有 `bash`。
- 工具越少，攻擊面越小；搭配 multi-stage：完整版編譯、slim 執行。

---
### 6.3 [03-buildkit.md](06-production/03-buildkit.md)

- 新版 Docker 預設啟用 BuildKit。
- 先畫 DAG，互不依賴的 stage 平行 build；總時間取決於最慢的 stage。
- `RUN --mount=type=cache,target=/root/.cache/pip pip install ...`：
    - `requirements.txt` 改了、layer cache 失效時，pip 仍可重用上次下載的套件。
    - cache 內容不進 image layer。
- Cache 跨開關機、跨專案共用。
- `docker system prune` 會不會清這塊 cache：原筆記說不會，推論是會，**未實測**；只清它用 `docker builder prune`。

---
### 6.4 [04-security-hardening.md](06-production/04-security-hardening.md)

- 預設以 root 執行；建低權限使用者後 `USER appuser`，`COPY --chown`。
    - `addgroup -S` / `adduser -S` 是 Alpine 語法，Debian 系用 `groupadd -r` / `useradd -r`。
- 用 Trivy 掃描：`trivy image loginapi:v2`，抓 OS 套件與 Python / Node 套件的 CVE。
- 不要 `ENV DATABASE_PASSWORD=...`：之後 `unset` 也沒用，`docker history` 看得到。
- 機密在 runtime 注入（`env_file`）；build 用的憑證用 `docker build --secret`。

---
### 6.5 [05-resources-and-logging.md](06-production/05-resources-and-logging.md)

- Container 預設沒有資源上限，memory leak 會觸發 host 的 OOM Killer。
- Limit 寫在 Compose `deploy.resources`（或 `docker run`），不能寫在 Dockerfile。
- **記憶體超過 → 被殺；CPU 超過 → 被節流**：
    - `memory: 512M`：碰到就 OOM kill，exit code `137`、`OOMKilled: true`；process 結束所以會觸發 restart policy。
    - `reservations.memory: 256M`：保底。
    - `cpus: '0.50'`：每 100ms 最多拿 50ms，死迴圈也只吃一半。
- Log：Docker 攔截 STDOUT / STDERR，寫到 `/var/lib/docker/containers/<id>/<id>-json.log`。
    - 預設會無限長大；用 `max-size: "10m"` + `max-file: "3"` 做 rotation（上限 30MB）。
- 多台機器時把 log driver 改成 `syslog` / `fluentd` / `gelf`，送到收集中心（ELK、Loki、Splunk）。
    - Loki + Promtail + Grafana：比 ELK 省記憶體，適合中小規模。
