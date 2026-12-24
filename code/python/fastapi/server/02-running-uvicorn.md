---
title: Running Uvicorn
aliases: [uvicorn CLI, fastapi dev, fastapi run, uvicorn.run, --reload, --workers]
tags: [python, fastapi, uvicorn, deployment]
created: 2026-09-18
related: ["[[Uvicorn and ASGI]]", "[[Uvicorn Process and Event Loop Model]]", "[[Run and Debug]]"]
---

# Running Uvicorn

> 查證日期：2026-09-18（uvicorn 0.53.0、fastapi-cli 0.0.32；選項以 `uvicorn --help` 為準）

---
## TL;DR
- 啟動格式：`uvicorn <module>:<變數名>`，例如 `uvicorn app.main:app`。
- 開發：`--reload`（改檔自動重啟）。正式環境：`--workers N`（多個 process）。**兩者不能同時用**。
- `fastapi dev` / `fastapi run` 是 FastAPI CLI，底層就是 uvicorn，會自動找出 app。
- 在 Docker 內要 `--host 0.0.0.0`，否則外面連不進來。
- 放在 reverse proxy（Nginx、ALB）後面時，要注意 `--proxy-headers` 和 `--forwarded-allow-ips`。

---

## 1. 三種啟動方式

| 方式 | 指令 | 適用 |
|---|---|---|
| uvicorn CLI | `uvicorn app.main:app --reload` | 最通用，選項最完整 |
| FastAPI CLI | `fastapi dev` / `fastapi run` | 快速上手，自動偵測 app |
| 程式內呼叫 | `uvicorn.run(...)` | IDE 直接按 Run、自訂啟動流程 |

---
### 1.1 uvicorn CLI

```bash
uvicorn app.main:app
#       ^^^^^^^^ ^^^
#       module   variable holding the FastAPI instance
```

`app.main` 是 **module path**（`app/main.py`），不是檔案路徑。詳見 [run-and-debug.md](../debugging/run-and-debug.md) 的 `main:app` 一節。

---
### 1.2 FastAPI CLI

```bash
fastapi dev              # reload ON,  host 127.0.0.1 — development
fastapi run              # reload OFF, host 0.0.0.0   — production / container
fastapi run --workers 4
```

沒有指定路徑時，會依序嘗試 `main.py`、`app.py`、`api.py`、`app/main.py`、`app/app.py`、`app/api.py`，並在其中找名為 `app` 或 `api` 的 FastAPI 物件。

---
### 1.3 在程式裡啟動

```python
# app/main.py
import uvicorn
from fastapi import FastAPI

app = FastAPI()

if __name__ == "__main__":
    # Pass an import string (not the object) so --reload / workers can re-import it
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
```

> [!warning] 要傳字串，不要傳物件
> `uvicorn.run(app, reload=True)` 不會啟動 server，實測只印出這行就結束：
> ```
> WARNING:  You must pass the application as an import string to enable 'reload' or 'workers'.
> ```
> reload 和多 worker 都要在**新的 process** 裡重新 import app，只給物件的話，新 process 找不到它。

---

## 2. 開發 vs 正式環境

```mermaid
flowchart TB
    subgraph Dev["--reload（開發）"]
        R["reloader process<br/>（WatchFiles 監看檔案）"] -->|"改檔 → 砍掉重開"| S1["server process<br/>1 個 event loop"]
    end
    subgraph Prod["--workers 4（正式）"]
        P["parent process<br/>（管理、健康檢查）"] --> W1["worker 1"]
        P --> W2["worker 2"]
        P --> W3["worker 3"]
        P --> W4["worker 4"]
    end
```

- 兩種模式都有一個不跑 app 的管理 process，差別是它管 1 個還是 4 個 server process。
- `--reload` 只有 1 個 event loop；`--workers 4` 是 4 個獨立的 process。

| | `--reload` | `--workers N` |
|---|---|---|
| 目的 | 改檔自動重啟 | 用滿多核心 |
| process 數 | reloader + 1 個 server | parent + N 個 worker |
| event loop 數 | 1 | N |
| 需要套件 | `watchfiles`（`uvicorn[standard]` 內含） | 無 |

實測兩者一起用時：

```
WARNING:  "workers" flag is ignored when reloading is enabled.
```

→ **`--reload` 優先，`--workers` 被忽略**，只會有 1 個 server process。

---

## 3. 常用選項

### 3.1 基本

| 選項 | 預設 | 說明 |
|---|---|---|
| `--host` | `127.0.0.1` | 只接受本機連線；Docker / VM 內要改成 `0.0.0.0` |
| `--port` | `8000` | `0` 代表隨機選一個可用 port |
| `--reload` | 關 | 開發用 |
| `--reload-dir` | 目前目錄 | 指定要監看的目錄 |
| `--workers` | `$WEB_CONCURRENCY` 或 1 | worker process 數；不能和 `--reload` 同時用 |
| `--env-file` | — | 載入 `.env` |
| `--log-level` | `info` | `critical` / `error` / `warning` / `info` / `debug` / `trace` |
| `--no-access-log` | 開 | 關掉每個 request 一行的 access log |
| `--factory` | 關 | `APP` 是一個回傳 app 的 function（app factory 模式） |

