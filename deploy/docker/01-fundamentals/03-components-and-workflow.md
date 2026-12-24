---
title: Docker 元件與基本流程
aliases: [Docker workflow, registry]
tags: [docker, dockerfile, image, container, registry]
created: 2026-08-04
related: ["[[01-instructions]]", "[[02-layers-and-caching]]", "[[04-distributing-images]]", "[[01-images]]"]
updated: 2026-10-30
---
# Docker 元件與基本流程

## 1. Dockerfile、Image、Container 的關係

- **Dockerfile** = 文字指令
- **Docker Image** = 可變的 snapshot
- **Docker Container** = 執行中的 process

![Docker 工作流程：Dockerfile build 成 Images；Images run 成 Containers，可 stop/start/restart，也可 commit 回 Image；Image 可 push 到 Index/Hub，也可從 Hub pull](images/docker-workflow.png)

---
## 2. 四個元件

### 2.1 Dockerfile

現成的 image 往往不完全符合需求，所以需要一個能自動產生 image 的工具。Dockerfile 就是內含建立 image 所需指令的純文字檔。

- 語法由兩部分組成：**指令（Command）+ 參數（Argument）**。
    - 例如 `FROM python:3.11-slim`：`FROM` 是指令，`python:3.11-slim` 是參數。

```dockerfile
# 1. Start with an existing base image (e.g., Python runtime)
FROM python:3.11-slim

# 2. Set the working directory inside the container space
WORKDIR /app

# 3. Copy dependencies list and run the installer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy the rest of the application source code
COPY . .

# 5. Define the exact command that runs when the container boots up
CMD ["python", "main.py"]
```

每個指令的細節見 [../03-dockerfile/01-instructions.md](../03-dockerfile/01-instructions.md)。

---
### 2.2 Docker Image

Image 是建立 container 的模板，概念類似 VM 的 snapshot。

- 裡面包含要部署的應用程式、作業系統與執行環境。
- 同一個 image 可以建立多個 container，每個 container 獨立執行、互不干擾。
    - 保證環境一致，也保證彼此隔離。

![Image 的 layer 堆疊：Kernel 與 bootfs 之上是 Alpine Linux base image，依序疊上 ADD glibc、ADD curl、ADD apache 三層 image，最上面是 writable 的 Container layer；每層記錄 ID 與 Parent ID](images/image-layer-stack.png)

- **image 是唯讀的**：container 改了檔案，只會寫進最上面的 writable layer，image 那幾層不會被改到。
- **這就是上面說的「同一個 image 可以建立多個 container，互不干擾」**：多個 container 共用下面同一疊唯讀 layer，各自只有自己的 writable layer。
- **Kernel 在 image 之外**：container 共用 host 的 kernel，這是它和 VM 的根本差別。
    - 所以開頭說的「類似 VM 的 snapshot」只對了一半：snapshot 會連作業系統的 kernel 一起包進去。

Layer 的運作方式見 [../03-dockerfile/02-layers-and-caching.md](../03-dockerfile/02-layers-and-caching.md)。

---
### 2.3 Container

**Container** 是 **image** 的一個執行中實例（live, running instance）。

- Image 是唯讀的藍圖；container 是蓋出來的房子。
- 它是輕量、隔離的環境，包含應用程式執行需要的一切：
    - code
    - runtime
    - 系統工具
    - library
    - 設定
- 同時與 host 共用 OS kernel。

![三個 container 共用同一個 Kernel：Tomcat/Java/Debian、PHP/MySQL/Ubuntu、Static Binary/Alpine](images/containers-shared-kernel.png)

---
### 2.4 Repository（倉庫）

Repository 是存放 image 的地方。

- 可以把自己做好的 image 上傳保存，也可以下載上面現成的 image。
- 分為公開與私人兩種。
- 官方最大的公開倉庫是 Docker Hub，上面有超過 15,000 個 image 可下載。

上傳與版本管理見 [../03-dockerfile/04-distributing-images.md](../03-dockerfile/04-distributing-images.md)。

---
## 3. 從 Dockerfile 到執行中的 container

三個步驟：
1. 撰寫 Dockerfile
2. 把 Dockerfile build 成 image
3. 把 image run 成 container

![Dockerfile 經 Build 變成 Docker Image，再經 Run 變成 Docker Container](images/dockerfile-build-run.png)

---
### 3.1 撰寫 `Dockerfile`

