---
title: 指定 Image：tag、digest、image ID
aliases: [image tag, digest, image ID]
tags: [docker, image-tag, digest, image-id]
created: 2026-11-04
related: ["[[04-distributing-images]]", "[[02-layers-and-caching]]"]
---
# 指定 Image：tag、digest、image ID

> 本篇未實測（撰寫環境沒有 Docker），依官方文件與 image 的運作方式整理，查證日期 2026-11-04。文中的 digest 和 image ID 都是示意值。

---
## 1. Image 名稱的結構

### 1.1 四個部分與預設值

Image 的完整名稱由四部分組成：

```text
docker.io/jerrychang/my-agent:v1.0.2
└───┬───┘ └───┬────┘ └──┬───┘ └─┬──┘
registry  namespace repository tag
```

只有 repository 必填，其他三部分不寫時 Docker 會自動補上預設值：

| 部分 | 例子 | 不寫時的預設 | 決定什麼 |
|---|---|---|---|
| registry | `docker.io`、`ghcr.io` | `docker.io`（Docker Hub） | push / pull 到哪台伺服器 |
| namespace | `jerrychang` | `library`（Docker 官方 image） | 屬於哪個帳號或組織，誰有權限 push |
| repository | `my-agent` | 必填 | 專案名稱 |
| tag | `v1.0.2` | `latest` | 同一個專案的哪個版本 |

例如 Dockerfile 寫的 `FROM python:3.11-slim` 其實是縮寫：

```text
python:3.11-slim
→ docker.io/library/python:3.11-slim
```

---
**`docker build -t` 寫不同名字時，Docker 補成的完整名稱**（引自官方文件，未實測）：

```bash
docker build -t my-agent .
# → docker.io/library/my-agent:latest      只寫 repository，三個預設值全補

docker build -t my-agent:v1.0.2 .
# → docker.io/library/my-agent:v1.0.2      補 registry 和 namespace

docker build -t jerrychang/my-agent:v1.0.2 .
# → docker.io/jerrychang/my-agent:v1.0.2   只補 registry，可以 push 到自己的 Docker Hub 帳號

docker build -t ghcr.io/jerrychang/my-agent:v1.0.2 .
# → ghcr.io/jerrychang/my-agent:v1.0.2     寫了 registry，不補任何東西

docker build -t localhost:5000/my-agent:v1.0.2 .
# → localhost:5000/my-agent:v1.0.2         本機自架的 registry，可以帶 port

docker build -t my-agent:v1.0.2 -t my-agent:latest .
# → 同一個 image 同時貼上兩個 tag
```

- Docker 怎麼判斷第一段是 registry 還是 namespace：第一段含 `.` 或 `:`，或者是 `localhost`，就當成 registry。
    - `ghcr.io/...`、`localhost:5000/...`：第一段是 registry。
    - `jerrychang/...`：第一段沒有 `.` 也沒有 `:`，當成 Docker Hub 上的 namespace。
- 只有 Docker Hub 會補 `library`。寫成 `localhost:5000/my-agent` 時，namespace 就是空的。
- `docker images` 顯示的是縮寫：`docker.io/library/my-agent` 只會顯示成 `my-agent`。

<br/>

> **命名規則**（引自 Docker 官方文件，未實測）：
>
> - namespace 和 repository 只能用小寫字母、數字，以及 `.` `_` `-` 分隔符。寫 `My-Agent` 會報錯。
> - tag 最多 128 字元，可用 `A-Z a-z 0-9 _ . -`，不能以 `.` 或 `-` 開頭。

---
### 1.2 `latest` 只是預設的字串

不指定 tag 時，Docker 預設貼上 `:latest`。
- `latest` 只是一個普通的字串，**不會自動指向最新版**。
- push 了 `v1.0.1` 卻沒有另外 push `latest`，`latest` 仍然指向舊的 image（引自官方文件，未實測）。

> 發佈時該貼什麼 tag（SemVer、commit SHA、環境），見 [04-distributing-images.md](04-distributing-images.md) <u>Section 1</u>。

---
### 1.3 `-t` 只寫 tag 的陷阱

> `-t` 只寫 tag，build 會成功但名字是錯的
> `-t` 收的是整個 image 名稱：repository 必填，tag 可選。只寫版本號，Docker 會把它當成 repository（推論：依 <u>Section 1.1</u> 的補全規則，未實測）。
>
> ```bash
> docker build -t v1.0.1 .
> # → docker.io/library/v1.0.1:latest   v1.0.1 被當成 repository 名稱，tag 是 latest
>
> docker build -t :v1.0.1 .
> # → 報錯：冒號前面沒有 repository
> ```
>
> `docker tag` 也一樣，兩個參數都要寫完整名稱：`docker tag my-agent:latest my-agent:v1.0.1`。

