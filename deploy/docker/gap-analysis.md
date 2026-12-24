---
title: Docker 筆記缺口分析
aliases: [Docker gap analysis]
tags: [docker, gap-analysis]
created: 2026-08-12
related: ["[[cmd]]"]
---

# Docker 筆記缺口分析(Gap Analysis)

- **DOMAIN**: Docker 容器化技術(image / container / networking / volume / compose / multi-stage build / 生產環境部署與除錯)
- **GOAL**: 能獨立為 AsistAi(FastAPI + LangGraph + ChromaDB + PostgreSQL + Celery,uv 管理,Windows 開發 → Linux 部署)寫出可上線的 Dockerfile 與 docker-compose,並解釋每個取捨、逐步定位根因。
- **ACTIVE_DELIVERABLE**: 把 AsistAi 完整容器化的 production-ready docker-compose.yml + 各服務 Dockerfile,能一鍵起停、可在本機與部署環境重現。

> 2026-10-29：資料夾重構後，下文的檔案路徑已更新為新路徑（`01-fundamentals/` … `06-production/`）；「現況盤點」的深度評估仍是重構前的結果。

- **拆解軸**: 流程軸(依容器化實作步驟)—— 已與使用者確認。

---
## Step A — 現況盤點

見上一輪對話輸出的完整表格(25 個檔案逐一列出路徑/字數/概念/深度),此處不重複貼出。核心結論:

- 全庫僅 2 篇打到 **SOLID**:`03-dockerfile/01-instructions.md`、`04-storage-and-networking/04-networking.md`。
- 1 篇 **STUB**:`06-production/02-minimal-base-images.md`。
- 其餘 22 篇皆為 **SHALLOW**,且卡住的主因高度一致 —— **trade-off 與 failure mode 敘述其實不差,但可執行範例只存在截圖裡,正文沒有文字化的 Dockerfile/compose/CLI 片段**,不符合 `EVIDENCE_TYPE` 判準。
- `README.md` 的 26 個連結全數指向存在的檔案,無斷連結。

---
## Step B — 參照座標(Canonical 概念圖,流程軸)

獨立於現有筆記,列出要把 AsistAi 上線所需掌握的概念,依實作階段展開:

---
### 1. 撰寫各服務的 Dockerfile
- 1a. Base image 選型:slim vs alpine vs distroless 在 Python 專案上的體積/相容性/除錯取捨(尤其 alpine 的 musl libc 相容性問題)
- 1b. uv 在 Docker 內的安裝與相依性管理(`uv sync --frozen`、lockfile 一致性,對比 pip 流程的 cache 層差異)
- 1c. 針對 `pyproject.toml` + `uv.lock` 的 COPY 順序設計(cache-invalidation 排序)
- 1d. FastAPI(uvicorn/gunicorn+uvicorn workers)vs Celery worker 的 CMD/ENTRYPOINT 設計差異
- 1e. ChromaDB 容器化模式(client-server vs embedded 對容器化的影響)
- 1f. 單一 Dockerfile 用 `--target` 分流出多個服務 image,vs 每服務各自一份 Dockerfile

---
### 2. 優化 build(layer / cache / multi-stage)
- 2a. Multi-stage build 實際語法(`FROM ... AS builder`、`COPY --from=builder`)
- 2b. uv 專屬 build cache mount 策略
- 2c. 針對 uv lockfile 的 cache-invalidation 順序設計
- 2d. BuildKit `--mount=type=cache` 實際 RUN 語法
- 2e. `.dockerignore` 設計(排除 `.venv`/`__pycache__`/`.git`)
- 2f. CI 環境下的 build cache 策略(GitHub Actions cache export/import)

---
### 3. 服務間網路與資料持久化
- 3a. 4+ 服務(api/worker/db/vector-store/broker)network 拓樸設計
- 3b. PostgreSQL 資料持久化(named volume + `docker-entrypoint-initdb.d`)
- 3c. ChromaDB 持久化設計(persist directory 對應 volume)
- 3d. Celery broker(Redis/RabbitMQ)網路配置與角色
- 3e. Windows Docker Desktop / WSL2 下 volume 掛載行為差異(路徑轉換、效能)
- 3f. Bind mount 後檔案權限錯亂(UID/GID,尤其 Windows→Linux 部署)

---
### 4. Compose 編排(多服務)
- 4a. 涵蓋 4+ 服務、跨 Dockerfile build context 的完整 `docker-compose.yml`
- 4b. `depends_on: condition: service_healthy` 完整語法(Compose 3.8+)
- 4c. 非 web 服務(Celery worker)的健康檢查策略(如 `celery inspect ping`)
- 4d. `docker-compose.override.yml` 處理本機 vs 生產環境差異
- 4e. 多服務間 `.env` 共用與區分(不同服務不同連線字串)

