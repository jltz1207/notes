# Docker Component

## Relationship

- between Dockerfile, Image, Container

![][image9]

---

## Dockerfile

市面上的現成映像檔往往無法完全符合需求，因此需要一種能自動生成映像檔的工具。Dockerfile 就是這樣一種簡單的文本檔案，內含建立映像檔所需的指令

- Dockerfile 的語法主要由兩部分組成：命令（Command）與參數（Argument）。  
- 以下為一個簡單的 Dockerfile 範例示意：命令語法 \+ 參數設定（Command \+ Argument）  
- 以這張圖來說，From 是命令式，而 nginx 是選擇參數。

![][image10]

---

## Docker Image

Docker 映像檔是用來創建容器的模板，可以視為類似虛擬機快照（snapshot）的概念。映像檔內包含了開發者所需部署的應用程式、作業系統及相關執行環境。

開發者可利用**映像檔**建立多個**容器**，每個容器中的應用程式皆獨立運行，互不干擾，確保環境的一致性與隔離性。

![][image11]

---

## Container

A **Docker Container** is a live, running instance of a **Docker Image**.

If the image is a read-only blueprint, the container is the physical house. It is a lightweight, isolated environment that contains everything your application needs to execute (code, runtime, system tools, libraries, and settings) while sharing the host machine's operating system kernel.

![][image12]

---

## Repository（倉庫）

Repository 是儲存映像檔的地方，使用者可以將自己完成的映像檔上傳至倉庫上儲存，倉庫上也有許多現成的映像檔供用戶存取，倉儲的種類被分為公開與私人兩種。

目前官方最大的公開倉庫是 Docker Hub。在上面儲存了超過 15,000 個映像檔供使用者下載。

![][image13]

---

## Implementation Steps

![][image14]

### 1\. Write your `Dockerfile` 

Create a file named exactly `Dockerfile` (no file extension) in the root of your project directory. 

![][image15]

### 2\. Build the Image (from Dockerfile)

Open your terminal inside that project directory and run the compile command. This packs all your code and dependencies together into an immutable, multi-layered blueprint. 

![][image16]

- **\-t my-app:v1.0** Applies a human-readable tag (name and version) to the image.  
- **.** Tells Docker to look for the Dockerfile inside the current directory.

### 3\. Create the Container (by running the Image)

Now that the image is built and saved locally on your hard drive, tell the Docker Daemon to instantiate a live container process out of it. 

![][image17]

- `-d` (Detached mode): Runs the container silently in the background so it doesn't hijack your terminal line.  
- `-p 8080:8080` (Port Forwarding): Maps port `8080` of your physical laptop to port `8080` inside the isolated container so you can visit your app via a browser.  
- `--name`: Assigns a custom nickname to the container so you don't have to memorize a random string ID.

### 4\. Verify and Inspect

You can check if your new container is running properly by querying the daemon engine

![][image18]

- This prints out a clean runtime manifest showing the container's active ID, its uptime status, port routing variables, and its operating system tracking allocations. 

[image9]: ../images/image9.png
[image10]: ../images/image10.png
[image11]: ../images/image11.png
[image12]: ../images/image12.png
[image13]: ../images/image13.png
[image14]: ../images/image14.png
[image15]: ../images/image15.png
[image16]: ../images/image16.png
[image17]: ../images/image17.png
[image18]: ../images/image18.png
