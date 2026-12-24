---
title: 資源限制與 Log 管理
aliases: [memory limit, CPU limit, log rotation, restart policy]
tags: [docker, resource-limits, logging, observability, loki]
created: 2026-08-04
related: ["[[03-healthcheck]]", "[[03-container-inspection]]", "[[04-security-hardening]]"]
updated: 2026-10-29
---
# 資源限制與 Log 管理

Docker 在維運（Ops）上的三個穩定性支柱：
1. **資源防禦**：本篇 <u>Section 1</u>
2. **Log 追蹤**：本篇 <u>Section 2</u>、<u>Section 3</u>
3. **自我修復**：見 [../05-compose/03-healthcheck.md](../05-compose/03-healthcheck.md)

> 在 production（尤其是 7x24 的 API 或大型系統），沒做好這三點，一個小小的 memory leak 或無窮迴圈，就能拖垮整台實體伺服器。

---
## 1. CPU 與 RAM 上限

### 1.1 預設的危險

Docker container 預設**沒有上限**，可以吃光 host 100% 的 CPU 和所有記憶體。

- Python code 或 AI agent 發生 memory leak 時，container 的 RAM 用量會像滾雪球一樣放大。
- 吸乾整台伺服器的記憶體後，Linux kernel 被迫啟動 **OOM Killer**（Out Of Memory killer），為了保命而**隨機殺掉主機上的重要 process**，整台伺服器瞬間死機。

---
### 1.2 怎麼設定

Resource limit **必須**設定在 `docker-compose.yml`（或 container 啟動時），**不能**寫在 Dockerfile 裡。

```yaml
services:
  loginapi:
    image: loginapi:v2
    # 👇 加上資源防線 👇
    deploy:
      resources:
        limits:
          cpus: '0.50'     # 🔴 限制該容器最高只能榨取 0.5 顆 CPU 核心（50%）
          memory: 512M     # 🔴 限制該容器最高只能吃 512 MB 的記憶體
        reservations:
          memory: 256M     # 🚀 預留基礎記憶體，保證開機時一定有 256 MB 可用
```

> **效果**：memory leak 導致記憶體衝破 512MB 時，Docker 只把這個越界的 container 單獨殺掉（OOM Killed）並重啟，不會波及隔壁的 Postgres 或其他系統服務。

---
### 1.3 三個參數的實際行為

**① `memory: 512M`：硬上限（hard limit）**
- **底層行為**：Python 程式跑 LangGraph agent 或迴圈，記憶體一路漲到 511MB、511.9MB…一碰到 512M 的那一刻，Linux cgroup 就精準地把這個 container 殺掉。
- **log 特徵**：用 `docker inspect` 檢查死因，會看到 exit code `137`，狀態裡明確寫著 `OOMKilled: true`（見 [../02-cli/03-container-inspection.md](../02-cli/03-container-inspection.md) <u>Section 2</u>）。
- **保護效益**：它在自己的上限內被處決，**不會拉隔壁的 Postgres 或實體主機一起陪葬**。
    - 再配合 `restart: always`，Docker 會在 1 秒內重新開一台全新、記憶體歸零的 `loginapi`。
    - OOM kill 是 process 退出，所以會觸發 restart policy；這和 unhealthy 不同（推論，依 [../05-compose/03-healthcheck.md](../05-compose/03-healthcheck.md) <u>Section 5.1</u> 的查證）。

**② `reservations.memory: 256M`：保底（soft limit / reservation）**
- **底層行為**：告訴 host「不論伺服器記憶體多緊繃，都必須替我留著 256MB，不准分給別人」。
- **調度效益**：host 記憶體充足時，這個參數沒什麼存在感；host 同時跑了很多 container、記憶體快不夠時，Docker engine 會優先壓縮那些「沒有寫 reservation」的 container，確保 `loginapi` 至少有 256MB 穩定運作。

**③ `cpus: '0.50'`：時間片切割**
- **底層行為**：跟記憶體的「直接殺死」完全不同，**CPU 超過限制絕對不會被殺死**。
    - Linux kernel 用 CFS（Completely Fair Scheduler）排程。
    - 假設伺服器有 1 核 CPU，`0.50` 代表每 100 毫秒的週期裡，這個 container 最多只能拿到 50 毫秒的 CPU 執行時間。
