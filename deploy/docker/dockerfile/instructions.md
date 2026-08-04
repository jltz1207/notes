# Dockerfile Instruction

## FROM

- 每一份 Dockerfile 的第一行指令，百分之百必須是 FROM  
- 告訴 Docker用什麽做基底   
* 跑 Python 專案， 底層就抓官方的 python  
* 跑前端就抓 node 

非常推薦使用帶有 \-slim 或 \-alpine 尾巴的版本（例如 python:3.11-slim）。這代表它是極度輕量化的 Linux 系統，刪除了不必要的工具，能讓你的 Image 體積從 1GB 暴減到 100MB 左右  
![][image32]  
---

## WORKDIR

- 相當於 Linux 的 **mkdir /app** \+ **cd /app**  
- 它會在容器內部建立一個叫 /app 的資料夾，並且接下來所有的指令（如 COPY、RUN、CMD）都會在這個資料夾裡面執行

![][image33]  
![][image34]  
---

## COPY

- 原封不動地「複製」一份到容器內部   
- **使用時機：** 99% 的情況下 

![][image35]  
---

## ADD

![][image36]  
**為什麼不常用？** 因為自動解壓縮有時候會弄亂目錄，且上網抓檔案無法控制快取。Docker 官方明確指引：**除非你真的需要自動解壓縮 tar 檔，否則請全面使用 COPY**。

- ADD source.tar.gz ./ 

---

## RUN

- 在 **Image 打包階段（Build 期間）** 執行的。它負責把你的開發環境徹底打造好  
- 任何你在開發時需要安裝的套件（如 npm install、apt-get install、pip install），通通寫在 RUN 後面 

| ![][image37] requirements.txt 是在 上一個指令（上一層） 被處理的，對 Docker 來說，要檢查它確實「非常簡單、非常快速」  Docker 只需要確認： ![][image38] |
| :---- |

![][image39]  
---

## EXPOSE

- 寫給人類看、寫給 Docker 系統參考的**備忘錄**。它代表：「寫這份 Dockerfile 的工程師通知大家，這個 Agent 啟動後會在裡面監聽 Port 8000 喔！」 

**⚠️ 天大誤解：** EXPOSE 8000 **不等於** \-p 8000:8000。它完全沒有打通網路對應的功能。當你執行容器時，你依然**必須**手動加上 docker run \-p 8000:8000，外面的電腦才連得進去。   
![][image40]  
---

## CMD vs ENTRYPOINT 

- 兩個指令都是去 Define「當Container 開機（docker run）的那一瞬間，主要要執行的那個程式」

**\>\>**

### CMD

- 預設執行檔：隨時可被覆蓋


| e.g. docker run my-agent python test.py 以上指令，set default：開啓container 后的運行指令 此時容器開機不會執行 uvicorn，而是改執行 python test.py |
| :---- |

![][image41]

**\>\>**

### ENTRYPOINT

- 定義了容器的「本質」  
- 它不會被手動指令覆蓋，而是會把手動指令**當作參數塞在它後面**

| ![][image42] ![][image43] |
| :---- |

---

## full dockfile example

| \# 1\. 地基：輕量 Python FROM python:3.11-slim \# 2\. 客廳：切換工作目錄 WORKDIR /workspace \# 3\. 搬運依賴清單（為了善用 Docker 快取層，不輕易重新 install） COPY requirements.txt . \# 4\. 安裝套件 RUN pip install \--no-cache-dir \-r requirements.txt \# 5\. 搬運剩下的專案程式碼 (例如 main.py, agents 資料夾等) COPY . . \# 6\. 備忘錄：通知大家這隻程式聽 8000 port EXPOSE 8000 \# 7\. 開機一鍵啟動服務 CMD \["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"\]  |
| :---- |

[image32]: ../images/image32.png
[image33]: ../images/image33.png
[image34]: ../images/image34.png
[image35]: ../images/image35.png
[image36]: ../images/image36.png
[image37]: ../images/image37.png
[image38]: ../images/image38.png
[image39]: ../images/image39.png
[image40]: ../images/image40.png
[image41]: ../images/image41.png
[image42]: ../images/image42.png
[image43]: ../images/image43.png
