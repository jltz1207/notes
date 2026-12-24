---
title: Image Layer 與 Build Cache
aliases: [build cache, image layer, layer caching]
tags: [docker, dockerfile, image-layer, build-cache]
created: 2026-08-04
related: ["[[01-multi-stage-builds]]", "[[03-buildkit]]", "[[01-instructions]]", "[[03-image-references]]"]
updated: 2026-10-29
---
# Image Layer 與 Build Cache

## 1. Image 是一層一層的 layer

寫 Dockerfile 時：
- 每一個指令（`FROM`、`WORKDIR`、`COPY`、`RUN`）都會建立一個全新的**唯讀層（read-only layer）**。
- 執行 `docker build` 時，Docker 從第一行開始往下一層一層蓋；每蓋好一層，就把這層的結果像拍照一樣存進硬碟 cache。

![Container 架構：底層是 ubuntu:15.04 的四層唯讀 image layer（d3a1f33e8a5a 188.1 MB、c22013c84729 194.5 KB、d74508fb6632 1.895 KB、91e54dfb1179 0 B），最上面是一層 Thin R/W 的 container layer；手寫標註最底層來自 FROM](images/container-thin-rw-layer.png)

- 最底層（188.1 MB）來自 `FROM`。
- Image layers 都是唯讀（R/O），只有最上面那層 container layer 可寫。

---
## 2. Stack 結構

```text
┌──────────────────────────┐
│ COPY requirements.txt .  │  <--- [Stack Top] 最新、最上層
├──────────────────────────┤
│ WORKDIR /app             │
├──────────────────────────┤
│ FROM python:3.11-slim    │  <--- [Stack Bottom]
└──────────────────────────┘
```

- 由下往上堆疊。
- 每一層只記錄「與下一層的差異（diff）」。
- 是絕對的唯讀（immutable stack）：build 好之後不能改。
    - 在後面的層「刪除」檔案也無法讓它從前面的層消失，見 [../06-production/01-multi-stage-builds.md](../06-production/01-multi-stage-builds.md) <u>Section 3</u>。

---
## 3. Build cache

### 3.1 什麼是 second build

- **First build（第一次打包）**：專案剛寫好，第一次在 terminal 輸入 `$ docker build -t my-agent .`。
    - Docker 從頭開始下載 Linux、下載 Python 套件（花 3–5 分鐘），最後產出 v1.0 的 image。
- **修改 code**：測試時發現 agent 回覆的中文語氣不夠好，去 `main.py` 改了一句 prompt。
- **Second build（第二次打包）**：code 改了，原本的 image 已經過期，必須再次執行 `$ docker build -t my-agent .` 產生包含新 code 的 image。
    - 第二次（以及之後的第三、第四次…）執行打包，都叫 second build。

---
### 3.2 Docker 怎麼判斷能不能用 cache

Second build 時，Docker 會對每一層做檢查：
- **`COPY` 指令**：Docker 去你的電腦計算要複製的檔案（例如 `requirements.txt`）的內容雜湊（hash）。
    - 檔案沒改過、hash 一樣 → `Using cache`，直接拿上次蓋好的那層來用。
- **`RUN` 指令**：Docker **不看檔案**，只看兩件事：
    - 上一層是不是用 cache。
    - 這行 `RUN` 的文字有沒有改過。

只改了 `main.py` 時：

```text
┌──────────────────────────────┐
│ 🔴 NEW LAYER CREATED         │ <- Line 5: COPY . . (Because main.py changed!)
├──────────────────────────────┤
│ 🟢 REUSED OLD LAYER (Cached) │ <- Line 4: RUN pip install (NO CHANGE!)
├──────────────────────────────┤
│ 🟢 REUSED OLD LAYER (Cached) │ <- Line 3: COPY requirements.txt (NO CHANGE!)
├──────────────────────────────┤
│ 🟢 REUSED OLD LAYER (Cached) │ <- Line 2: WORKDIR /app (NO CHANGE!)
├──────────────────────────────┤
│ 🟢 REUSED OLD LAYER (Cached) │ <- Line 1: FROM python (NO CHANGE!)
└──────────────────────────────┘
```

---
## 4. Cache break：排序決定 build 速度

只要中間任何一層 cache 失效（指紋變了），**它之後的所有步驟，cache 全部連帶作廢**（雪崩效應）。

---
### 4.1 壞結構

```dockerfile
FROM python:3.11-slim
WORKDIR /app

# 1. 悲劇的起點：不管三七二十一，把所有程式碼跟套件清單一起搬進去
COPY . .

# 2. 慘劇發生：執行安裝
RUN pip install -r requirements.txt

CMD ["python", "main.py"]
```

- 改任何一行 code，`COPY . .` 這層的 hash 就變了。
- 依雪崩效應，第 2 步的 `RUN pip install` cache 直接作廢。
- Docker 每次都要重新連網、重新下載幾百 MB 的套件。

---
### 4.2 好結構

```dockerfile
FROM python:3.11-slim
WORKDIR /app

# 1. 精準打擊：只把「最不容易變動」的套件清單搬進去
COPY requirements.txt .

# 2. 秒速過關：因為 requirements.txt 幾百年才改一次，這裡 99% 會直接走快取！
RUN pip install --no-cache-dir -r requirements.txt

# 3. 殘局處理：最後才把「天天在變」的原始碼搬進去
COPY . .

CMD ["python", "main.py"]
```

只改了 `main.py` 時：
1. `requirements.txt` 沒變 → Using cache!（0.0 秒）
2. 上一層過關，且指令沒變 → Using cache!（0.0 秒，跳過漫長的安裝）
3. `main.py` 變了 → cache 在這裡才失效，重新複製檔案（0.1 秒）

> 把最少變動的放上面、最常變動的放下面。

`requirements.txt` 本身改了時，即使上面排好順序，`pip install` 仍要全部重下載；BuildKit 的 `--mount=type=cache` 解決這個問題，見 [../06-production/03-buildkit.md](../06-production/03-buildkit.md) <u>Section 2</u>。

---
## 5. `docker history`：看整個 layer stack

```bash
$ docker history <your_image_name_or_id>
```

對剛剛最佳化好的 Python image 執行，會看到類似的歷史（示意，非實測）：

```text
IMAGE          CREATED        CREATED BY                                      SIZE
c1b2a3f4e5d6   2 min ago      CMD ["python" "main.py"]                        0B
<missing>      2 min ago      COPY . .                                        1.2MB
<missing>      2 min ago      RUN /bin/sh -c pip install --no-cache-dir...    120MB
<missing>      5 min ago      COPY requirements.txt .                         150B
<missing>      3 months ago   /bin/sh -c #(nop) WORKDIR /app                  0B
<missing>      3 months ago   /bin/sh -c #(nop)  CMD ["python3"]              0B
<missing>      3 months ago   /bin/sh -c #(nop)  BASE python:3.11-slim...     100MB
```

- 發生 cache miss 的那一層（以及之後的層）會變成新的 layer。
- 最下面三行來自 base image（3 months ago），上面四行是你的 Dockerfile 加的。
