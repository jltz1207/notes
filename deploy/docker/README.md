# Docker 筆記：索引

從一份 `docker.md` export 拆出來，2026-10-29 依學習順序重新編號：folder 前綴 `01`–`06` 就是建議的閱讀順序。原本只在截圖裡的 code、指令、表格都已轉成文字；剩下的架構示意圖存成圖片檔，放在各 folder 的 `images/`。

- [gap-analysis.md](gap-analysis.md)：以 AsistAi 容器化為目標的缺口分析與後續學習路徑
- [cheatsheet.md](cheatsheet.md)：每篇筆記的重點速記，依資料夾順序排列，用來快速回想
- [cmd.md](cmd.md)：常用指令速查（image、registry、container、檢查、volume、network、Compose、清理），每組附原筆記連結

---
## 學習路線（Roadmap）

**Phase 1：核心基礎**

寫 Dockerfile 之前，先會跟 Docker 生態互動、跑現成的軟體。
- **1.1 Container vs 虛擬化**：container 是什麼（OS 層級的 process 隔離）、和 VM 的差別、Docker Engine 架構（Client、Daemon、Registry）
    - 本資料夾對應：`01-fundamentals/`
- **1.2 基本 CLI**：image 管理（`pull`、`images`、`rmi`）、container 生命週期（`run`、`stop`、`start`、`rm`）、檢查（`ps`、`logs`、`inspect`、`top`）
- **1.3 互動式執行**：`-d` 背景 vs 前台、`docker exec -it` 進入執行中的 container、port mapping（`-p host_port:container_port`）
    - 本資料夾對應：`02-cli/`

**Phase 2：自訂 image（Dockerfile）**

把自己的應用程式（例如 Python LangGraph agent）容器化。
- **2.1 Dockerfile 指令**：`FROM`、`WORKDIR`、`COPY` vs `ADD`、`RUN`、`EXPOSE`、`CMD` vs `ENTRYPOINT`（以及何時混用）
- **2.2 Image layer**：build cache 怎麼運作、排序 Dockerfile 以命中 cache（先 `COPY requirements.txt` 再複製其他 code）、檢查 image 歷史
- **2.3 發佈 image**：tag 策略（`repository:tag`）、Docker Hub 或私有 registry（AWS ECR、GitHub Packages）、push 與 pull
    - 本資料夾對應：`03-dockerfile/`

**Phase 3：資料持久化與網路**

Container 本質上是短暫的，container 死掉，裡面的資料也一起消失。
- **3.1 持久化策略**：volume（Docker 管理，適合 production 資料庫）、bind mount（直接對應 host 資料夾，適合本地開發 hot-reload）、`docker volume create` / `ls`
- **3.2 Container 網路**：預設 driver（Bridge、Host、None）、user-defined bridge、container DNS（用 container 名稱而非 IP 連資料庫）
    - 本資料夾對應：`04-storage-and-networking/`

**Phase 4：多 container 編排（Docker Compose）**

真實的應用很少只有一個 container，通常是 API + 資料庫 + cache 一起跑。
- **4.1 Compose 檔案**：service、build context、image；在一個檔案裡設定 port、volume、network
- **4.2 環境與依賴**：用 `.env` 管理機密與設定、用 `depends_on` 控制啟動順序
- **4.3 Compose 操作**：`docker compose up -d`、`docker compose down -v`、本地水平擴展（`--scale`）
    - 本資料夾對應：`05-compose/`

**Phase 5：進階與 production 最佳化**

從「本機能跑」到「在雲端安全、有效率地跑」。
- **5.1 進階 build**：multi-stage build、精簡 base image（`python:3.11-slim`、Alpine）、BuildKit
- **5.2 安全性硬化**：non-root `USER`、image 漏洞掃描（Trivy）、不把 API key 寫進 image layer
- **5.3 資源管理與可觀測性**：CPU / RAM 上限、log 設定與外送到收集中心、`HEALTHCHECK` 自我修復
    - 本資料夾對應：`06-production/`（healthcheck 在 `05-compose/03-healthcheck.md`）

**Phase 6：企業生態（尚未撰寫）**

- **6.1 CI/CD pipeline**：用 GitHub Actions 或 GitLab CI 自動 build、測試、推上 registry
- **6.2 Serverless 與託管 container**：LangGraph Cloud、AWS Fargate、Google Cloud Run 如何在背後替你處理 Docker
- **6.3 走向編排擴展**：Compose 不夠用時，Kubernetes（K8s）的基本概念（Pod、Deployment、Service）

---
## 01-fundamentals：基礎概念

- [01-fundamentals/01-what-is-docker.md](01-fundamentals/01-what-is-docker.md)：Docker 是什麼、虛擬化、VM vs container、共用 kernel、Mac/Windows 怎麼跑 Linux container、one container = one service
- [01-fundamentals/02-engine-architecture.md](01-fundamentals/02-engine-architecture.md)：Client / Daemon / Registry、UNIX domain socket、`docker run ubuntu` 的四個步驟
- [01-fundamentals/03-components-and-workflow.md](01-fundamentals/03-components-and-workflow.md)：Dockerfile / Image / Container / Repository、build → run 流程、Python 為什麼還要 `docker build`（編譯式 vs 直譯式）

