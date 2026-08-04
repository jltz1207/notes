# Resource Management & Observability

Docker 在雲端與維運（Ops）世界裡最核心的「穩定性三駕馬車」：

1. **資源防禦**  
2. **LOG追蹤**  
3. **自我修復**

在生產環境中（尤其是跑 7x24 的 API 或大型系統），如果沒有做好這三點，任何一個小小的記憶體洩漏（Memory Leak）或無窮迴圈，都能在一瞬間拉著整台實體伺服器一起陪葬。 

---

## **Setting CPU and RAM execution ceilings (資源限額防護罩)**

### **❌ 預設的危險：**

在預設情況下，Docker 容器是「沒有上限」的。這意味著一個容器可以榨乾實體主機的 100% CPU 和所有記憶體。

* **慘劇場景**：如果你的 Python 程式碼或 AI Agent 出現了記憶體洩漏（Memory Leak），容器的 RAM 耗用量會像滾雪球一樣無限放大。當它把整台伺服器的記憶體吸乾時，Linux 核心會被迫啟動 `OOM Killer`（Out Of Memory 殺手），為了保命而**隨機強制殺死主機上的重要程序**，導致整台伺服器瞬間死機。

- Resource limits **must** be configured in your `docker-compose.yml` file (or during container startup), and they **cannot** be defined inside a `Dockerfile`. 

![][image116]

**效果**：一旦程式碼發生 Memory Leak 導致記憶體飆破 512MB，Docker 引擎會**精準地只把這個「越軌的容器」單獨殺掉（OOM Kalled）並重啟**，而不會波及到隔壁的 Postgres 資料庫或其他無辜的系統服務！ 

![][image117]

---

## **2\. Advanced log configurations (日誌路由與外包)**

### **❌ 隱形坑：日誌把硬碟塞爆 (JSON-file Trap)**

預設情況下，你在容器裡 `print()` 或寫入的 Log，Docker 都會以 JSON 格式默默存放在主機的硬碟裡。

* 如果你的 API 流量很大，幾個月後，這個 JSON 紀錄檔會悄悄膨脹到 **50GB、100GB**，直到哪天你突然發現系統因為「硬碟空間歸零」而全面崩潰。

### **🟢 安全做法 A：限制本地日誌大小（Log Rotation）**

在 Compose 裡配置 `logging` 驅動，限制單一檔案大小與備份上限：

![][image118]

加上這幾行之後，Docker 依然會自動幫你記錄日誌，但這個容器這輩子最多就只能吃掉你主機硬碟的 **30MB**（10MB x 3）空間 

| Docker save log files automatically 從容器啟動的「微秒」開始，Docker 引擎就會在你的實體電腦（宿主機）底層默默打開一個隱藏的檔案，把你容器內發生的所有事情通通記錄進去。 你不需要在 Python 程式碼裡寫 `open("log.txt")`，也不需要設定任何日誌檔案路徑。Docker 會自動攔截所有輸出，並幫你打點好一切。 主要輸出管道 `STDOUT`（標準輸出）：例如你在 Python 裡寫的 `print()`，或者 Uvicorn 啟動時印出的 `INFO: Started server process`。 `STDERR`（標準錯誤）：例如程式碼出錯時噴出的長長報錯（Traceback）或崩潰訊息。 只要這些文字出現在容器的虛擬終端機畫面上，Docker 就會立刻把這行文字抓過來，貼上時間戳記，打包成一個 JSON 物件，然後追加寫入到主機的實體檔案中。   儲存位置 因為它是自動管理的，它被藏在 Docker 的 Linux 底層虛擬儲存空間  /var/lib/docker/containers/\<完整容器ID\>/\<完整容器ID\>-json.log  Inside the file, ![][image119] 當你在終端機輸入 `docker logs loginapi-server-v2` 時，Docker 其實根本沒有進去容器內部，它只是跑去讀這份留在你主機硬碟上的 `-json.log` 自動檔案，然後漂亮的排版給你看。  |
| :---- |

