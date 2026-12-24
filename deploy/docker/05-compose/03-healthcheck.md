---
title: Healthcheck
aliases: [healthcheck, service_healthy]
tags: [docker, healthcheck, docker-compose, self-healing]
created: 2026-08-04
related: ["[[02-env-and-depends-on]]", "[[04-operations]]"]
updated: 2026-10-29
---
# Healthcheck

## 1. 為什麼需要

Healthcheck 解決的問題：container 看起來還活著（Running），跟它實際上能不能正常工作（Ready），完全是兩回事。

**沒有 healthcheck**，Docker 評估 container 只有兩種狀態：
- 🟢 **Running**：只要 container 內的 1 號 process（PID 1，例如 `python main.py`）還在記憶體裡，Docker 就判定它是活的。
    - > 意思是：沒有 healthcheck 時，Docker 判斷 container 是死是活，只看「container 啟動時跑起來的那一個 process 還在不在」，不管它有沒有正常工作。

- 🔴 **Exited**：process 當掉或結束了。

---
**有 healthcheck**，多了第三個維度：

```text
[容器剛啟動] ➔ (starting) ➔ [檢查成功] ➔ (healthy)
                        ↳ [檢查連續失敗] ➔ (unhealthy)
```

- **`(starting)`**：container 剛開機，Docker 給它緩衝時間，此時不判定好壞。
- **`(healthy)`**：內部檢查指令成功回傳，服務正常運作。
- **`(unhealthy)`**：連續失敗次數達到上限（retries）。
    - 外部的 load balancer 或守護程式就知道，不能再把流量送給這個 container。

---
## 2. 底層邏輯（Dockerfile `HEALTHCHECK`）

> 本節引自官方文件，未實測，查證日期 2026-11-05。

```dockerfile
# 在 Dockerfile 裡定義底層健康檢查
HEALTHCHECK --interval=10s --timeout=3s \
  CMD curl -f http://localhost:8000/healthz || exit 1
```

> 意思是：每 10 秒從 container 裡面打自己的 `/healthz`，3 秒內回 2xx 就是 healthy，連續 3 次失敗就是 unhealthy。

---
### 2.1 逐段拆解

| 片段 | 意思 |
|---|---|
| `HEALTHCHECK` | Dockerfile 指令，替這個 image 定義健康檢查；用這個 image 跑的 container 都會自動執行 |
| `--interval=10s` | 每 10 秒檢查一次；container 啟動 10 秒後做第一次 |
| `--timeout=3s` | 單次檢查超過 3 秒沒結束，就算這次失敗 |
| `\` | 換行，下一行接著同一個指令 |
| `CMD` | 後面是檢查時要跑的指令；這裡的 `CMD` 屬於 `HEALTHCHECK`，不是 Dockerfile 那個啟動用的 `CMD` |
| `curl` | 在 container **裡面**發一個 HTTP request |
| `-f` | HTTP 回 4xx、5xx 時，`curl` 回傳非 0 的 exit code；不加的話，回 500 也算成功 |
| `http://localhost:8000/healthz` | `localhost` 是 container 自己，`8000` 是 uvicorn 聽的 port，`/healthz` 是約定俗成的健康檢查路徑 |
| `\|\| exit 1` | 前面失敗時，統一回傳 `1`（Docker 定義的「不健康」；推論：依 shell 的 `\|\|` 語意） |

沒寫出來的參數用預設值：
- `--retries=3`：連續失敗 3 次，才從 healthy 變成 unhealthy（見 <u>Section 3.3</u>）。
- `--start-period=0s`：沒有開機緩衝期；服務啟動慢時要加大，緩衝期內的失敗不計入次數（見 <u>Section 3.4</u>）。

---
### 2.2 每次檢查時 Docker 做什麼

