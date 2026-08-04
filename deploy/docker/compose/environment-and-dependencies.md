# Environment &  Dependencies

# use .env

| 安全性： 你的 `docker-compose.yml` 現在變成了純粹的「架構規格書」，裡面沒有任何一行明文密碼。你可以安全地把 Compose 檔案分享給同事 Howard，或是推上 Git 倉庫。 靈活性： 當你把系統從本地開發環境（Dev）移到正式生產環境（Prod）時，完全不需要修改 `docker-compose.yml`。你只需要在不同的伺服器上準備不同的 `.env` 檔案即可 |
| :---- |

1\. build .env  
![][image83]

2\. 在 `docker-compose.yml` 中使用  
![][image84]

---

## depends\_on

Docker Compose 預設是「多管齊下」同時啟動所有服務的。為了避免 AI 智能體因為資料庫還沒準備好而閃退，我們必須在 `ai-agent` 的服務底下加上 depends\_on   
![][image85]

| 當你執行 $ docker compose up \-d 時： Compose 指揮官看到 ai-agent 依賴 my-postgres-db 先動手去啟動 my-postgres-db 等到 my-postgres-db 的容器被建立並跑起來後，Compose 才會放開手，啟動 ai-agent |
| :---- |

### 高階避坑指南：`depends_on` 不是萬靈丹 

這是所有 Docker 初學者必踩的雷：**`depends_on` 只負責保證「容器開機（Running）的順序」，並不保證「容器裡面的軟體已經準備好（Ready）」。** 

- **發生的慘劇：** PostgreSQL 容器雖然啟動了（Running），但它在內部需要花 3 到 5 秒鐘來初始化資料夾、建立系統資料表。在這 5 秒鐘內，資料庫其實是「還無法接受連線」的。此時如果 `ai-agent` 緊接著開機，依然有可能連不上而噴錯。 

| 做法 A：程式碼層面的重試機制（Resilience）➔ 最佳實踐 在你的 Python（或 C\#）連線程式碼裡，加入 Retry Loop（重試循環）。不要連線失敗就直接暴斃，而是讓它「每隔 2 秒重試一次，最多重試 5 次」。 ![][image86] 做法 B：Compose 進階健康檢查（Healthcheck） 在 Compose 3.8+ 中，你可以升級 `depends_on`，讓它強制等待資料庫通過「健康檢查」才放行 ![][image87] |
| :---- |

---

[image83]: ../images/image83.png
[image84]: ../images/image84.png
[image85]: ../images/image85.png
[image86]: ../images/image86.png
[image87]: ../images/image87.png