| Why there will be more than one log file? 當你的 API 運作了一陣子，這個 `container_id-json.log` 的容量不斷長大，剛好達到了你設定的 `10m` (10 Megabytes) 上限。 就在觸網的這一微秒，Docker 會瞬間做出以下三個連鎖動作： 重新命名舊檔（退位）： Docker 會把這個已經滿了的 10MB 舊檔案，改名為 `container_id-json.log.1`。 建立全新檔（登基）： Docker 會在原地重新建立一個完全空白、大小為 0 萬位元組的 `container_id-json.log`，讓容器的程式碼繼續往裡面寫入新日誌。 ![][image120]  為什麼不直接寫在同一個檔案？  記憶體會被耗盡：當你下指令打 `docker logs --tail 100` 想看最後 100 行時，Docker 必須把整份 50GB 的檔案載入或掃描一遍，你的伺服器記憶體和 CPU 會瞬間飆高卡死。  無法安全刪除：在 Linux 系統中，如果一個程序正在對某個檔案進行寫入（Lock 鎖定），你直接去刪除它是會噴錯或者無法釋放硬碟空間的。透過這種「切片輪替」的方式，Docker 就可以在不關機、不影響 API 運作的情況下，在背景安全地把那些已經沒在使用的舊 `.log.3`、`.log.4` 直接抹除！  |
| :---- |

---

## 3\. Advanced Log Routing

### Problem

在規模稍大的系統中，為了應付高流量或進行備援，你的應用程式（例如 `loginapi`）絕對不會只跑在一台實體伺服器上。你可能同時租用了 3 台、5 台甚至 10 台雲端伺服器（VM），透過負載均衡器（Load Balancer）把流量分流出去。 

- **傳統做法的痛苦**：當某個使用者突然回報「登入失敗，噴了 500 錯誤」，如果你沒有外部日誌收集器，你的工程師就必須變成「資訊工人」——一台一台登入（SSH）這 10 台伺服器，逐台輸入 `docker logs`，大海撈針似地去尋找那一張出錯的錯誤證物（Traceback）。  
- **更慘的狀況**：如果那台伺服器因為硬體故障直接斷電死機（Crash），留在它上面的 `json.log` 檔案會隨著機器一起蒸發，你連它為什麼死掉的證據都拿不到。

### Solution

**1.Logging Driver Routing**

在之前的範例中，我們寫的驅動是 `driver: "json-file"`（叫 Docker 在本地寫 JSON 檔）。 而在生產環境中，我們會把驅動改成像是 **`syslog`**、**`fluentd`** 或 **`gelf`**。這等於是告訴 Docker：**「從現在開始，你抓到任何 Uvicorn 的 `print` 或報錯，不要寫進本地硬碟！立刻把它們打包成網路封包，直接發送到指定的網路 IP 地址去！」**

### 

### **2\. 收集中心（Log Aggregators）**

**這個網路 IP 的終點站，就是一個獨立運作的「日誌老大哥伺服器集群」。業界最著名的三大巨頭分別是：**

* **ELK Stack：由 Logstash（負責在路口指揮並過濾日誌）、Elasticsearch（負責把大量文字建立超高速索引）、Kibana（漂亮的網頁儀表板）組成。**  
* **Grafana Loki：近代非常火紅、主打輕量化與省硬碟空間的日誌系統，通常會搭配 Grafana 畫出漂亮的監控圖表。**  
* **Splunk：企業級的商業頂級神兵利器，功能極度強大，但授權費非常昂貴。**

### Implementation

**Grafana Loki \+ Promtail**

- 比起老牌的 ELK Stack，Loki 運作起來省下高達 90% 的記憶體，非常適合中小規模或個人專案。 

![][image121]

![][image122]

[image116]: ../images/image116.png
[image117]: ../images/image117.png
[image118]: ../images/image118.png
[image119]: ../images/image119.png
[image120]: ../images/image120.png
[image121]: ../images/image121.png
[image122]: ../images/image122.png