每隔一個 `interval`（這裡是 10 秒），Docker 做三件事：
1. **建立獨立的微型 process**：Docker Daemon 穿透命名空間（namespace）的隔離牆，在 container 內部強行執行你寫的 `CMD`（這裡是 `curl -f ...`）。
2. **捕獲結束代碼（exit code）**：Docker 不看文字輸出，只看指令執行完的 exit code：
    - `0`：指令成功 → container **healthy**。
    - `1`：指令失敗 → container **unhealthy**。
    - `2`：保留值，不要使用（官方文件原文：reserved - don't use this exit code）。
3. **丟棄殘留物**：檢查完後，Docker 把剛才在 container 內暫時產生的 `curl` process 立刻清除，不留痕跡。

---
### 2.3 前提：image 要有 `curl`，app 要有 `/healthz`

兩個前提沒成立，container 會永遠是 unhealthy（推論，未實測）：

1. **Image 裡要有 `curl`**
    - `python:3.11-slim` 預設沒有 `curl`，指令會直接報 `curl: not found`。
    - 解法一：Dockerfile 加 `RUN apt-get update && apt-get install -y curl`。
    - 解法二：改用 Python 檢查，不需要 `curl`：

```dockerfile
HEALTHCHECK --interval=10s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/healthz')" || exit 1
```

2. **App 要真的有 `/healthz` 這個路徑**
    - 只有 `/` 的 `main.py`，打 `/healthz` 會回 404，加了 `-f` 就算失敗。
    - 最簡單的版本：

```python
@app.get("/healthz")
def healthz():
    return {"status": "ok"}
```

- 實際上 `/healthz` 應該順便檢查依賴是否就緒，見 <u>Section 4.1</u>。

---
## 3. 參數

數值用 <u>Section 4.2</u> `backend-api` 的設定：`interval: 10s`、`timeout: 3s`、`retries: 3`、`start_period: 45s`。

---
### 3.1 `interval: 10s`：檢查頻率

- Docker engine 背景有一個計時器，每隔 10 秒主動醒來一次，執行 `test` 定義的健檢指令（也就是去打 `http://localhost:8000/healthz`）。

---
### 3.2 `timeout: 3s`：每次等多久

- Docker 每 10 秒去打你的 API 時，如果 API 剛好卡住或反應很慢，Docker 不會無限期等下去。
- 只等 **3 秒**；3 秒過去 API 連半個字都沒回應，就判定「這一次的定期檢查失敗（timeout）」。

---
### 3.3 `retries: 3`：判定死亡的容忍度

- 網路偶爾會抖動，或 API 剛好在處理大檔案，導致某一兩次檢查失敗；Docker 不會失敗一次就判死。
- 只有**連續失敗 3 次**時，Docker 才把狀態從 `healthy` 改為 `unhealthy`。
- 以每次都卡到 timeout 為例，從第 1 次失敗的檢查開始算（推論，依官方文件「前一次檢查結束後，再等一個 `interval`」）：
    - 第 1 次：0–3 秒，timeout
    - 第 2 次：13–16 秒，timeout
    - 第 3 次：26–29 秒，timeout → `unhealthy`
    - 合計 3 × 3 + 2 × 10 = 29 秒；服務若剛好在兩次檢查之間卡住，最多再多等 10 秒才碰到第 1 次檢查。

---
### 3.4 `start_period: 45s`：開機寬限期

- FastAPI 或後端程式開機時，可能要連資料庫、讀環境變數、載入 AI 模型（Ollama / LangGraph 等），會花一點時間；開機前幾秒 API 沒辦法回應 `curl`。
- 一開機就每 10 秒檢查，container 可能還沒醒就被誤判。
- 這個設定代表：**container 開機的前 45 秒內，檢查失敗了都當沒看到**，給它充足的暖機時間。
- 寬限期內的兩個細節（引自官方文件，未實測，查證日期 2026-12-24）：
    - 檢查頻率看 `start_interval`（預設 5 秒，需要 Docker Engine 25.0 以上），不是 `interval`。
    - 只要有一次檢查成功，就算開機完成；之後的連續失敗會開始計入 `retries`，即使 45 秒還沒到。

---
## 4. 實戰：Web server

### 4.1 API 端：`/healthz` endpoint