---
### 1.4 Repository 是名稱分組，不綁定 Dockerfile

一個 repository 底下可以有多個 tag，每個 tag 各自指向一個 image：

```text
my-agent           ← repository
├── :v1.0.0  ──▶ aaa111
├── :v1.0.1  ──▶ bbb222
└── :latest  ──▶ bbb222
```

- Tag 不能單獨存在，一定屬於某個 repository，所以完整寫法是 `my-agent:v1.0.1`。
- `docker images` 每一行是一個「repository + tag」組合，同一個 repository 名稱會重複出現（示意）：

```text
REPOSITORY   TAG      IMAGE ID
my-agent     v1.0.0   aaa111
my-agent     v1.0.1   bbb222
my-agent     latest   bbb222
```

- 上面是同一個 repository 底下的三個 tag，不是三個 repository。

---
`「一個 repository 對應一份 Dockerfile」只是慣例`：

> 一般用法：同一個專案的 Dockerfile，每改一次 code 就 build 一個新版本，放進同一個 repository、換一個 tag。

- Docker 不會記錄也不會檢查 image 是哪個 Dockerfile build 的。把無關的 image tag 成 `my-agent:v9`，Docker 照樣接受。
- 官方 image 就是反例：`python:3.11-slim` 和 `python:3.11-alpine` 都在 `python` repository 裡，但分別用不同的 Dockerfile、以 Debian slim 和 Alpine 為 base build 出來。

> Repository 代表「同一個專案的 image 放在一起」，靠的是人的約定，不是 Docker 的檢查。

---
## 2. 三種指定方式

### 2.1 對照

`docker run`、`docker pull`、`docker tag`、`FROM` 要指到某個 image，只有三種寫法：

| 方式 | 例子 | 會不會變 | 有效範圍 |
|---|---|---|---|
| name:tag | `my-agent:v1.0.1` | 會，可以被重新 push 覆蓋 | 本機和 registry |
| digest | `my-agent@sha256:9f8e...` | 不會 | 本機和 registry |
| image ID | `bbb222` | 不會 | 只在本機 |

- **會不會變**：同一個寫法，明天指到的還是不是同一份內容。
- **有效範圍**：這個寫法能不能交給別人或 CI 使用。

---
### 2.2 圖解

```mermaid
flowchart LR
    T1["my-agent:v1.0.1（name:tag）"] --> D["my-agent@sha256:9f8e...（name@digest）"]
    T2["my-agent:latest（name:tag）"] --> D
    D --> I["bbb222（本機 image ID）"]
    T1 -.->|"重新 push 後移走"| D2["my-agent@sha256:7c6d...（新內容）"]
```

- 兩個 tag 可以指向同一份內容；tag 被重新 push 時會移到新內容（虛線）。
- Digest 和 image ID 都由內容決定，內容不變它們就不變。

---
### 2.3 該用哪一個

```mermaid
flowchart TD
    Q{"這個寫法要給誰用？"}
    Q -->|"只有自己這台機器：docker run bbb222"| ID["image ID"]
    Q -->|"別人或 CI 要 pull"| Q2{"內容必須永遠不變？"}
    Q2 -->|"否：docker pull my-agent:v1.0.1"| TAG["name:tag"]
    Q2 -->|"是：FROM python@sha256:3f2a..."| DIG["digest"]
    ID -.->|"⚠️ 寫進 Dockerfile 給 CI build"| X["CI 找不到這個 ID（推論）"]
```

- 日常溝通用 tag，因為人看得懂 `v1.0.1`。
- 要保證每次部署、每次 build 都是同一份內容，才用 digest。

---
## 3. name:tag

### 3.1 Tag 是會移動的標籤

Tag 是一張指向 image 的標籤，類似 pointer。

**Tag 不是什麼**：
- 不是 image 內容的一部分：同一份程式碼用不同 tag build，image 完全相同，image ID 也一樣。
- 不是 Docker 看得懂的版本號：`v1.0.2` 和 `latest` 對 Docker 都只是字串，Docker 不會比較哪個比較新。

---
**Tag 是什麼**：在一個 repository 裡，「名字 → image」的對應。

```text
my-agent:v1.0.0  ──▶  aaa111
my-agent:v1.0.1  ──▶  bbb222
my-agent:latest  ──▶  bbb222   ← 兩個 tag 可以指向同一個 image
```

