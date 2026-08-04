# CLI command

* **1.2 Essential CLI Operations**  
  * Image management: `docker pull`, `docker images`, `docker rmi`  
  * Container lifecycle: `docker run`, `docker stop`, `docker start`, `docker rm`  
  * Container inspection: `docker ps`, `docker logs`, `docker inspect`, `docker top`

## Create Image

## Create Image (docker build)

- 把寫好的程式碼和 Dockerfile 交給 Docker，請它幫你做成一個 Image 範本

## docker build \-t pjchender/project\_name . 

| \-t: define the name of the image . : mean the current directory, 告訴 Docker 去哪裡找 Dockerfile 和程式原始碼 |
| :---- |

\-

![][image22]

| \\ : 換行連接字元 (Line Continuation Character) `--file`：如果你的說明書不叫 Dockerfile（例如叫 Dockerfile.dev），可以用這個指定 `--secret`：安全地傳入敏感憑證（例如 npm token），避免密碼被寫死在 Image 裡面變成資安漏洞。  `--progress=plain`：把打包過程的詳細 log 用純文字完整印出來，方便找哪一個步驟出錯。  `-t pjchender:vite-prod`：幫 Image 加上特定的版本標籤（Tag 叫 `vite-prod`）。  |
| :---- |

## Image Management

- to get an Image (before running it)

**docker pull \<image\_name\>** 

- Downloads an image from a registry (like Docker Hub) to your local machine  
- e.g. docker pull nginx 

**docker images** 

- Lists all the images currently sitting in your local storage, along with their sizes and unique Image IDs 

**docker rmi \<image\_id\_or\_name\>** 

- Removes (deletes) an image from your local drive to free up space. (Note: The i stands for Image)  
- You cannot delete an image if a container is currently using it (even stopped). 

[image22]: ../images/image22.png
