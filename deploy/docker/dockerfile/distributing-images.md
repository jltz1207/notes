# Distributed Images

## Tagging Strategies

![][image52]![][image53]

![][image54]

| `docker tag` 不是把舊名字「擦掉改新名字」，而是幫同一個物件「多貼一張新的姓名貼紙（別名 / Alias）」  本名 my-agent:latest 別名 jerrychang/my-langgraph-agent:v1.0.0  別名 & 本名 \=\> 都指著imageId (pointer) 兩個也能用  |
| :---- |

---

## 登入與代管平台 (Authentication & Registries)

- Image Registries

### A 公共倉庫：Docker Hub 

地表最大的 Docker 官方社區。任何人都能在上面建立公開倉庫（免費），但如果你要私有（Private）不給別人看，免費帳號通常有限額。

- default 登入到 Docker Hub

![][image55]

### B 雲端整合Registry

大型企業為了安全，絕對不會把產品放到公開的 Docker Hub。 

![][image56]

---

## Push & pull  \+ Versioning

![][image57]

| docker login  docker build \-t jerrychang/my-agent:v1.0.0 . docker push jerrychang/my-agent:v1.0.0  docker build \-t jerrychang/my-agent:v1.0.1 . (second build) docker push jerrychang/my-agent:v1.0.1   |
| :---- |

Anyone in your team:

- docker pull jerrychang/my-agent:v1.0.1

---

[image52]: ../images/image52.png
[image53]: ../images/image53.png
[image54]: ../images/image54.png
[image55]: ../images/image55.png
[image56]: ../images/image56.png
[image57]: ../images/image57.png
