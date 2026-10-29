---
tags: [docker, registry, docker-hub, image-tag]
created: 2026-08-04
updated: 2026-10-29
---
# 發佈 Image

---
## 1. Tag 策略

Image 的完整名稱由三部分組成：

```text
範例： jerrychang / my-langgraph-agent : v1.0.2
       └─用戶名─┘   └────專案名稱────┘   └標籤┘
```

不指定 tag 時，Docker 預設貼上 `:latest`（最新版）。
- 實際生產環境**極度不推薦只用 `latest`**，因為維護的團隊根本不知道目前線上跑的是哪一天的版本。

業界通常混用三種策略：
1. **語意化版本（Semantic Versioning）**，最推薦
    - 使用 `v1.0.0`、`v1.1.2`。
    - 規則：主版本號.次版本號.修補版本號（Major.Minor.Patch）。
    - 只改了 AI agent 的一句 prompt，就從 `v1.0.0` 改成 `v1.0.1`。
2. **Git 承諾雜湊值（Git Commit SHA）**，自動化部署（CI/CD）最愛用
    - 直接拿 Git 的前 7 碼 commit ID 當 tag，例如 `:git-a1b2c3d`。
    - 這樣一有問題，就能瞬間追溯是哪一行程式碼造成的。
3. **環境區分**
    - 直接命名為 `:staging`（測試環境）或 `:prod`（正式環境）。

---
### 1.1 `docker tag`：替 image 加別名

```bash
# 語法：docker tag [原Image] [新Image名稱:新Tag]
$ docker tag my-agent:latest jerrychang/my-langgraph-agent:v1.0.0
```

`docker tag` 不是把舊名字擦掉改成新名字，而是替同一個 image 多貼一張姓名貼紙（alias），不會複製新的檔案：
- 本名：`my-agent:latest`
- 別名：`jerrychang/my-langgraph-agent:v1.0.0`
- 兩個名字都是指向同一個 Image ID 的 pointer，兩個都能用。

---
## 2. 登入與 registry

### 2.1 公共倉庫：Docker Hub

Docker 官方的最大社群。
- 任何人都能免費建立公開倉庫。
- 要私有（private）不給別人看，免費帳號通常有限額。

`docker login` 預設登入 Docker Hub：

```bash
$ docker login
```

---
### 2.2 雲端整合 registry

大型企業為了安全，不會把產品放到公開的 Docker Hub：
- **AWS ECR（Elastic Container Registry）**：伺服器架在 AWS 時，image 放這裡下載速度最快、權限控管最嚴格。
- **GitHub Packages（GHCR）**：程式碼都在 GitHub 時，可以直接和 GitHub 帳號整合。

---
## 3. Push、pull 與版本管理

```bash
docker login
docker build -t jerrychang/my-agent:v1.0.0 .
docker push jerrychang/my-agent:v1.0.0

# second build
docker build -t jerrychang/my-agent:v1.0.1 .
docker push jerrychang/my-agent:v1.0.1
```

團隊裡任何人都可以拉指定版本：

```bash
docker pull jerrychang/my-agent:v1.0.1
```

一個 repository 底下，每個 tag 指向一個實際的 image：

```text
PROJECT NAME (Repository)     VERSION (Tag)       ACTUAL BLUEPRINT (Image ID)
┌──────────────┐            ┌──────────┐        ┌───────────────────────┐
│              │──────────▶ │ :v1.0.0  │ ─────▶ │ ID: aaa111 (Old Code) │
│   my-agent   │            └──────────┘        └───────────────────────┘
│              │            ┌──────────┐        ┌───────────────────────┐
│              │──────────▶ │ :v1.0.1  │ ─────▶ │ ID: bbb222 (New Code) │
└──────────────┘            └──────────┘        └───────────────────────┘
```

> 舊版本的 image 仍然保留在 registry，新版有問題時可以直接 pull 舊 tag 回滾（推論）。