---
### 5. 生產環境硬化
- 5a. 各服務 resource limits 實際 compose 語法(compose v2 vs Swarm `deploy:` 差異)
- 5b. non-root `USER` 搭配 uv venv 的權限實務坑
- 5c. Secrets 管理進階選項(`.env` vs docker secrets vs 外部 vault)
- 5d. 多服務 log 關聯(api log + worker log 用 request id 串連)
- 5e. Trivy 掃描實際指令與 CI 整合

---
### 6. 除錯與根因定位
- 6a. 系統化 debug 流程(logs → exec → inspect → network inspect 串成一套方法)
- 6b. 常見多服務失敗模式總表(DNS 解析失敗、DB not ready、volume 權限、port 衝突、cache 失效)
- 6c. `docker compose logs -f <service>` 篩選特定服務
- 6d. exec 進容器驗證服務間連通性(`curl`/`ping` + `docker network inspect`)

---
## Step C — 比對

| # | 概念 | 狀態 | 說明 |
|---|---|---|---|
| 1a | Base image 選型(含 alpine musl 坑) | COVERED_SHALLOW | `03-dockerfile/01-instructions.md`、`06-production/02-minimal-base-images.md` 提到體積與攻擊面,但沒有 musl libc 相容性這個實務坑 |
| 1b | uv 安裝與相依性管理 | **MISSING** | 全庫 0 字提到 uv |
| 1c | uv.lock 的 COPY 順序 | COVERED_SHALLOW | `03-dockerfile/01-instructions.md`/`03-dockerfile/02-layers-and-caching.md` 有 requirements.txt 版本的順序邏輯,可延伸但工具鏈不對應 |
| 1d | FastAPI vs Celery CMD 設計 | **MISSING** | CMD/ENTRYPOINT 筆記只示範 uvicorn,無 worker 情境 |
| 1e | ChromaDB 容器化模式 | **MISSING** | 全庫無 vector store 相關內容 |
| 1f | 多 target 單 Dockerfile | **MISSING** | multi-stage 筆記僅 builder+final 兩階段單服務情境 |
| 2a | Multi-stage 實際語法 | COVERED_SHALLOW | `06-production/01-multi-stage-builds.md` 有概念與體積計算,無文字化語法 |
| 2b | uv cache mount | **MISSING** | 依附於 1b |
| 2c | uv lockfile cache 順序 | COVERED_SHALLOW | 同 1c |
| 2d | BuildKit cache mount 語法 | COVERED_SHALLOW | `06-production/03-buildkit.md` 有概念+failure mode,無文字化 RUN 指令 |
| 2e | `.dockerignore` | **MISSING** | 全庫未提及 |
| 2f | CI build cache | **MISSING** | (P2) |
| 3a | 4+ 服務網路拓樸 | COVERED_SHALLOW | `04-storage-and-networking/04-networking.md` 講機制與 2 服務範例,無多服務+broker 拓樸 |
| 3b | Postgres initdb script | COVERED_SHALLOW | `04-storage-and-networking/01-volumes.md`/`05-compose/05-examples.md` 有 volume 與 Postgres 範例,無 initdb 腳本機制 |
| 3c | ChromaDB 持久化 | **MISSING** | 同 1e |
| 3d | Celery broker 網路配置 | **MISSING** | `05-compose/05-examples.md` 的 Redis 範例只是 ping test,無 broker 角色說明 |
| 3e | Windows/WSL2 volume 行為 | **MISSING** | 全庫 0 字提到 Windows/WSL2,但 CURRENT_CONTEXT 明確點名 |
| 3f | Bind mount 權限錯亂(UID/GID) | MENTIONED_ONLY | `04-storage-and-networking/02-bind-mounts.md` 提到保護 `.venv` 技巧,未討論 permission denied 本身與 Windows→Linux 的 UID 對應 |
| 4a | 完整多服務 compose 範例 | **MISSING** | 現有 compose 範例都是 2 服務教學案例 |
| 4b | healthcheck+depends_on 完整語法 | COVERED_SHALLOW | `05-compose/03-healthcheck.md`/`05-compose/02-env-and-depends-on.md` 有概念,無文字化 Compose 3.8+ 語法 |
| 4c | Worker 健康檢查策略 | **MISSING** | 現有 healthcheck 筆記全針對有 HTTP endpoint 的 Web Server |
| 4d | compose override | **MISSING** | 全庫未提及 |
| 4e | 多服務 `.env` 組織 | COVERED_SHALLOW | `05-compose/02-env-and-depends-on.md` 只講單一 .env 機制 |
| 5a | Resource limits 實際語法 | COVERED_SHALLOW | `06-production/05-resources-and-logging.md` 有概念+failure mode,無文字化語法,無 compose v2 vs Swarm 語法區分 |
| 5b | USER+uv venv 權限坑 | **MISSING** | 依附於 1b |
| 5c | Secrets 管理進階選項 | COVERED_SHALLOW | `06-production/04-security-hardening.md` 只到 `.env` + runtime injection |
| 5d | 多服務 log 關聯 | **MISSING** | 現有筆記只討論單容器 log |
| 5e | Trivy 指令文字化 | COVERED_SHALLOW | 概念有,指令文字沒有 |
| 6a | 系統化 debug 流程 | MENTIONED_ONLY | 相關指令散落 `02-cli/03-container-inspection.md`、`04-storage-and-networking/04-networking.md`,無彙整成流程 |
| 6b | 故障排除總表 | MENTIONED_ONLY | 各坑分散在 `05-compose/02-env-and-depends-on.md`/`04-storage-and-networking/04-networking.md`/`03-dockerfile/02-layers-and-caching.md`,未彙整 |
| 6c | `docker compose logs -f` | **MISSING** | 只有單容器版 `docker logs` |
| 6d | exec 驗證服務間連通性 | **MISSING** | 全庫未提及 |