- `docker build -t` 和 `docker tag` 只是多貼一張標籤，不會複製檔案，見 <u>Section 3.2</u>。
- `docker push my-agent:v1.0.1` 會上傳這個 tag 指向的 image，並在 registry 上建立同樣的對應。
- 用同一個 tag 再 push 一次，標籤會移到新 image；舊 image 還在，只是這個名字找不到它了。

> 它像 git 的 branch 名稱，不像 git tag：隨時可以移走。

---
**名字可以跨 repository**：上圖的名字都在 `my-agent` 底下，但同一個 image 也可以同時屬於多個 repository：

```text
aaa111 ◀── my-agent:latest
       ◀── my-agent:v1.0.0
       ◀── jerrychang/my-agent:v1.0.0
       ◀── ghcr.io/jerrychang/my-agent:prod
```

- 每個名字只是一個 pointer，不佔空間；官方文件沒有寫數量上限（未查證）。
- 反過來不行：一個名字同一時間只能指向一個 image。對同一個名字再 tag 或再 build，名字就移到新 image。

> 名字對 image 是多對一：很多名字可以指向同一個 image，但一個名字只能指向一個 image。

「`v1.0.2` 代表某個特定版本」能成立，靠的是團隊約定：同一個 tag 只 push 一次、不覆蓋。
- Docker 本身不會擋。
- 有些 registry 可以設定 tag 不能覆蓋，例如 AWS ECR 的 tag immutability（引自官方文件，未實測）。

---
### 3.2 `docker tag`：替 image 加別名

```bash
# 語法：docker tag [原Image] [新Image名稱:新Tag]
$ docker tag my-agent:latest jerrychang/my-agent:v1.0.0
```

`docker tag` 不是把舊名字擦掉改成新名字，而是替同一個 image 多貼一張姓名貼紙（alias），不會複製新的檔案：
- 原本的名字：`my-agent:latest`，通常是 build 時 `-t my-agent` 取的。
- 新加的名字：`jerrychang/my-agent:v1.0.0`。
- 兩個名字都是指向同一個 Image ID 的 pointer，兩個都能用。
- **兩者平等**：Docker 不記得誰先誰後。刪掉其中一個名字，只要另一個還指著，image 就還在（引自官方文件，未實測）。
- 第一個參數只是用來找到 image，也可以直接寫 image ID：`docker tag aaa111 jerrychang/my-agent:v1.0.0`，見 <u>Section 5.3</u>。

<br/>

> **1. 新名字是整串 `jerrychang/my-agent:v1.0.0`，不只是 `jerrychang/my-agent`**
>
> ```text
> jerrychang/my-agent:v1.0.0
> └─── repository ──┘ └─tag┘
> └─────── 完整名稱 ───────┘
> ```
>
> - repository 是 `jerrychang/my-agent`。
> - tag 是 `v1.0.0`。
> - 兩個合起來才是一個完整的名字，也才能指到 image。
> - 指令雖然叫 `docker tag`，參數卻要給完整名稱，不能只給 `v1.0.0`，見 <u>Section 1.3</u>。

<br/>

> **2. `jerrychang/my-agent` 和 `my-agent` 是兩個不同的 repository**
>
> 照 <u>Section 1.1</u> 補上預設值之後：
>
> ```text
> my-agent:latest             → docker.io/library/my-agent:latest
> jerrychang/my-agent:v1.0.0  → docker.io/jerrychang/my-agent:v1.0.0
> ```
>
> - namespace 是 repository 名稱的一部分，所以 `library/my-agent` 和 `jerrychang/my-agent` 雖然後半段一樣，對 Docker 來說是兩個完全不同的 repository。
> - 指令執行之後，同一個 image 有兩個名字，分別屬於兩個 repository（示意）：
>
> ```text
> REPOSITORY            TAG      IMAGE ID
> my-agent              latest   aaa111
> jerrychang/my-agent   v1.0.0   aaa111   ← ID 相同，同一個 image
> ```

<br/>

> 這就是 push 前要先 tag 的原因：`library/my-agent` 你沒有權限 push，`jerrychang/my-agent` 才是你自己帳號下的 repository。

**為什麼 push 前要先 tag**：Docker 靠名稱決定 image 要送去哪裡（預設值見 <u>Section 1.1</u>）。
- `my-agent:latest`：補上預設值是 `docker.io/library/my-agent`。`library` 只有 Docker 官方能 push，所以會被拒絕（推論：依預設值規則，未實測）。
- `jerrychang/my-agent:v1.0.0`：push 到 Docker Hub 的 `jerrychang` 帳號下。
- `ghcr.io/jerrychang/my-agent:v1.0.0`：push 到 GitHub Packages，見 [04-distributing-images.md](04-distributing-images.md) <u>Section 2.2</u>。
- `123456789012.dkr.ecr.ap-east-1.amazonaws.com/my-agent:v1.0.0`：push 到 AWS ECR，前面是 AWS 帳號 ID 加 region（示意）。