- **實際效果（throttling，節流）**：程式不小心寫出死迴圈（例如 `while True: pass`）時：
    - 預設情況下，host CPU 會飆到 100%，整台伺服器卡死。
    - 限制了 `0.50` 之後，這個 container 頂多吃掉一半；另外 50% 的 CPU 依然讓作業系統流暢運作，你還能登入伺服器打 `docker compose stop` 解決。

> 記憶體超過 → 被殺；CPU 超過 → 被節流。

---
## 2. Log 設定：別讓 log 塞爆硬碟

### 2.1 Docker 怎麼自動存 log

從 container 啟動開始，Docker engine 就在 host 底層打開一個隱藏的檔案，把 container 內發生的事都記錄進去。
- 不需要在 Python 裡寫 `open("log.txt")`，也不需要設定 log 路徑；Docker 自動攔截所有輸出。

**攔截的管道**：
- **`STDOUT`（標準輸出）**：例如 Python 的 `print()`，或 Uvicorn 啟動時印出的 `INFO: Started server process`。
- **`STDERR`（標準錯誤）**：例如程式出錯時的 traceback 或崩潰訊息。

這些文字一出現在 container 的虛擬終端上，Docker 就把它抓過來、貼上時間戳記、包成一個 JSON 物件，追加寫入 host 的實體檔案。

**存放位置**：藏在 Docker 的 Linux 底層儲存空間：

```text
/var/lib/docker/containers/<完整容器ID>/<完整容器ID>-json.log
```

檔案內容：

```json
{
    "log": "INFO:     Uvicorn running on http://0.0.0.0:8000\n",
    "stream": "stdout",
    "time": "2026-06-05T09:00:00.123456Z",
}
{
    "log": "ERROR:    Exception in ASGI application\n",
    "stream": "stderr",
    "time": "2026-06-05T09:01:15.654321Z",
}
```

> 在 terminal 輸入 `docker logs loginapi-server-v2` 時，Docker 根本沒有進 container，只是去讀這份留在 host 硬碟上的 `-json.log`，排版後給你看。

---
### 2.2 隱形坑：JSON-file 會無限長大

預設情況下，container 裡 `print()` 或寫出的 log，Docker 都以 JSON 格式存在 host 硬碟（即 <u>Section 2.1</u> 的檔案）。

- API 流量大時，幾個月後這個 JSON 檔會悄悄膨脹到 **50GB、100GB**。
- 直到某天系統因為「硬碟空間歸零」而全面崩潰。

---
### 2.3 做法 A：限制本地 log 大小（log rotation）

在 Compose 設定 `logging` driver，限制單一檔案大小與檔案數上限：

```yaml
logging:
  driver: "json-file"
  options:
    max-size: "10m"   # 滾動更新：每個 Log 檔案最大 10MB
    max-file: "3"     # 最多保留 3 個歷史檔案，舊的自動清除
```

> 加上之後 Docker 照樣記錄 log，但這個 container 最多只會吃掉 host 硬碟 **30MB**（10MB × 3）。

---
### 2.4 為什麼會有不只一個 log 檔

`container_id-json.log` 剛好長到 `10m`（10 MB）上限的那一刻，Docker 會：
1. **重新命名舊檔**：把滿了的 10MB 舊檔改名為 `container_id-json.log.1`。
2. **建立新檔**：在原地重新建立一個 0 byte 的 `container_id-json.log`，讓程式繼續寫入新 log。

設定了 `max-file: "3"`，host 資料夾裡最多同時只有 3 個檔案：
1. `container_id-json.log`：最新、正在長大中，目前 0–10MB
2. `container_id-json.log.1`：次新，剛滿 10MB 的歷史紀錄
3. `container_id-json.log.2`：最老，快要被刪除的 10MB 歷史紀錄