> [!warning] `--host 127.0.0.1` 在 Docker 裡
> container 內的 `127.0.0.1` 只有 container 自己連得到。從 host 或其他 container 連進來會失敗，所以 container 內一定要 `--host 0.0.0.0`。`fastapi run` 的預設就是 `0.0.0.0`。

---
### 3.2 放在 reverse proxy 後面

```mermaid
flowchart LR
    C["Client<br/>https://example.com/api"] --> N["Nginx / ALB<br/>處理 HTTPS"]
    N -->|"http://app:8000<br/>X-Forwarded-For: 1.2.3.4<br/>X-Forwarded-Proto: https"| U["uvicorn"]
```

- HTTPS 在 Nginx / ALB 就結束，uvicorn 收到的是 HTTP。
- 真正的 client IP 和 scheme 只能從 `X-Forwarded-*` header 得知。

| 選項 | 說明 |
|---|---|
| `--proxy-headers`（預設開） | 讀取 `X-Forwarded-For` / `X-Forwarded-Proto`，讓 `request.client` 和 URL scheme 正確 |
| `--forwarded-allow-ips` | 信任哪些 proxy 的 header；預設只信任 `127.0.0.1,::1`。proxy 在別台機器時要設定它的 IP，否則 header 會被忽略 |
| `--root-path /api` | app 掛在某個子路徑下時設定，讓 `/docs` 等 URL 正確 |

> [!warning] 不要隨便設 `--forwarded-allow-ips '*'`
> 這樣任何人都能偽造 `X-Forwarded-For`，冒充別的 IP。只有在確定 uvicorn 只能被 proxy 連到時才這樣設。

---
### 3.3 穩定性與關機

| 選項 | 預設 | 說明 |
|---|---|---|
| `--timeout-keep-alive` | 5 秒 | keep-alive 連線閒置多久關閉；放在 load balancer 後面時，要比 LB 的 idle timeout **長** |
| `--timeout-graceful-shutdown` | 無上限 | 收到關機信號後，最多等進行中的 request 多久 |
| `--limit-concurrency` | 無 | 同時連線數超過就回 `503` |
| `--limit-max-requests` | 無 | 處理 N 個 request 後重啟 worker（緩解 memory leak） |
| `--limit-max-requests-jitter` | 0 | 讓各 worker 的重啟時間錯開，不會同時全部重啟 |

---

## 4. 部署方式

| 環境 | 建議 |
|---|---|
| 本機開發 | `fastapi dev` 或 `uvicorn app.main:app --reload` |
| 單台 VM | `uvicorn app.main:app --host 0.0.0.0 --workers N`，N 從 CPU 核心數開始調整 |
| Docker / Kubernetes | 每個 container **1 個 worker**：`fastapi run` 或 `uvicorn ... --host 0.0.0.0`，用 replica 數水平擴展 |
| gunicorn 管理 worker | `gunicorn -w 4 -k uvicorn_worker.UvicornWorker app.main:app` |

> [!note] `uvicorn.workers` 已 deprecated
> 舊寫法 `-k uvicorn.workers.UvicornWorker` 會發出 DeprecationWarning（uvicorn 0.53.0 原始碼中的訊息：*"The `uvicorn.workers` module is deprecated. Please use `uvicorn-worker` package instead."*）。改成 `pip install uvicorn-worker`，並使用 `uvicorn_worker.UvicornWorker`。
> 現在的 uvicorn 自己的 `--workers` 已經會監控並重啟 worker。實測對一個 worker `kill -9` 後，log 出現 `Child process [37094] died`，接著立刻 `Started server process [37103]`。所以多數情況下不需要 gunicorn。

```dockerfile
# Dockerfile: one worker per container
CMD ["fastapi", "run", "app/main.py", "--port", "8000"]
# or
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## Self-Test
1. `uvicorn app.main:app` 的 `app.main` 和 `app` 各代表什麼？
2. `--reload --workers 4` 會開幾個 server process？
3. 為什麼 `uvicorn.run(app, reload=True)` 不行，要傳字串？
4. 在 Docker 裡用預設的 `--host` 會發生什麼事？
5. uvicorn 在 Nginx 後面，`request.client.host` 永遠是 Nginx 的 IP，可能是什麼原因？
6. `fastapi dev` 和 `fastapi run` 差在哪？

<details>
<summary>答案</summary>

1. `app.main` 是 module path（`app/main.py`）；`app` 是該 module 裡保存 FastAPI 物件的變數名。
2. 1 個；`--workers` 會被忽略（有 warning）。
3. reload 和多 worker 都要在新 process 中重新 import app，物件無法傳過去，只能給 import 字串。
4. 預設是 `127.0.0.1`，只有 container 內部連得到，外部連不進來。
5. 沒有信任 Nginx 的 proxy header：`--forwarded-allow-ips` 沒有包含 Nginx 的 IP（或 `--proxy-headers` 被關掉）。
6. `dev`：開 reload、只聽 `127.0.0.1`。`run`：關 reload、聽 `0.0.0.0`，適合正式環境與 container。

</details>
