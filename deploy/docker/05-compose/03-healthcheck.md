---
tags: [docker, healthcheck, docker-compose, self-healing]
created: 2026-08-04
updated: 2026-10-29
---
# Healthcheck

---
## 1. 為什麼需要

Healthcheck 解決的問題：container 看起來還活著（Running），跟它實際上能不能正常工作（Ready），完全是兩回事。

**沒有 healthcheck**，Docker 評估 container 只有兩種狀態：
- 🟢 **Running**：只要 container 內的 1 號 process（PID 1，例如 `python main.py`）還在記憶體裡，Docker 就判定它是活的。
- 🔴 **Exited**：process 當掉或結束了。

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

```dockerfile
# 在 Dockerfile 裡定義底層健康檢查
HEALTHCHECK --interval=30s --timeout=3s \
  CMD curl -f http://localhost:8000/healthz || exit 1
```

每隔一個 `interval`（這裡是 30 秒），Docker 做三件事：
1. **建立獨立的微型 process**：Docker Daemon 穿透命名空間（namespace）的隔離牆，在 container 內部強行執行你寫的 `CMD`（這裡是 `curl -f ...`）。
2. **捕獲結束代碼（exit code）**：Docker 不看文字輸出，只看指令執行完的 exit code：
    - `0`：指令成功 → container **healthy**。
    - `1`：指令失敗 → container **unhealthy**。
    - `2`：保留值，通常代表程式仍在初始化，不要急著判定。
3. **丟棄殘留物**：檢查完後，Docker 把剛才在 container 內暫時產生的 `curl` process 立刻清除，不留痕跡。

> `curl -f` 遇到 HTTP 錯誤會回傳非 0，`|| exit 1` 把任何失敗統一成 exit code `1`（推論：依 shell 的 `||` 語意）。

---
## 3. 參數

### 3.1 `interval: 30s`：檢查頻率

- Docker engine 背景有一個計時器，每隔 30 秒主動醒來一次，執行上面定義的 `test` 健檢指令（也就是去打 `http://localhost:8000/health`）。

---
### 3.2 `timeout: 10s`：每次等多久

- Docker 每 30 秒去打你的 API 時，如果 API 剛好卡住或反應很慢，Docker 不會無限期等下去。
- 只等 **10 秒**；10 秒過去 API 連半個字都沒回應，就判定「這一次的定期檢查失敗（timeout）」。

---
### 3.3 `retries: 3`：判定死亡的容忍度

- 網路偶爾會抖動，或 API 剛好在處理大檔案，導致某一兩次檢查失敗；Docker 不會失敗一次就判死。
- 只有**連續失敗 3 次**（大概卡了一分多鐘都沒救）時，Docker 才把狀態從 `healthy` 改為 `unhealthy`。

---
### 3.4 `start_period: 40s`：開機寬限期

- FastAPI 或後端程式開機時，可能要連資料庫、讀環境變數、載入 AI 模型（Ollama / LangGraph 等），會花一點時間；開機前幾秒 API 沒辦法回應 `curl`。
- 一開機就每 30 秒檢查，container 可能還沒醒就被誤判。
- 這個設定代表：**container 開機的前 40 秒內，檢查失敗了都當沒看到**，給它充足的暖機時間。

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
    # ------------------------------------------------------------
    # 終極完全體健康檢查配置
    # ------------------------------------------------------------
    healthcheck:
      # 1. 執行的探針指令
      test: ["CMD-SHELL", "curl -f http://localhost:8000/healthz || exit 1"]

      # 2. 檢查頻率：每隔 10 秒檢查一次
      interval: 10s

      # 3. 超時判定：如果這條指令執行超過 3 秒沒回應，直接算該次失敗
      timeout: 3s

      # 4. 容錯上限：連續失敗 3 次，正式貼上 (unhealthy) 標籤
      retries: 3

      # 5. 開機寬限期：前 45 秒內不管失敗幾次，都原諒它（不計入 retries）
      start_period: 45s

      # 6. 如果想關閉它才用這行（預設是 false，這裡只是展示語法位置）
      # disable: false
```

---
### 4.3 Frontend 等 backend healthy 才啟動

```yaml
frontend-web:
  image: my-app:latest
  depends_on:
    backend-api:
      condition: service_healthy
```

`condition: service_healthy` 的用法見 [02-env-and-depends-on.md](02-env-and-depends-on.md) <u>Section 2.1</u>。

---
## 5. 變成 unhealthy 之後

> 「Docker 發現一個 container 連續 5 次都 unhealthy 了，它會自動幫我重啟嗎？」
>
> **預設完全不會。** Docker 發現 container 不健康時，唯一的動作是把標籤從 `(healthy)` 改成 `(unhealthy)`，然後在原地看著它。

要做到自我修復（self-healing），需要外部的角色來處理 unhealthy。

---
### 5.1 單機環境：配合 `restart: always`（原筆記說法）

原筆記的描述：
1. **判刑**：container 背景連續 3 次定期健檢失敗，Docker engine 把狀態從 `healthy` 改為 `unhealthy`。
2. **掐死（Kill）**：狀態變成 `unhealthy` 後，Docker engine 發現 `docker-compose.yml` 寫了 `restart: always`，判定這台機器已無可救藥，向 container 內的 Uvicorn 送出 Linux 訊號 `SIGKILL`，強行終止卡死的 process。
3. **復活（Recreate）**：Docker 用原本的 image 在記憶體重新開一塊乾淨的空間，立刻執行 `uvicorn main:app` 重新開機。

**弱點**：從 Docker 強行掐死 container 到重新開機成功的 3–5 秒「真空期」，剛好送出登入請求的使用者會看到 `502 Bad Gateway` 或連線失敗，造成短暫的服務中斷。

> [!warning] 這個說法和上面「預設完全不會重啟」矛盾
> 查證（2026-10-29，社群來源，非官方文件，未實測）：restart policy 只在 **process 退出**時觸發；healthcheck 只改 `State.Health`，unhealthy 本身**不會**觸發 `restart: always`。單機要自動重啟 unhealthy container，需要外部工具：
> - watchdog script：`docker ps --filter health=unhealthy --format "{{.Names}}" | xargs -r docker restart`
> - 第三方 container，例如 `willfarrell/autoheal`
> - 或改用 Swarm / Kubernetes（<u>Section 5.2</u>）
>
> 來源：[Docker forum: Unhealthy container does not restart](https://forums.docker.com/t/unhealthy-container-does-not-restart/105822)、[docker/compose#4826](https://www.github.com/docker/compose/issues/4826)、[virtualizationhowto: I thought Docker would restart unhealthy containers](https://www.virtualizationhowto.com/2026/06/i-thought-docker-would-restart-unhealthy-containers-i-was-missing-one-tool/)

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
