---
title: Image 管理指令
aliases: [docker build, docker images, docker pull]
tags: [docker, cli, image]
created: 2026-08-04
related: ["[[02-container-lifecycle]]", "[[03-components-and-workflow]]", "[[04-security-hardening]]"]
updated: 2026-10-29
---
# Image 管理指令

## 1. 建立 image：`docker build`

把寫好的 code 和 Dockerfile 交給 Docker，請它做成一個 image 範本。

```bash
docker build -t pjchender/project_name .
```

- **`-t`**：定義 image 的名稱。
- **`.`**：目前目錄，告訴 Docker 去哪裡找 Dockerfile 和程式原始碼。

---
### 1.1 常用 flag

```bash
$ docker build \
  --file Dockerfile \
  --secret id=npm_token,env=NPM_TOKEN \
  --progress=plain \
  -t pjchender:vite-prod .
```

- **`\`**：換行連接字元（line continuation character），讓一條長指令分成多行寫。
- **`--file`**：Dockerfile 不叫 `Dockerfile` 時（例如 `Dockerfile.dev`），用它指定。
- **`--secret`**：安全地傳入敏感憑證（例如 npm token），避免密碼被寫死在 image 裡變成資安漏洞。
- **`--progress=plain`**：把 build 過程的詳細 log 用純文字完整印出，方便找哪一步出錯。
- **`-t pjchender:vite-prod`**：替 image 加上特定的 tag（`vite-prod`）。

---
### 1.2 改了 code 之後

Image 是不可變的，改了 code 要重新 build，再用新 image 重開 container：

```bash
# 1. 停掉並砍掉正在跑舊程式碼的容器
$ docker stop my-api-container && docker rm my-api-container

# 2. 重新 Build Image（BuildKit 會抓取你剛剛修改的新程式碼）
$ docker build -t my-image:v2 .

# 3. 用新的 Image 重新開機
$ docker run -d -p 8123:8000 --name my-api-container my-image:v2
```

---
## 2. 取得與管理 image

### 2.1 `docker pull <image_name>`

- 從 registry（例如 Docker Hub）下載 image 到本機。
- 例如 `docker pull nginx`。

---
### 2.2 `docker images`

- 列出本機所有 image，包含大小與 Image ID。
- Docker engine 會在本機劃出一塊空間，存放所有 pull 下來的官方 image 以及自己 build 出來的 image。

---
### 2.3 `docker rmi <image_id_or_name>`

- 從本機刪除 image 以釋放空間（`i` 代表 image）。
- 有 container 正在使用這個 image 時（即使 container 已停止）不能刪除。