> `docker tag` 除了取別名，也是在指定 image 的目的地。

---
## 4. Digest

### 4.1 Digest 是內容的 hash，不會變

```text
jerrychang/my-agent@sha256:9f8e...
```

- Digest 是 image 內容的 hash，永遠指向同一份內容。
- Tag 可以被重新 push 覆蓋，同一個 `:v1.0.1` 之後可能指向另一個 image；digest 不會。
- Digest 存在 registry 上，任何人用同一個 digest pull，都拿到同一份內容。

> 要確保每次部署跑的是完全相同的 image，就用 digest 而不是 tag（引自官方文件，未實測）。

---
### 4.2 用 digest 固定 base image

```dockerfile
FROM python@sha256:3f2a...
```

- `python:3.11-slim` 會隨官方更新移動，今天和下個月 build 出來的 base 可能不同。
- 寫 digest 就固定在某一份內容。

查 digest 的方式（引自官方文件，未實測）：

```bash
docker images --digests          # 列表多一欄 DIGEST
docker pull python:3.11-slim     # 輸出最後有一行 Digest: sha256:...
```

---
## 5. Image ID

### 5.1 Image ID 是 build 的結果，不是輸入

Tag 只是指向 image ID 的標籤；image ID 才是 image 本身的識別（見 <u>Section 3.1</u> 的對應圖）。

- Image ID 是 `Docker 依 image 內容算出的 hash`，**不能自己指定**。
    - `docker build -t` 只決定 tag；內容一樣，ID 就一樣。

---
### 5.2 不加 `-t` 也能 build

```bash
docker build .
# 最後印出類似 writing image sha256:bbb222...
```

- 得到的 image 沒有名字，`docker images` 顯示為 `<none>:<none>`，稱為 dangling image。
- 之後用 ID 補上名字：`docker tag bbb222 jerrychang/my-agent:v1.0.0`。

---
### 5.3 本機指令用 ID 代替名字

寫 ID 前幾碼即可，只要不和其他 image 重複：

```bash
docker run bbb222
docker tag bbb222 my-agent:v1.0.1
docker rmi bbb222
```

- `docker push` 不行：push 要靠名字決定送去哪個 registry 和帳號，見 <u>Section 3.2</u>。

---
### 5.4 不要把 image ID 寫進 Dockerfile

- `Image ID 只存在自己的機器上；別人或 CI 用同一份 Dockerfile build 時找不到這個 ID。`
- 要固定 `FROM` 的版本，改用 digest，見 <u>Section 4.2</u>。
- `FROM` 能否直接寫本機 image ID，取決於 build 工具（BuildKit 設定），未查證。

> Image ID 是 build 的結果，不是輸入；要跨機器固定版本，用 digest。

---
### 5.5 查 image ID

> 本節指令引自官方文件，未實測。

**`docker images`：最常用**

```bash
docker images my-agent
```

```text
REPOSITORY   TAG      IMAGE ID       CREATED
my-agent     v1.0.1   bbb222xxxxxx   2 hours ago
my-agent     latest   bbb222xxxxxx   2 hours ago
```

- `IMAGE ID` 欄只顯示前 12 碼，已足夠給本機指令用，見 <u>Section 5.3</u>。
- 兩個 tag 的 ID 相同，代表指向同一個 image。
- `--no-trunc`：顯示完整的 `sha256:...`。
- `-q`：只印 ID，適合寫 script，例如 `docker rmi $(docker images -q my-agent)`。

**`docker inspect`：查單一個 image**

```bash
docker inspect --format '{{.Id}}' my-agent:v1.0.1
# sha256:bbb222...
```

**Build 時直接拿到 ID**

```bash
docker build .                    # 最後一行 writing image sha256:bbb222...
docker build -q .                 # 只印 ID
docker build --iidfile id.txt .   # 把 ID 寫進檔案，CI 常用
```

<br/>

> **containerd image store 下的 image ID**（未實測）：
>
> - 新版 Docker Desktop 預設改用 containerd image store。
> - 這個模式下，`IMAGE ID` 顯示的可能是 digest，而不是傳統的 config hash，ID 和 digest 可能變成同一個值。
> - 實際顯示哪一個，要在自己的環境跑一次確認。
