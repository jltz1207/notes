# BuildKit features

- default 自動啟動 BuildKit 

## 1\. Parallel compile (並行編譯)

傳統的 Docker 編譯引擎非常古板，它是一個 **線性狀態機（Linear State Machine）**。它只認識一條路：從第一行指令走到最後一行，就算各個 Stage 之間毫無關聯，它也必須乖乖排隊。 

| Under BuildKit  docker build 后的第一步：根據 DockerFile畫出 DAG, Directed Acyclic Graph  計算出Stage之間的 dependency tree ![][image109] 發現「Stage 1 (前端)」與「Stage 2 (後端)」在被最終的 Stage 3 `COPY` 之前，兩者的地基（Layers）和執行路徑完全平行、互不干涉  BuildKit 會同時為 Stage 1 和 Stage 2 各自開啟獨立的執行緒（Threads）與虛擬快照空間。如果你的伺服器（如 `devapptunn1`）或開發主機是 8 核心 CPU，BuildKit 就會同時壓榨這 8 顆核心，並行下載 npm 與 pip。原本需要排隊等 5 分鐘的流程，現在因為並行，時間直接取決於最慢的那一個 Stage  |
| :---- |

---

## 2\. \--mount=type=cache (打破 Layer 的詛咒）

|  Problem  只要 `requirements.txt` 變動，Layer 1 的雜湊值（Hash）就變了。Docker 會認為接下來的所有 Layer 都是不安全的，必須重頭來過。所以 `pip` 只能悲劇地把那幾百 MB 的套件全部重新下載、GCC 重新編譯。  傳統 Docker 的悲劇：它是在找「歷史快照」  只跟 cached快照做對比 ![][image110] |
| :---- |

![][image111]

**BuildKit 在底層:**

1. 它在 主機的硬碟裡，開了一塊持久化的獨立快取資料夾。

2. 當這一行 RUN 開始執行時，BuildKit 會像插USB一樣，把這個外部資料夾臨時掛載（Mount）到容器內的 /root/.cache/pip（這是 pip 預設存放下載快取 .whl 的地方）。

3. 接下來，pip 開始運作。即使 requirements.txt 改了，Docker 沒收了 Layer 的快取，pip 現場開工時，一回頭卻發現 /root/.cache/pip 裡面早就躺著上次下載好的 99 個套件的快取檔案！

4. 於是 pip 樂呵呵地直接從隨身碟裡把這 99 個套件撈出來，只透過網路下載你新增加的那 1 個套件。

5. 指令執行完畢，BuildKit 拔掉這個隨身碟（Unmount），然後把最終的成品固化成當前的 Layer。

| When you use `--mount=type=cache`, BuildKit creates a dedicated space for those files on your host computer.  it manages them deep within Docker's internal, highly optimized subsystem.  They are inside the Linux part of the folder (the virtual machine/WSL2 system), NOT the Windows program folder where Docker Desktop is installed.  |
| :---- |

---

## 這個folder path内的,不是易失性記憶體

1. 跨越「開關機」的時間限制   
     
2. 跨越「不同專案」的空間限制（全公司共享)  
- 假設你電腦裡同時在開發好幾個不同的專案（例如：一個是 HRMIS2 系統，另一個是 AI 網站規劃工具）。只要這兩個專案的 Dockerfile 都寫了：  
- ![][image112]


3. 跨越「清理乾淨」的防禦機制   
- 執行 `docker system prune -a` 想清理硬碟空間時，Docker 會把所有沒在使用的 Container 和 Image 刪掉，**但是它預設絕對不會去動這塊 BuildKit 實體硬碟快取** 

[image109]: ../images/image109.png
[image110]: ../images/image110.png
[image111]: ../images/image111.png
[image112]: ../images/image112.png
