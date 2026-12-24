---
title: Compose 操作
aliases: [docker compose up, docker compose down, "--scale"]
tags: [docker, docker-compose, scaling]
created: 2026-08-04
related: ["[[01-compose-file]]", "[[04-networking]]", "[[03-healthcheck]]", "[[05-examples]]"]
updated: 2026-10-29
---
# Compose 操作

以下都以 [01-compose-file.md](01-compose-file.md) <u>Section 3.1</u> 的 `ai-agent` + `my-postgres-db` 為例。

---
## 1. `docker compose up -d`

在 `docker-compose.yml` 所在的目錄輸入這行指令時，Compose 在背景依序執行：
1. **檢查基礎設施**：翻到最底部，發現有宣告 `volumes` 和 `networks`，先在背景建立好。
2. **自動編譯（build）**：看到 `ai-agent` 寫了 `build: .`，檢查有沒有打包過、或程式碼有沒有更新；需要時就地執行 `docker build`。
3. **依序開機**：看到 `depends_on`，先啟動資料庫 `my-postgres-db`，等它的 container 建立好後，再啟動 `ai-agent`。
4. **`-d`（detached mode，背景模式）**：整個 stack 在背景執行，把 terminal 還給你繼續輸入指令。

---
## 2. `docker compose down -v`

開發測試結束，或想在測試伺服器（例如 `devapptunn1`）來一次完全乾淨的重新部署時，需要徹底清理。

- 普通的 `$ docker compose down`：停掉並刪除 container、拆除虛擬網路，但**刻意保留** volume（怕你誤刪重要數據）。
- 想連資料庫數據、暫存 cache 一起格式化，加上 `-v`（volumes）：

```bash
$ docker compose down -v
```

效果：
- 停止並刪除所有 container。
- 拆除這個 stack 專屬的自訂 bridge 網路（`agent-network`）。
- **加上 `-v`**：把最下方宣告的 `db_data` volume 從實體硬碟永久刪除。
    - 下次重新 `up` 時，資料庫就像剛出生一樣乾淨，所有舊的測試資料都會消失。

> [!warning]
> `-v` 會永久刪除 volume 裡的資料庫數據，無法復原。

---
## 3. 水平擴展：`--scale`

流量暴增時（例如很多使用者同時呼叫你的 AI agent API），單一 container 的 CPU 和記憶體會被榨乾。這時做**水平擴展（horizontal scaling）**：複製多個一模一樣的應用程式 container 分擔流量。

```bash
# 語法：docker compose up -d --scale [服務名稱]=[你想複製的數量]
$ docker compose up -d --scale ai-agent=3
```

- Compose 保持 `my-postgres-db` 只有 1 個。
- 啟動 3 個完全平行、一模一樣的 `ai-agent` container（通常命名為 `ai-agent-1`、`ai-agent-2`、`ai-agent-3`）。
- 3 個 agent 同時連上同一個資料庫，運算能力變成 3 倍。

---
### 3.1 陷阱：port 衝突

直接對原本設定的 `ai-agent` 執行 `--scale ai-agent=3`，Docker 一定會報錯退出。

- **原因**：`ai-agent` 底下寫死了 port mapping `ports: - "8000:8000"`。
    - Compose 複製第 2 個 `ai-agent` 時，也會想把 container 的 8000 掛到實體電腦的 8000，觸發 port 衝突（見 [../04-storage-and-networking/04-networking.md](../04-storage-and-networking/04-networking.md) <u>Section 2.2</u>）。
- **正確寫法**：需要本地水平擴展時，不能把 host 的 port 寫死：

```yaml
ports:
  - "8000"   # 唯獨只寫容器內部的 Port！
```

- 只寫 `"8000"` 時，scale 到 3 個 container，Docker 會在實體電腦隨機挑三個空閒的 port（例如 `49153`、`49154`、`49155`），分別對接到這三個 container 的 8000。

> `container_name` 也必須是唯一的；原例子寫了 `container_name: my-ai-agent`，scale 時同樣會衝突（推論，未實測）。