在專案根目錄建立一個名字**剛好叫 `Dockerfile`**（沒有副檔名）的檔案。

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "app.py"]
```

> 檔名不是 `Dockerfile`（例如 `Dockerfile.dev`）時，build 要用 `--file` 指定，見 [../02-cli/01-images.md](../02-cli/01-images.md)。

---
### 3.2 Build image

在專案目錄下的 terminal 執行：

```bash
docker build -t my-app:v1.0 .
```

這一步把 code 和 dependency 打包成一個不可變、多層的藍圖。

- **`-t my-app:v1.0`**：替 image 加上人類看得懂的 tag（名稱與版本）。
- **`.`**：叫 Docker 在目前目錄找 Dockerfile。

---
### 3.3 Run container

Image build 好並存在本機之後，請 Daemon 用它建立一個執行中的 container：

```bash
docker run -d -p 8080:8080 --name my-running-container my-app:v1.0
```

- **`-d`**（detached mode）：在背景執行，不佔用 terminal。
- **`-p 8080:8080`**（port forwarding）：把本機的 port `8080` 對應到 container 內的 port `8080`，瀏覽器才連得到。
- **`--name`**：替 container 取名字，不必記隨機產生的 ID。

---
### 3.4 確認狀態

```bash
docker ps
```

會列出 container 的 ID、執行時間、狀態與 port 對應，見 [../02-cli/03-container-inspection.md](../02-cli/03-container-inspection.md)。

> **改了 code 要重新 build**：image 是不可變的 snapshot，改完 code 後要重新 `docker build`，再用新的 image 起 container，修改才會生效。完整指令見 [../02-cli/01-images.md](../02-cli/01-images.md) <u>Section 1.2</u>。

---
## 4. Python 不用編譯，為什麼還要 `docker build`

### 4.1 編譯式 vs 直譯式語言

兩者的差別在於 code **什麼時候、用什麼方式**被翻譯成電腦看得懂的形式。

- **編譯式（Compiled）**：C#（.NET）、Java、C++、Go、Rust
    - 測試、部署前要先 build（compile）。
    - 例如 ASP.NET 後端不能把 `.cs` 原始碼直接丟上伺服器，要先 `dotnet build`，把幾百個檔案編譯、連結成 `.dll` 或 `.exe` 才能執行。
- **直譯式（Interpreted）**：Python、JavaScript、Ruby、PHP
    - 在 runtime 由 interpreter（`python.exe`）逐行（或逐 statement）翻譯並執行。

FastAPI 也沒有 build 步驟：
- FastAPI 是 Python 框架，Python 是直譯式語言。
- 啟動 Uvicorn 時，`python.exe` 或 Uvicorn 直接打開並讀你的 `main.py`，邊讀邊跑、即時翻譯。
- 所以開了 `--reload` 之後，在 VS Code 改一行存檔，FastAPI 就立刻生效（hot-reload）。

| Feature | Compiled Languages | Interpreted Languages |
| --- | --- | --- |
| Execution | 直接由 CPU 執行 | 透過另一個程式（interpreter） |
| Speed | 較快，翻譯事先做完 | 較慢，翻譯發生在執行期間 |
| Development | 較慢，每次修改都要重新 compile | 較快，容易邊改邊測 |
| Errors | compile 時一次全部抓出 | 執行到才一個一個出現 |
| Examples | C、C++、C#、Rust、Go | Python、JavaScript、Ruby、PHP |

---
### 4.2 Python 什麼時候會「build」

Python 檔案 build 之後會變成 **`.pyc`**。會需要 build 的原因：
1. **Python 套件裡混了 C 原始碼**
    - 在 Docker 裡 `pip install` 某些高效能套件（database driver、機器學習工具、加密套件 `bcrypt`）時，它們底層是 C 寫的。
    - 為了能在 container 內執行，安裝時會在背景自動觸發 compile，呼叫 GCC 把 C 原始碼編成 Python 認得的 binary。
    - 這也是 multi-stage build 要處理的問題，見 [../06-production/01-multi-stage-builds.md](../06-production/01-multi-stage-builds.md)。
2. **節省空間**
3. **保護智慧財產權（IP Protection）**

> 實務上一般**不會** build 成 `.pyc`。

---
### 4.3 常見做法

開發 Web API（FastAPI）、排程工具或 AI agent（LangGraph）時：
1. **寫 code 與測試時（Local）**：只用 `python.exe` 現場直譯，完全不 build，享受改完立刻生效的 hot-reload。
2. **準備上線部署時（Production）**：執行 `docker build`。
    - 讓 Docker 負責打包 Linux 作業系統、安裝固定版本的第三方套件。
    - 你寫的 `main.py`、`config.py` 保持純文字，原樣 `COPY` 進去，開機時交給 container 內的 Python interpreter 處理。

> `docker build` 不是一般意義的 build，不會產生 `.pyc`。它是把「Python 環境 + 你的 code + 設定（`.env`）+ 所有第三方套件」組裝成一個標準貨櫃（Docker image）的過程。

> [!warning]
> 原筆記把 `.env` 列為打包內容；但含密碼的 `.env` 不應 build 進 image，應在 runtime 注入，見 [../06-production/04-security-hardening.md](../06-production/04-security-hardening.md) <u>Section 3</u>。
