---
title: Docker Networking
aliases: [bridge network, host network, port mapping]
tags: [docker, networking, bridge, dns]
created: 2026-08-04
related: ["[[01-compose-file]]", "[[03-what-to-store]]"]
updated: 2026-10-29
---
# Docker Networking

Docker 內建三種常用的 network driver：
- **Bridge**：預設，container 各自有虛擬 IP，透過虛擬交換機互連
- **Host**：拆掉隔離，直接用 host 的 IP 和 port
- **None**：完全斷網

---
## 1. Bridge

安裝 Docker 時，它會在你的實體電腦（host）內部建立一個虛擬交換機（switch），預設名字叫 `bridge`。

---
### 1.1 Default bridge 的限制

- 直接執行 `$ docker run` 而不指定網路，所有 container 都會被自動放進這個預設的 `bridge` 網路。
- **缺點**：在預設網路中，container 之間只能透過 IP 位址互相 ping 或連線。
- **致命痛點**：container 的 IP 是動態的。
    - 每次 container 重啟，IP 都可能從 `172.17.0.2` 變成 `172.17.0.3`。
    - 總不能每次重啟資料庫，就去改 Python code 裡的 IP 連線字串。

---
### 1.2 User-defined bridge：業界標準做法

為了解決這個痛點，自己建一個專屬的虛擬網路。

自訂網路有**自動服務發現（Automatic Service Discovery）**：
- 只要 container 們處於同一個自訂 bridge 網路，就完全不需要知道對方的 IP。
- 可以直接拿`container名稱當作網址`（domain name）連線。

```bash
docker network create agent-net

# Database
$ docker run -d \
  --name my-postgres-db \
  --network agent-net \
  -e POSTGRES_PASSWORD=mysecret \
  postgres:latest

# AI-Agent
$ docker run -d \
  --name my-ai-agent \
  --network agent-net \
  my-agent:latest
```

Agent 裡的連線字串：

```python
# 在以前，你必須寫死一個隨時會變的 IP：
# DATABASE_URL = "postgresql://postgres:mysecret@172.18.0.2:5432/mydb"

# 現在，你可以直接把「容器名稱」當成網址來寫！Docker 會自動在後台幫你翻譯成正確的 IP：
DATABASE_URL = "postgresql://postgres:mysecret@my-postgres-db:5432/mydb"
```

> Compose 會自動替整個 stack 建立一個網路，service 名稱就是 hostname，見 [../05-compose/01-compose-file.md](../05-compose/01-compose-file.md)（推論：依 Compose 預設行為，原筆記未明寫）。

---
### 1.3 用 CLI 管理 network

```bash
# 1. 列出目前這台電腦上所有的 Docker 網路
$ docker network ls
NETWORK ID     NAME        DRIVER    SCOPE
1a2b3c4d5e6f   bridge      bridge    local
7g8h9i0j1k2l   agent-net   bridge    local   <- 你剛剛建立的黃金通道

# 2. 檢查某個網路的詳細資訊（可以看到目前有哪些容器正連在這個網路上、各自拿到什麼虛擬 IP）
$ docker network inspect agent-net

# 3. 讓一個正在執行的容器中途加入某個網路
$ docker network connect agent-net another-container

# 4. 讓容器斷開某個網路的連線
$ docker network disconnect agent-net another-container

# 5. 刪除網路（必須先斷開所有連接的容器）
$ docker network rm agent-net
```

---
## 2. Host：打破隔離，與 host 共用網路

**Host 模式**拆掉這面牆：container 不會拿到自己的虛擬 IP，而是`直接使用 host 的 IP 和所有 port`。

- **優點：效能極致（零損耗）**
    - 資料不需經過 Docker 虛擬網卡（NAT, Network Address Translation）轉手翻譯，網路傳輸速度跟直接在實體電腦跑程式一樣快。
- **缺點與衝突**：
    - **Port 衝突**：同一台電腦用 Host 模式啟動兩個 Nginx container，它們都會去搶實體電腦的 port 80，第二個 container 會因為「port 被佔用」而崩潰。
    - **失去安全隔離**：container 內的程式可以直接看到本機的網路狀態，安全性較低。

---
### 2.1 Host 模式下 container 之間怎麼溝通

使用 Host 模式的 container 之間，必須透過 `localhost`（127.0.0.1）和特定的 port 交談。
- 這跟在電腦上直接執行兩個普通的 C# 或 Python 程式一樣，完全不經過 Docker 虛擬網卡轉手。