```python
@app.get("/healthz")
def health_check():
    # 1. 檢查自己能不能連上 Redis
    if not check_redis_connection():
        raise HTTPException(status_code=500, detail="Redis 斷線了")

    # 2. 檢查大腦模型有沒有加載成功
    if not ai_model_is_loaded:
        raise HTTPException(status_code=500, detail="AI 模型尚未載入完畢")

    return {"status": "ok"}
```

- 不只回 200，而是真的檢查依賴（Redis）與模型是否就緒；任何一項失敗回 500，`curl -f` 就會失敗。

---
### 4.2 Server 的 Compose 設定

```yaml
# 示意，未實測；frontend-web 的 image 名稱與 port 3000 是自補的示意值
services:
  # ------------------------------------------------------------
  # Redis：Section 4.1 的 /healthz 會檢查它
  # ------------------------------------------------------------
  redis:
    image: redis:7
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]   # 回 PONG 就是 exit code 0
      interval: 10s
      timeout: 3s
      retries: 3

  # ------------------------------------------------------------
  # Backend API：Section 4.1 的 FastAPI，掛上健康檢查
  # ------------------------------------------------------------
  backend-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - REDIS_HOST=redis                  # 用 service name 連，不是 localhost
    depends_on:
      redis:
        condition: service_healthy        # Redis 健康了才啟動 API
    healthcheck:
      # 1. 執行的探針指令
      test: ["CMD-SHELL", "curl -f http://localhost:8000/healthz || exit 1"]
      # 2. 檢查頻率：每隔 10 秒檢查一次
      interval: 10s
      # 3. 超時判定：超過 3 秒沒回應，算該次失敗
      timeout: 3s
      # 4. 容錯上限：連續失敗 3 次，貼上 (unhealthy) 標籤
      retries: 3
      # 5. 開機寬限期：前 45 秒內的失敗不計入 retries
      start_period: 45s
      # 6. 如果想關閉它才用這行（預設是 false，這裡只是展示語法位置）
      # disable: false

  # ------------------------------------------------------------
  # Frontend：Section 4.3，等 backend-api healthy 才啟動
  # ------------------------------------------------------------
  frontend-web:
    image: my-app:latest
    ports:
      - "3000:3000"
    depends_on:
      backend-api:
        condition: service_healthy
```

---
### 4.3 Frontend 等 backend healthy 才啟動

- **前提**：`backend-api` 必須定義 healthcheck（例如 <u>Section 4.2</u> 的設定），否則沒有 healthy 狀態可等，Compose 會報錯（引自官方文件，未實測）。

```yaml
frontend-web:
  image: my-app:latest
  depends_on:
    backend-api:
      condition: service_healthy
```

<br/>

> **`condition` 一共有三個值**（引自官方文件，未實測，查證日期 2026-11-05）：
>
> | 值 | `frontend-web` 等到什麼時候才啟動 | 適用 |
> |---|---|---|
> | `service_started` | `backend-api` 的 container 開機（Running）就放行 | 預設值；`depends_on: - backend-api` 這種 list 寫法就是它 |
> | `service_healthy` | `backend-api` 的狀態變成 `(healthy)` | API、資料庫這種要暖機的服務 |
> | `service_completed_successfully` | `backend-api` 跑完並以 exit code `0` 結束 | 一次性任務，例如先跑 DB migration |
>
> - **等不到 healthy 時**：`backend-api` 變成 unhealthy，`docker compose up` 會失敗，`frontend-web` 不會被啟動。
> - **只管開機那一刻**：`frontend-web` 啟動之後，`backend-api` 就算變成 unhealthy，Compose 也不會因此停掉 `frontend-web`。

<br/>

> `service_healthy` 把「等 Running」升級成「等 healthcheck 通過」，補上 `depends_on` 只保證啟動順序的缺口。

`condition: service_healthy` 的用法見 [02-env-and-depends-on.md](02-env-and-depends-on.md) <u>Section 2.1</u>。

---
## 5. 變成 unhealthy 之後

