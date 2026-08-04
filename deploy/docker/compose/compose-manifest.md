# The Compose Manisfest

在現實開發中，如果你的系統包含：一個 **Python LangGraph API 容器**、一個 **PostgreSQL 資料庫** 以及一個 **Redis 快取**，你絕對不會想每天早上開機時，在終端機苦哈哈地手動敲打三張長長的 `$ docker run ...` 指令。更痛苦的是，只要順序一錯（例如智能體比資料庫先開機，連線失敗），整個系統就直接崩潰。   
只要寫一個 docker-compose.yml，把所有要使用 Docker Image 寫上去，另外也可以把 Container 之間的關係連結(link)起來，最後只要下 docker-compose up 指令，就可以把所有的 Docker Container 執行起來，這樣就可以很快速和方便的啟動多個 container。

---

## Steps

1\. 安裝 Docker-Compose，指令如下  
![][image73]

2\.  **撰寫 docker-compose.yml 檔案如下**   
**![][image74]**

- **主要的功能是要啟動 2 個 Docker Container，一個是 mysql 的 Container，另外一個是 admin 管理 mysql Web UI 的 container**

**3\. 啟動所有的 Docker Container 指令如下**  
**![][image75]**

- **執行所有在 docker-compose.yml 檔案裡面設定的 Docker Image 啟動 Docker Container，另外 \-d 參數代表要執行在背景的方式**

**4\. 使用 Docker-Compose 提供的指令查看 Docker Container 的執行狀態**  
**![][image76]**  
**![][image77]**

---

##  docker-compose.yml 

| `docker-compose.yml` 使用的是 YAML 語法。它的核心結構非常直覺，主要由三大區塊組成： `services`（服務）： 定義你要啟動哪些容器。 `volumes`（資料卷）： 定義你要開放哪些保險箱。 `networks`（網路）： 定義你要拉哪些虛擬網路線。  |
| :---- |

![][image78]

| 背底做了什麽？  ![][image79] environment parameter把 .env 的load進container的記憶體裏 ![][image80] |
| :---- |

| Top-level Sections  申請並註冊共用資源  db\_data, agent-network (in above example) Docker 引擎只認「縮排與階層」，不認「前後順序」  在文件裏declare 了，上面services才能使用 ![][image81] |
| :---- |

---

## 常用的CLI

![][image82]

[image73]: ../images/image73.png
[image74]: ../images/image74.png
[image75]: ../images/image75.png
[image76]: ../images/image76.png
[image77]: ../images/image77.png
[image78]: ../images/image78.png
[image79]: ../images/image79.png
[image80]: ../images/image80.png
[image81]: ../images/image81.png
[image82]: ../images/image82.png
