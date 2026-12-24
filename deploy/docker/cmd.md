---
title: Docker 常用指令速查
aliases: [Docker command cheatsheet, docker 指令]
tags: [docker, docker-compose, cli, cheatsheet]
created: 2026-11-26
related: ["[[03-image-references]]", "[[01-images]]", "[[02-layers-and-caching]]", "[[04-distributing-images]]"]
updated: 2026-11-26
---
# Docker 常用指令速查

> 本篇整理本資料夾各筆記已出現的指令，沒有另外實測；每個指令的行為、輸出與查證狀態，以連到的原筆記為準。唯一不在原筆記裡的是 `docker compose config`（引自官方文件，未實測，查證日期 2026-11-26）。

例子沿用各筆記的名稱：image `my-agent`、container `my-container`、volume `agent_log`、network `agent-net`、Compose service `ai-agent`。

```mermaid
flowchart LR
    D["Dockerfile"] -->|"docker build -t my-agent:v1.0.2 ."| I["image<br>my-agent:v1.0.2"]
    I -->|"docker run -d --name my-container"| C["container<br>my-container"]
    C -->|"docker stop"| S["Exited"]
    S -->|"docker start"| C
    S -->|"docker rm"| X["刪除"]
    I -->|"docker push"| R["registry<br>Docker Hub / GHCR / ECR"]
    R -->|"docker pull"| I
```

- 左到右是一個服務從原始碼到跑起來的順序：`build` 產生 image，`run` 產生 container。
- `stop` 不會刪 container，`rm` 才會；image 要另外用 `rmi` 刪。

---
## 1. Image

```bash
# build：-t 要寫完整名稱（repository:tag），不是只寫 tag
docker build -t my-agent:v1.0.2 .
docker build -t my-agent:v1.0.2 -t my-agent:latest .   # 一次給兩個名字
docker build --file Dockerfile.dev -t my-agent:dev .    # Dockerfile 不叫 Dockerfile 時
docker build --progress=plain -t my-agent .             # 印出完整 build log，方便找錯
docker build --secret id=npm_token,env=NPM_TOKEN .      # 傳入憑證，不寫進 layer
docker build -q .                                       # 只印 image ID

# 列出、查看、刪除
docker images                       # 列出本機 image
docker images my-agent              # 只看某個 repository
docker images --digests             # 多一欄 DIGEST
docker history my-agent:v1.0.2      # 每一層 layer 的指令與大小
docker inspect --format '{{.Id}}' my-agent:v1.0.2   # 查 image ID
docker rmi my-agent:v1.0.2          # 刪 image（也可以用 image ID）

# 取名字、拉取
docker tag my-agent:latest jerrychang/my-agent:v1.0.0   # 多加一個名字，不會複製 image
docker pull python:3.11-slim
```

- `-t v1.0.1` 只寫 tag 的陷阱、tag / digest / image ID 的差別，見 [03-dockerfile/03-image-references.md](03-dockerfile/03-image-references.md)。
- `--file`、`--secret`、`--progress` 的細節，見 [02-cli/01-images.md](02-cli/01-images.md)。
- `docker history` 與 cache，見 [03-dockerfile/02-layers-and-caching.md](03-dockerfile/02-layers-and-caching.md)。

---
## 2. 發佈到 registry

```bash
docker login                                          # 預設登入 Docker Hub
docker build -t jerrychang/my-agent:v1.0.1 .          # 名稱前綴決定 push 到哪
docker push jerrychang/my-agent:v1.0.1
docker pull jerrychang/my-agent:v1.0.1

docker build -t ghcr.io/jerrychang/my-agent:v1.0.2 .  # 前綴是 ghcr.io → push 到 GHCR
```

- Tag 策略（SemVer / commit SHA / 環境）與各家 registry，見 [03-dockerfile/04-distributing-images.md](03-dockerfile/04-distributing-images.md)。

---
## 3. Container 生命週期

```bash
# 建立並啟動
docker run -d -p 8080:8000 --name my-container my-agent   # 背景跑，host 8080 → container 8000
docker run --rm my-agent python test.py                   # 覆蓋 CMD，跑完自動刪除
docker run -it ubuntu bash                                # 互動式 shell（-i 和 -t 都要）
docker run -d --restart unless-stopped nginx              # restart policy

# 停止、啟動、刪除
docker stop my-container
docker start my-container
docker restart my-container
docker rm my-container
docker stop my-container && docker rm my-container        # 先停再刪

# 進入執行中的 container
docker exec -it my-container bash     # image 沒有 bash 時改用 sh
docker exec -it my-container sh
```