```bash
# Database
$ docker run -d \
  --name my-redis-cache \
  --network host \
  redis:latest

# Agent
$ docker run -d \
  --name my-python-agent \
  --network host \
  my-agent-image:latest
```

Python code 的連線設定不寫 container 名稱 `my-redis-cache`，而是直接寫 `localhost`：

```python
import redis

# 因為使用了 Host 模式，直接連線到本機的 localhost 和 6379 埠！
# 作業系統會直接透過本機的環回網路（Loopback）傳輸資料。
redis_client = redis.Redis(host='localhost', port=6379, db=0)

redis_client.set('agent_status', 'active')
print(redis_client.get('agent_status'))
```

---
### 2.2 Host 模式的 port 衝突

這種溝通方式速度極快，但必須**嚴格監控 port 的使用情況**。

在 Host 模式下，啟動第二個 Redis container（`my-redis-cache-2`）做別的測試：

```bash
# ❌ 這行指令會直接崩潰（Crash）！
$ docker run -d --name my-redis-cache-2 --network host redis:latest
```

**為什麼會失敗**：
- 第一個 Redis container 已經搶走了實體電腦的 port 6379。
- Host 模式不允許像 Bridge 那樣做對應調整（例如不能寫 `-p 6380:6379`）。
- 第二個 container 開機時也會強行去搶本機的 6379，結果因為 **「Address already in use（port 已被佔用）」** 直接退出。

<br/>

> **Port 的職責分工**：
>
> 一台伺服器只有一個 IP 位址（大樓的地址）。為了讓不同軟體同時收發資料，作業系統劃分了 65535 個 port（大樓裡的房間號碼）。IANA（網際網路號碼分配局）對這些 port 做了官方的職責分工：
> - **80（HTTP）與 443（HTTPS）**：官方指定的瀏覽器專用通道。
>     - 不論是 Nginx、Apache，還是 ASP.NET、Python 的 web API，只要是服務一般使用者、讓瀏覽器輸入網址就能看見的網頁，預設都走 80 或 443。
> - **6379**：官方分配給 Redis 的 port。
>
> 如果把 Redis 放在 80，Nginx 也想啟動時，兩者會因為搶 port 80 而撞車（就是上面 Host 模式的 port 衝突）。所以資料庫類服務（Redis 的 6379、PostgreSQL 的 5432、MS SQL 的 1433）都刻意避開 80，用自己專屬的高編號 port。
>
> 真的需要在本機透過 port 80 連 Redis，不需要改 Redis 的設定檔，只要在開機時對調 port mapping 的兩端：
>
> ```bash
> # 語法：docker run -p [實體電腦的Port]:[容器內部的Port]
> $ docker run -d --name my-custom-redis -p 80:6379 redis:latest
> ```
>
> - **內部（container 裡）**：Redis 依然在 6379 執行。
> - **外部（你本機）**：Docker 在實體電腦的 port 80 開了一個傳送門。
>
> 原筆記的問題：「Redis server 對接在 localhost:6379，需要 connect to localhost:6379 去拿數據嗎？」
> - 推論（未實測）：從 host 連要用 `localhost:80`；只有在 container 內部才是 `localhost:6379`。

---
## 3. None：完全斷網

**None 模式**下，Docker 只給 container 一個本機環回網路介面（loopback，127.0.0.1），不分配任何對外的網卡、IP 或通道。

- 這個 container 無法連上 Internet。
- 同一台電腦的其他 container 也連不進它。

```bash
$ docker run -d --name my-crypto-vault --network none my-secure-app:latest
```

為什麼會需要斷網的 container？在資訊安全（security）和資料處理領域，這是一種高階防禦手段：
1. **處理極度敏感的資料（數字保險箱）**
    - 例如一個演算法要計算公司產值、解密客戶的敏感個資、或計算加密貨幣的私鑰。
    - 把這段 code 放進 None 模式的 container，就算 code 被植入惡意木馬，它也沒辦法把資料傳給駭客，因為根本沒有網卡。
2. **純運算與批次處理（Batch Jobs）**
    - 執行純數學運算、處理本機掛載進去的影片轉碼（video transcoding）、或分析固定的 log 檔。
    - 只需要 CPU/RAM 算完收工，不需要任何網路。
