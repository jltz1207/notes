# Container Inspection

## 觀察與診斷（ps / logs）

- **docker ps**  
  列出目前正在執行中的容器。你可以從這裡查到各個容器的 Container ID、名稱、對應的 Port。  
- **docker ps \-a**   
  列出所有容器（`-a` 代表 all）。不管是正在跑的、還是已經停止（Exited）的，通通一覽無遺。 

- **docker logs \<my-container\>**  
  查看容器的日誌（Log）。也就是程式印在螢幕上的 console.log 或 print 內容，Debug 必備。	

| \-f (代表 follow)  即時追蹤日誌（`-f` 代表 follow）。畫面會停住，只要容器有噴出新的 Log，終端機就會即時刷出來，像看直播一樣。  $ docker logs \-f my-container  |
| :---- |

---

## 偵探工具 

- **docker inspect \<container-name\_or\_id\>**   
  針對某個 Image 或 Container，回傳一個非常龐大、詳細的 JSON 格式報告（通常有好幾百行）。裡面記錄了這個容器的祖宗八代，包含它的 IP 位址、環境變數、掛載的資料夾路徑、健康檢查狀態等。


| 因為輸出的 JSON 實在太長了，如果你只想看特定資訊（例如 IP Address），可以用 \--format 參數（或是搭配 Linux 的 grep 指令）來過濾： $ docker inspect \--format='{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' my-container  |
| :---- |


  ![][image30]


---

## 即時監控

- **docker top \<container-name\_or\_id\>**

top 指令是用來查看電腦目前有哪些程式（Processes）在跑、誰最佔 CPU。而 docker top 就是專門用來偷看某個容器內部的 top 監控面板

\=\> 不要干擾容器，在外面幫我看看裡面現在有哪幾個程式正在執行？

![][image31]

[image30]: ../images/image30.png
[image31]: ../images/image31.png