---
## 02-cli：基本指令

- [02-cli/01-images.md](02-cli/01-images.md)：`docker build`（含 `--file`、`--secret`、`--progress`）、改 code 後重新 build、`pull` / `images` / `rmi`
- [02-cli/02-container-lifecycle.md](02-cli/02-container-lifecycle.md)：`docker run`（`--rm`、`-d`、`-p`、`-it`、`--restart`）、`docker exec`（bash vs sh）、start / stop / restart / rm
- [02-cli/03-container-inspection.md](02-cli/03-container-inspection.md)：`ps`、`logs -f`、`inspect`（含輸出節錄與 `--format`）、`top`、`printenv`

---
## 03-dockerfile：撰寫與發佈 image

- [03-dockerfile/01-instructions.md](03-dockerfile/01-instructions.md)：`FROM`、`WORKDIR`（絕對 vs 相對路徑）、`COPY` vs `ADD`、`RUN`、`EXPOSE`、`CMD` vs `ENTRYPOINT`、完整範例
- [03-dockerfile/02-layers-and-caching.md](03-dockerfile/02-layers-and-caching.md)：layer stack、second build、cache 判斷規則、cache break 排序、`docker history`
- [03-dockerfile/03-image-references.md](03-dockerfile/03-image-references.md)：完整名稱結構與預設值、`latest`、name:tag vs digest vs image ID、`docker tag` 與 push 目的地、用 digest 固定 base image、dangling image
- [03-dockerfile/04-distributing-images.md](03-dockerfile/04-distributing-images.md)：tag 策略（SemVer / commit SHA / 環境）、Docker Hub / ECR / GHCR、push & pull

---
## 04-storage-and-networking：資料與網路

- [04-storage-and-networking/01-volumes.md](04-storage-and-networking/01-volumes.md)：volume 是什麼、Windows 上存在哪、要不要先 create、`docker volume` CLI、Compose 的兩個 `volumes:` 與專案前綴、named vs anonymous volume、non-root user 與 volume 擁有者
- [04-storage-and-networking/02-bind-mounts.md](04-storage-and-networking/02-bind-mounts.md)：bind mount 熱重載、雙向同步與覆蓋、`.venv` 被覆蓋的陷阱、依賴更新後 `.venv` 仍是舊的（`-V`）、巢狀 mount、`--mount` vs `-v`
- [04-storage-and-networking/03-what-to-store.md](04-storage-and-networking/03-what-to-store.md)：code 不該放進 volume（改了 code 卻沒生效的例子）、該放進 volume 的四種資料
- [04-storage-and-networking/04-networking.md](04-storage-and-networking/04-networking.md)：default / user-defined bridge、container 名稱當 DNS、`docker network` CLI、Host 模式與 port 衝突、None 模式

---
## 05-compose：多 container 編排

- [05-compose/01-compose-file.md](05-compose/01-compose-file.md)：為什麼要 Compose、`services` / `volumes` / `networks`、AI agent + Postgres 完整例子、top-level 宣告規則、常用 CLI
- [05-compose/02-env-and-depends-on.md](05-compose/02-env-and-depends-on.md)：`.env` 與 `${VAR}`、`--env-file`、`env_file` vs `environment:` vs `${VAR}`、host 與 container 各一份 env 檔、`depends_on` 的限制、retry loop vs `condition: service_healthy`
- [05-compose/03-healthcheck.md](05-compose/03-healthcheck.md)：`HEALTHCHECK` 狀態與 exit code、`interval` / `timeout` / `retries` / `start_period`、`/healthz`、unhealthy 之後（含 restart policy 的查證）
- [05-compose/04-operations.md](05-compose/04-operations.md)：`up -d` 背後的步驟、`down -v`、`--scale` 與 port 衝突
- [05-compose/05-examples.md](05-compose/05-examples.md)：langchain-academy（Redis + Postgres + LangGraph API）、PostgreSQL 範例、環境變數怎麼生效與檢查

---
## 06-production：production 最佳化

- [06-production/01-multi-stage-builds.md](06-production/01-multi-stage-builds.md)：編譯工具留在 image 的問題、builder / final stage、`pip wheel`、whiteout 為什麼刪不掉 layer
- [06-production/02-minimal-base-images.md](06-production/02-minimal-base-images.md)：standard vs slim vs Alpine、最小化攻擊面
- [06-production/03-buildkit.md](06-production/03-buildkit.md)：DAG 平行 build、`--mount=type=cache`、cache 的持久性
- [06-production/04-security-hardening.md](06-production/04-security-hardening.md)：non-root `USER`、Trivy 掃描、機密在 runtime 注入
- [06-production/05-resources-and-logging.md](06-production/05-resources-and-logging.md)：CPU / RAM limit 與 reservation、json-file log 與 rotation、log driver 與 Loki + Promtail + Grafana