**為什麼不直接寫在同一個檔案**：
- **記憶體會被耗盡**：下 `docker logs --tail 100` 想看最後 100 行時，Docker 必須把整份 50GB 的檔案載入或掃描一遍，伺服器的記憶體和 CPU 會瞬間飆高卡死。
- **無法安全刪除**：Linux 上，一個 process 正在寫入（lock）某個檔案時，直接刪除它會報錯或無法釋放硬碟空間。
    - 透過分片輪替，Docker 可以在不關機、不影響 API 的情況下，在背景安全地刪掉已經沒在用的舊 `.log.3`、`.log.4`。

---
## 3. 做法 B：把 log 送到外部收集中心

### 3.1 問題

規模稍大的系統，為了應付高流量或做備援，應用程式（例如 `loginapi`）不會只跑在一台伺服器上；可能同時租了 3、5 甚至 10 台雲端 VM，透過 load balancer 分流。

- **傳統做法的痛苦**：使用者回報「登入失敗，出現 500 錯誤」時，沒有外部 log 收集器的話，工程師只能一台一台 SSH 進這 10 台伺服器，逐台輸入 `docker logs`，大海撈針找出錯的 traceback。
- **更慘的狀況**：那台伺服器因為硬體故障直接斷電死機，留在上面的 `json.log` 跟著機器一起消失，連它為什麼死掉的證據都拿不到。

---
### 3.2 解法一：logging driver 改道

前面的例子寫的是 `driver: "json-file"`（叫 Docker 在本地寫 JSON 檔）。

Production 會把 driver 改成 **`syslog`**、**`fluentd`** 或 **`gelf`**，等於告訴 Docker：抓到任何 Uvicorn 的 `print` 或報錯，不要寫進本地硬碟，立刻包成網路封包，送到指定的網路 IP。

---
### 3.3 解法二：log 收集中心（log aggregator）

這個網路 IP 的終點，是一個獨立運作的 log 伺服器集群。業界最有名的三個：
- **ELK Stack**：由三個元件組成
    - Logstash：在入口指揮並過濾 log
    - Elasticsearch：替大量文字建立高速索引
    - Kibana：網頁儀表板
- **Grafana Loki**：近年很流行，主打輕量化與省硬碟空間，通常搭配 Grafana 畫監控圖表。
- **Splunk**：企業級商業產品，功能極強，但授權費非常昂貴。

---
### 3.4 實作：Grafana Loki + Promtail

比起老牌的 ELK Stack，Loki 省下高達 90% 的記憶體，適合中小規模或個人專案。

這個架構引入一個叫 **Promtail** 的小 container，負責把 log 送到 Loki：
1. Docker engine 把 log 丟給 host 的 `syslog` 管道。
2. Promtail 從管道把 log 收下、加上標記。
3. Promtail 透過網路把 log 推到 Loki 收集中心。
4. 在 Grafana 網頁儀表板上即時查看。

用 `docker-compose.yml` 一次實現「log 轉向」與「收集中心」：

```yaml
version: '3.8' # 如果是最新版 Docker Compose 可直接刪除此行

networks:
  logging-network:
    name: logging-network

services:
  # 1. 收集中心：Loki（負責儲存日誌與索引）
  loki:
    image: grafana/loki:3.0.0
    container_name: logging-loki
    ports:
      - "3100:3100"
    command: -config.file=/etc/loki/local-config.yaml
    networks:
      - logging-network

  # 2. 傳輸郵差：Promtail（負責接聽 syslog 並外推給 Loki）
  promtail:
    image: grafana/promtail:3.0.0
    container_name: logging-promtail
    volumes:
      # 🧠 關鍵：讓 Promtail 讀取宿主機的 syslog 檔案或位置
      - /var/log:/var/log:ro
    # 這裡我們傳入簡易設定：讓 Promtail 監聽 1514 埠的 Syslog 訊號，並轉發給 Loki
    command: -config.file=/etc/promtail/config.yml
    networks:
      - logging-network

  # 3. 視覺化大螢幕：Grafana（網頁儀表板）
  grafana:
    image: grafana/grafana:latest
    container_name: logging-grafana
    ports:
      - "3000:3000" # 💡 稍後瀏覽網頁用
    networks:
      - logging-network
```

- 原截圖到 `grafana` service 為止；應用程式 service 那一側的 `logging: driver: syslog` 設定不在截圖範圍內。
