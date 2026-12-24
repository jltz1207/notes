---
title: Docker Engine 架構
aliases: [Docker Engine, dockerd, containerd, runc]
tags: [docker, docker-engine, architecture]
created: 2026-08-04
related: ["[[01-what-is-docker]]", "[[03-components-and-workflow]]"]
updated: 2026-10-29
---
# Docker Engine 架構

## 1. 三個核心元件

Docker Engine 由 Client、Daemon、Registry 三部分組成：

```text
[ Docker Client ]  ──( REST API )──▶  [ Docker Daemon ]  ──▶  [ Docker Registry ]
 ( You type commands )                 ( Background Engine )    ( Image Warehouse )
   e.g., `docker run`                   • Manages Containers     • Docker Hub
                                        • Manages Images         • Private Clouds
```

---
### 1.1 Docker Client（傳話者）

在 terminal 打 `docker build`、`docker run`、`docker ps` 這類 `docker` 開頭的指令時，你是在跟 Client 說話。

- **做什麼**：它本身不建立 container、不編譯 code、不存 image。
    - 它只是一層翻譯：把高階文字指令包成標準的 **REST API request**，送給背景的 engine。
- **在哪裡**：就在你本機的 terminal 上。

---
### 1.2 Docker Daemon（大腦，`dockerd`）

- 以常駐服務在背景持續執行（Linux 上通常由 systemd 管理）。
- 監聽 Client 送來的 API request。
- 收到指令後，操作 host OS 的底層資源：
    - build image
    - 配置 network bridge
    - 準備 storage volume
    - 啟動 container

---
### 1.3 Registry（Docker Hub / 私有 Registry）

存放 Docker image 的系統。

- 預設找的是 **Docker Hub**，一個大型公開 registry。
- 要的 image 不在本機時，Daemon 會連到 registry 下載。
- 公司也可以架私有 registry 存放內部專有的 code。

---
## 2. Client 和 Daemon 怎麼溝通：UNIX Domain Socket

Client 和 Daemon 之間用的是標準 **HTTP request**。

但兩者跑在同一台機器上，走公開網路送 HTTP 既沒效率也不安全，所以改走 **UNIX Domain Socket**（Windows 上是 Named Pipe）：
- 它是電腦記憶體裡的一條本機內部管道。
- Client 把 HTTP request 直接寫進管道，Daemon 從另一端立即讀出。

> 資料完全不離開本機，所以又快又安全。

---
## 3. 例子：`docker run ubuntu` 建立一個 container

1. **Client 送出 request**（由你觸發）
    - 你在 terminal 打 `docker run ubuntu`。
    - Client 把指令轉成 REST API call，送給 Daemon（`dockerd`）。
2. **Daemon 檢查本機**（內部查詢）
    - Daemon 收到「執行 ubuntu container」的 request。
    - 先查本機 cache 是否已經下載過 Ubuntu image。
3. **Daemon 從 Registry 拉 image**（只在本機沒有時）
    - Daemon 連到 Registry（Docker Hub），下載（pull）Ubuntu 的 image layer 存到本機。
4. **Daemon 建立並啟動 container**（最終執行）
    - 用 image 建立一層可寫的 container layer、設定 network、啟動 container。
    - 你的 terminal 最後連上這個執行中的 process。