---
## Step D — 優先次序與學習路徑

### P0(阻塞 ACTIVE_DELIVERABLE)
| 概念 | 前置條件 | 理由 |
|---|---|---|
| 1b uv 安裝與相依性管理 | 無 | 專案實際工具鏈是 uv,build 不出正確的 image 就沒有下一步 |
| 2e `.dockerignore` 設計 | 無 | 上線前必須處理,否則可能把 `.venv`/`.git`/憑證打進 image |
| 1d FastAPI vs Celery CMD 設計 | 1b | Celery worker 服務寫不出正確啟動指令就無法容器化 |
| 1e ChromaDB 容器化模式 | 無 | 四大服務之一,完全空白 |
| 3e Windows/WSL2 volume 行為差異 | 1b, 1d, 1e(需先有容器可觀察掛載行為) | CURRENT_CONTEXT 明確點名,本機開發階段就會踩到 |
| 3d Celery broker 網路配置 | 既有 `04-storage-and-networking/04-networking.md` + 1d | 沒有 broker 設定 Celery 無法運作 |
| 4c Worker 健康檢查策略 | 1d | 4 服務裡有非 web 服務,需要正確 healthcheck 才能一鍵起停可靠 |
| 4a 完整多服務 compose 範例 | 1b/1d/1e/3d/3e/4c 全部完成 | 這就是 deliverable 本身的骨架 |
| 6a 系統化 debug 流程 | 4a(需要先有可運行的多服務系統才能練習定位根因) | GOAL 明文要求「逐步定位根因」 |
| 6c/6d compose 版 log/exec/network inspect 指令 | 4a | 同上,是驗證整套系統的必備工具 |

---
### P1(三個月內需要)
| 概念 | 前置條件 | 理由 |
|---|---|---|
| 1a alpine musl 相容性坑 | 1b, 1d | 選 base image 時的延伸判斷,需先知道要裝什麼套件 |
| 3a 4 服務網路拓樸範例 | 3d + 既有 `04-storage-and-networking/04-networking.md` | 整合 broker 角色與既有網路知識 |
| 3b Postgres initdb script | 無 | 獨立補充,可平行進行 |
| 3f bind mount 權限坑(UID/GID) | 3e | 都是 volume/mount 議題,建立在 Windows/WSL2 差異之上 |
| 4b healthcheck+depends_on 完整語法 | 既有 `05-compose/03-healthcheck.md` + 4c | 補齊文字化語法 |
| 4d compose override | 4a | 4a 完成後才有基礎可疊加環境差異 |
| 2a/2d multi-stage/buildkit 文字化語法 | 無(可與 4a 平行) | 效率優化,非阻塞主線但影響開發體驗 |
| 5a resource limits 實際語法 | 4a | 生產硬化補強 |
| 5d 多服務 log 關聯 | 4a | 建立在完整系統之上 |
| 6b 故障排除總表彙整 | 3e, 3d, 4c 等已學過的坑 | 收斂各處已知坑,最後彙整成單一參照 |

---
### P2(值得知道)
1c/2b/2c(依附 1b 自然延伸)、1f、2f、4e、5b、5c、5e。

---
### 學習路徑(dependency 排序,涵蓋所有 P0 + P1)

1. `.dockerignore` 設計(2e)
2. uv 在 Docker 內的安裝模式(1b)
3. FastAPI vs Celery CMD 設計(1d)
4. ChromaDB 容器化模式(1e)
5. alpine musl 相容性坑(1a)
6. Windows/WSL2 volume 行為差異(3e)
7. Celery broker 網路配置(3d)
8. 4 服務網路拓樸範例(3a)
9. Postgres initdb script(3b)
10. bind mount 權限坑(3f)
11. worker 健康檢查策略(4c)
12. healthcheck+depends_on 完整語法(4b)
13. 完整多服務 compose 範例(4a)
14. compose override 處理環境差異(4d)
15. multi-stage/buildkit 文字化語法(2a, 2d)
16. resource limits 實際語法(5a)
17. 多服務 log 關聯(5d)
18. 系統化 debug 流程(6a)+ compose log/exec/network inspect 指令(6c, 6d)
19. 故障排除總表彙整(6b)
