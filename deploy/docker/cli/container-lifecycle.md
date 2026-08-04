# Container Lifecycle

- bringing containers to life, pausing them, and throwing them away when you're done

## ---

docker run \<image\_name/image\_id\> \[override\_command\]

- 建立與執行容器  
- 下載/讀取 Image 範本 ➔ 建立新 Container ➔ 啟動它   
- override\_commend 會覆蓋掉原本在 image 內的 startup command

### command flag

* \--rmv: 自動清理，用完即丟  
    
* \-d (Detached mode): Runs the container in the background so your terminal stays free  
  ![][image23]

	

| \-p 8080:80 (Port mapping): Connects port 8080 on your host machine to port 80 inside the container Container Port vs Local Host Port Container Port 80 (Default) is not \= to Host Port 80 (if not mapping)  Port Mapping  (`-p host_port:container_port`) ![][image24]  ![][image25] |
| :---- |

| 啓動後，開啓後台 （-it \+ \<image\_id / image\_name\> \+ bash）  \-i (interactive):保持標準輸入開啟，讓你能輸入指令 \-t (tty)：配備一個虛擬終端機（Terminal），讓你看到類似 Linux 的操作畫面。 \-it: 兩者合體 (-i, \-t) bash:  ![][image26]  Usecase ![][image27]  |
| :---- |

| \--restart 當容器崩潰（Crash）或 Docker 服務重啟時，容器該如何自我復活  ![][image28] |
| :---- |

$ docker run \-it \[image-id\] \[bash\]     *\# 根據 image 「建立」並「執行」 container*

$ docker run \-p 8080:8080 \<image-id\> *\# port mapping localhost port:container port*

$ docker run \-d redis            *\# 讓該 container 在背景執行*

$ docker run \-d \-p 8080:8080 \--name my-container \<image-id\>

---

## docker exec

- 進入「執行中」的容器   
- 溜進去一個正在背景跑的Container 裡面抽查、敲指令

### format

* $ docker exec \-it \<container-name\> bin/bash  
* $ docker exec \-it \<container-id | container-name\> sh

![][image29]

---

## 開關與狀態控制（start / stop / restart）

- **docker start \[container-id\]**  
  喚醒已經存在的容器。它不會建立新容器，而是讓之前被 `stop` 掉的容器「原地復活」，裡面的檔案跟修改都會保留。   
    
- **docker stop \[container-id\]**   
  溫柔地停止（Shutdown）一個執行中的容器，讓裡面的程式有時間存檔、斷開連線（發送 SIGTERM 訊號）。  
    
    
- **docker restart \[container-id\]**  
  重新啟動，等同於先執行 stop 再執行 start。通常在修改了容器內的某個設定檔後使用。

---

## 清理垃圾（rm）

- **docker rm my-container**  
  刪除容器。這個容器的生命就結束了，裡面沒保存的暫存資料也會消失。（必須先 stop 容器才能 rm）。  
  


---

	

[image23]: ../images/image23.png
[image24]: ../images/image24.png
[image25]: ../images/image25.png
[image26]: ../images/image26.png
[image27]: ../images/image27.png
[image28]: ../images/image28.png
[image29]: ../images/image29.png