> 「Docker 發現一個 container 連續 5 次都 unhealthy 了，它會自動幫我重啟嗎？」
>
> **預設完全不會。** Docker 發現 container 不健康時，唯一的動作是把標籤從 `(healthy)` 改成 `(unhealthy)`，然後在原地看著它。

要做到自我修復（self-healing），需要外部的角色來處理 unhealthy。

---
### 5.1 單機環境：`restart: always` 救不了 unhealthy

> 本節引自官方文件，未實測，查證日期 2026-11-05。

Restart policy 只看「process 有沒有結束」，不看 health 狀態：

| 情況 | PID 1 還在嗎 | `restart: always` 會做什麼 |
|---|---|---|
| uvicorn crash，process 結束 | ❌ | 重啟**同一個** container |
| `/healthz` 連續 3 次失敗，變成 `(unhealthy)` | ✅ | **什麼都不做**，container 繼續以 unhealthy 狀態跑著 |

- **Healthcheck 只改狀態**：變成 unhealthy 時，Docker 只把狀態改掉，並發出一個 `health_status` event，不會送任何 signal，也不會重啟。
- **Restart policy 只在 container 結束時觸發**：官方文件寫的是 "start automatically when they exit, or when Docker restarts"；Compose 的 `restart` 也定義成 "applies on container termination"。
- **重啟的是同一個 container**，不是從 image 開新的；container ID 和可寫層都還在（推論：依官方用語 "restart the container"）。
- **重啟前會等**：從 100 ms 開始倍增（200、400、800 ms…），最多等 1 分鐘，避免一直重啟塞爆 server。
- **前 10 秒不算**：container 要先成功跑滿 10 秒，restart policy 才生效，避免一開機就掛的 container 無限重啟。

> 單機只靠 Docker 本身，unhealthy 的 container 會一直掛著；healthcheck 負責「發現問題」，但沒有人負責「處理問題」。

單機要自動處理 unhealthy，需要外部工具（第三方做法，非官方文件，未實測）：
- watchdog script：`docker ps --filter health=unhealthy --format "{{.Names}}" | xargs -r docker restart`
- 第三方 container，例如 `willfarrell/autoheal`
- 或改用 Swarm / Kubernetes（<u>Section 5.2</u>）

來源：
- [Dockerfile reference: HEALTHCHECK](https://docs.docker.com/reference/dockerfile/#healthcheck)
- [Start containers automatically](https://docs.docker.com/engine/containers/start-containers-automatically/)
- [docker container run reference](https://docs.docker.com/reference/cli/docker/container/run/)（restart 的等待時間）
- [Compose file reference: services](https://docs.docker.com/reference/compose-file/services/)（`restart`）
- 社群討論：[Docker forum: Unhealthy container does not restart](https://forums.docker.com/t/unhealthy-container-does-not-restart/105822)、[docker/compose#4826](https://www.github.com/docker/compose/issues/4826)

---
### 5.2 雲端集群：Kubernetes / Swarm + load balancer

在集群中，load balancer 發現某個 container 被標記為 `unhealthy`，會立刻停止把流量導向它，並在別台乾淨的伺服器上啟動一台全新、健康的 container 無縫接手。

三步流程：
1. **立刻隔離（停損）**
    - 外面的 load balancer（LB）透過集群大腦（Kubernetes）得知某個 Python container 被標記為 `unhealthy`。
    - LB 立刻下令：之後所有使用者的 HTTP request，一律不准分發給這台壞掉的 container。
    - 好處：container 雖然還沒重啟，但新進來的流量被自動導向其他健康的 container，使用者不會感覺到系統出錯。
2. **隔壁複製（暗中偷換）**
    - 集群的 controller 不會在原地跟壞掉的 container 糾纏。
    - 它在另一台乾淨、有空閒算力的伺服器上，直接啟動（spawn）一台全新的 `loginapi` container。
3. **切換流量與收屍**
    - 新 container 開機完成、通過第一次 `HEALTHCHECK`（變成 `healthy`）之後，LB 把流量導向這台新 container。
    - 原本卡死、被標記為 `unhealthy` 的舊 container，這時才被刪除、清空記憶體。