- `-d`、`-p`、`-it`、`--rm` 與四種 restart policy 的對照，見 [02-cli/02-container-lifecycle.md](02-cli/02-container-lifecycle.md)。
- 在 image 名稱後面接指令會覆蓋 `CMD`，見 [03-dockerfile/01-instructions.md](03-dockerfile/01-instructions.md)。

---
## 4. 檢查 container

```bash
docker ps                   # 執行中的 container
docker ps -a                # 包含已停止的
docker logs -f my-container # 持續追 log
docker inspect my-container # 完整 JSON 設定
docker inspect --format='{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' my-container   # 只看 IP
docker top my-container     # container 裡的 process
docker exec -it my-container sh   # 進去後跑 printenv 看環境變數

docker ps --filter health=unhealthy --format "{{.Names}}"   # 找出 unhealthy 的 container
```

- 各指令的輸出節錄，見 [02-cli/03-container-inspection.md](02-cli/03-container-inspection.md)。
- Health 狀態與 unhealthy 之後會發生什麼，見 [05-compose/03-healthcheck.md](05-compose/03-healthcheck.md)。

---
## 5. Volume 與 bind mount

```bash
# volume CLI
docker volume create agent_log
docker volume ls
docker volume inspect agent_log
docker volume rm agent_log
docker volume prune           # 刪掉沒被任何 container 使用的 volume

# 掛 named volume（兩種寫法等價）
docker run -d -v agent_log:/app/logs my-agent
docker run -d --mount type=volume,source=agent_log,target=/app/logs my-agent

# bind mount：開發時熱重載，記得覆蓋 CMD 加 --reload
docker run -d --name dev-agent \
  --mount type=bind,source=$(pwd),target=/app \
  my-agent:latest \
  uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

- 要不要先 `create`、Compose 的專案前綴、named vs anonymous volume，見 [04-storage-and-networking/01-volumes.md](04-storage-and-networking/01-volumes.md)。
- `--mount` vs `-v`：bind mount 路徑不存在時，`-v` 會默默建立空資料夾，`--mount` 會報錯，見 [04-storage-and-networking/02-bind-mounts.md](04-storage-and-networking/02-bind-mounts.md)。

---
## 6. Network

```bash
docker network create agent-net
docker network ls
docker network inspect agent-net
docker network connect agent-net another-container
docker network disconnect agent-net another-container
docker network rm agent-net

docker run -d --name my-redis-cache-2 --network host redis:latest       # host 模式，沒有 port mapping
docker run -d --name my-crypto-vault --network none my-secure-app:latest # 完全不連網
```

- 只有 user-defined bridge 能用 container 名稱當 DNS，預設的 `bridge` 不行，見 [04-storage-and-networking/04-networking.md](04-storage-and-networking/04-networking.md)。

---
## 7. Docker Compose

```bash
docker compose up -d                    # 建 network / volume，依 depends_on 順序在背景啟動
docker compose up -d --build            # 強制重新 build image 再啟動
docker compose --env-file .env.prod up -d   # 改讀別的 env 檔
docker compose up -d --scale ai-agent=3 # 水平擴展（ports 不能寫死 host port）
docker compose ps
docker compose logs -f
docker compose config                   # 印出 ${VAR} 替換後的完整 YAML
docker compose down                     # 刪 container 和 network，保留 volume
docker compose down -v                  # 連 named volume 一起刪（資料庫資料也會消失）
```

> [!warning] `down -v` 會刪掉這個專案的所有 named volume
> 包括資料庫的 `db_data`，無法復原；只想刪一個時，用 `docker volume rm <專案名稱>_<volume 名稱>`。

- `up` 只有在 image 不存在時才自動 build，見 [05-compose/01-compose-file.md](05-compose/01-compose-file.md)。
- `.env` 怎麼被讀取、`${VAR}` 怎麼替換，見 [05-compose/02-env-and-depends-on.md](05-compose/02-env-and-depends-on.md)。
- `up -d` 背後的步驟、`down -v`、`--scale` 的 port 衝突，見 [05-compose/04-operations.md](05-compose/04-operations.md)。

---
## 8. 清理與安全

```bash
docker system prune        # 刪掉停止的 container、沒用的 network、dangling image、build cache
docker system prune -a     # 連沒被 container 使用的 image 也刪
docker builder prune       # 只清 BuildKit build cache

trivy image loginapi:v2    # 掃描 image 漏洞（Trivy，需另外安裝）
```

- `prune` 會不會清 BuildKit cache 還沒實測，見 [06-production/03-buildkit.md](06-production/03-buildkit.md)。
- Trivy 與 non-root `USER`，見 [06-production/04-security-hardening.md](06-production/04-security-hardening.md)。
