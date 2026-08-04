# Docker Networking

# Bridge

## Bridge

當你安裝 Docker 時，它會在你的實體電腦（Host）內部默默創建一個虛擬的交換機（Switch），預設名字就叫 `bridge`

| `Default Bridge）的局限： 如果你直接執行 $ docker run 而不指定網路，所有的容器都會被自動丟進這個預設的 bridge 網路裡。 缺點： 在預設網路中，容器之間只能透過「IP 地址」互相 Ping 或連線。 致命痛點： Docker 容器的 IP 是動態的！每次容器重啟，它的 IP 都有可能從 172.17.0.2 變成 172.17.0.3。你總不能每次重啟資料庫，就去修改 Python 程式碼裡的 IP 連線字串吧？`  |
| :---- |

---

## User-Defined Bridge ➔ 業界標準做法

`為了解決這個痛點，高手都會自己建立一個專屬的虛擬網路。 自訂網路擁有一個地表最強的黑科技，叫做「自動服務發現（Automatic Service Discovery）」。`

> `💡 自動服務發現： 只要容器們處於「同一個自訂橋接網路」中，它們完全不需要知道對方的 IP 地址。它們可以直接拿「容器名稱（Container Name）」當作網址（Domain Name）**來直接連線！`

| `docker network create agent-net Databse  $ docker run -d \  --name my-postgres-db \ --network agent-net \  -e POSTGRES_PASSWORD=mysecret \  postgres:latest  AI-Agent $ docker run -d \ --name my-ai-agent \ --network agent-net \ my-agent:latest  ![][image65]`  |
| :---- |

---

## 利用 CLI 管理 Network

![][image66]

# Host

## Host

- 打破隔離，與主機共享網路

**Host 模式** 決定拆掉這面牆。當容器使用 Host 模式時，**它不會獲得自己的虛擬 IP，而是直接偷用你實體電腦（Host）的 IP 和所有的通訊埠（Ports）。** 

![][image67]

| 職責分工：通訊埠（Ports）是網際網路的「客房編號」 在電腦網路的世界裡，一台伺服器只有一個 IP 地址（代表這棟大樓的地址）。為了讓不同的軟體同時收發資料，作業系統劃分了 65535 個通訊埠（Ports，就像大樓裡的房間號碼）。 網際網路號碼分配局（IANA）對這些房間做了官方規格的「職責分工」： 80 埠（HTTP）與 443 埠（HTTPS）： 這是官方指定的「網頁瀏覽器專用通道」。不論是 Nginx、Apache 還是你的 ASP.NET、Python 網頁 API，只要是服務一般使用者、讓瀏覽器輸入網址就能看見的網頁，預設都必須走 80 或 443。 6379 埠： 這是官方分配給 Redis 資料庫 的專屬房間。 如果把 Redis 放在 80 埠，當你的 Nginx 網頁伺服器也想啟動時，兩者就會因為「搶 80 號房間」而直接撞車崩潰（就像我們前面提到 Host 模式的通訊埠衝突）。因此，資料庫類型的服務（如 Redis、PostgreSQL 的 5432、MS SQL 的 1433）都會刻意避開 80，選擇自己專屬的高編號通訊埠。 如果你今天因為特殊需求，非得在本機透過 80 埠去連線 Redis，你完全不需要去修改 Redis 的設定檔，你只需要在開機時對調傳送門的兩端：  ![][image68] redis 的server 對接在localhost:6379, 需要connect to localhost:6379,去拿數據嗎？ |
| :---- |

## Host 溝通 (Containers之間)

**使用 Host 模式的容器之間，必須透過 `localhost` (127.0.0.1) 和「特定的通訊埠（Port）」來互相交談**，這跟你在電腦上直接執行兩個普通的 C\# 或 Python 程式一模一樣，完全不需要經過 Docker 虛擬網卡的轉手。 

| Database $ docker run \-d \\   \--name my-redis-cache \\   \--network host \\   redis:latest 改Python代碼 ![][image69] 連線設定不要寫容器名稱 my-redis-cache，而是直接寫 localhost Agent $ docker run \-d \\   \--name my-python-agent \\   \--network host \\   my-agent-image:latest  |
| :---- |

---

**![][image70]**

# None

## None

**None 模式** 是最自閉的模式。當容器在這個模式下啟動時，Docker **只會給它一個本機環回網路介面（Loopback, 127.0.0.1），不分配任何對外的網卡、IP 或外接通道。**

這個容器沒辦法連上 Internet（上網），同台電腦的其他容器也完全連不進它，它與世隔絕。

![][image71]

![][image72]

[image65]: ../images/image65.png
[image66]: ../images/image66.png
[image67]: ../images/image67.png
[image68]: ../images/image68.png
[image69]: ../images/image69.png
[image70]: ../images/image70.png
[image71]: ../images/image71.png
[image72]: ../images/image72.png
