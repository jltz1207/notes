---
title: Multi-Stage Build
aliases: [multi-stage build, COPY --from]
tags: [docker, dockerfile, multi-stage-build, image-size]
created: 2026-08-04
related: ["[[02-layers-and-caching]]", "[[02-minimal-base-images]]"]
updated: 2026-10-29
---
# Multi-Stage Build

## 1. 問題：編譯工具留在最終 image

開發 Python 或 LangGraph agent 時，有些套件需要編譯 C/C++（或是機器學習相關工具），系統必須先裝 `gcc`、`g++`、`make`、`git` 等幾百 MB 的編譯工具。

- `gcc`：用來 compile C 語言的 code（因為有些套件是用 C 寫的）。

單階段（single stage）的寫法：

```dockerfile
# ❌ 傳統寫法：單階段 Dockerfile
FROM python:3.11

# 為了安裝某些需要編譯的 Python 套件（例如：uWSGI, bcrypt, cryptography 等），必須裝一堆工具
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .

# 在這一步，gcc 和 make 會瘋狂運作，編譯出我們要的套件
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["python", "main.py"]
```

- **直接打包**：這些編譯工具會一起留在最終 image，體積可能飆到 1.5 GB。
- **正式環境的災難**：真正執行程式時根本不需要 `gcc` 或 `git`。
    - 留在線上不只浪費硬碟和頻寬，也等於幫駭客準備好完美的「現場編譯攻擊工具」。

---
### 1.1 什麼時候需要裝 `gcc`

完整版 image（例如 `python:3.11`）已經預裝 `gcc`、`g++`、`make`、`git` 等全套編譯工具，但要約 1GB（大缺點）。

要不要另外裝 `gcc`，看 build 時有沒有這些錯誤訊息：
- 🔴 `error: command 'gcc' failed with exit status 1`
- 🔴 `ERROR: Failed building wheel for <套件名稱>`
- 🔴 `xcrun: error: invalid active developer path`，或提示缺少 `cc`、`x86_64-linux-gnu-gcc`
- 🔴 `sh: gcc: not found`

---
## 2. 解法：兩個 stage

- **第一個 stage（builder，重型工廠）**：用配備齊全的重型環境（例如 `python:3.11` 全功能版），裝好 `gcc`，把所有套件下載並編譯成 `.whl` 或 binary。
- **第二個 stage（final，極簡毛胚屋）**：換一個全新、乾淨的極小 image，用一句 `COPY --from=builder` **只把第一階段編好的成品搬過來**。
    - 工廠裡那些幾百 MB 的廢料和編譯工具全部丟棄。

細節：
- `COPY` 完之後，builder stage 就被丟棄。
- 每個 stage 裡各自有很多 image layer：

```dockerfile
# ======= 代表這是一個獨立的 Stage (Builder) =======
FROM python:3.11 AS builder     # 📂 Layer A：標準系統底座（約 800MB）
WORKDIR /app                    # ⚙️（這行不佔空間，只改 Metadata）
COPY requirements.txt .         # 📂 Layer B：把點餐單拷貝進來（約 1KB）
RUN pip install -r req.txt      # 📂 Layer C：瘋狂下載、編譯並安裝套件（約 400MB）
```

---
### 2.1 完整 Dockerfile

```dockerfile
# ==========================================
# 🔥 第一階段：真正的「重型編譯工廠」（命名為 builder）
# ==========================================
FROM python:3.11 AS builder

# 裝上所有編譯需要的重裝武器
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY requirements.txt .

# 💡 核心特技：不要直接裝在系統裡，而是指定裝到一個叫 /build/wheels 的獨立資料夾
# 把所有套件（包括需要 C++ 編譯的）全部打包成純粹的二進位 .whl 檔
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /build/wheels -r requirements.txt

# ==========================================
# 🚀 第二階段：真正的「極簡防空洞」（正式上線環境）
# ==========================================
# 改用 slim（精簡版），裡面沒有 gcc，沒有 git，乾乾淨淨，只有最基礎的 Python 運行環境
FROM python:3.11-slim

WORKDIR /app

# 🌟 世紀大搬家：從前面那個叫 "builder" 的工廠裡，把編譯好的 whl 成品偷渡過來
COPY --from=builder /build/wheels /app/wheels
COPY --from=builder /build/requirements.txt .

# 因為這時候拿到的都是已經「編譯好的成品（Wheels）」，不需要 gcc 了！
# 直接在本地秒速安裝，裝完立刻把 /app/wheels 資料夾刪除
RUN pip install --no-cache-dir --no-index --find-links=/app/wheels -r requirements.txt \
    && rm -rf /app/wheels

# 把你的 Python 原始碼（如 LangGraph 的 main.py）複製進來
COPY . .

# 檢查一下：這個環境裡完全沒有 gcc，駭客進來也無法編譯任何東西
CMD ["python", "main.py"]
```

- `pip wheel`：只「打包成 `.whl`」，不安裝。
- `--no-index --find-links=/app/wheels`：安裝時不上網，只從本地的 wheel 資料夾找。

> 第二階段的 `rm -rf /app/wheels` 和 `COPY --from=builder` 不在同一層；依 <u>Section 3</u> 的 whiteout 機制，這些 wheel 仍會留在 `COPY` 那一層佔空間（推論，未實測）。要真正省掉，可以改用 `RUN --mount=type=bind,from=builder,...` 直接掛載安裝（未實測）。

---
## 3. 為什麼不在同一個 stage 裝完再刪

```dockerfile
# ❌ 嘗試在同一個環境 Build 完再刪除
FROM python:3.11-slim

RUN apt-get update && apt-get install -y gcc     # 📂 Layer 1：裝了 gcc（+300MB）
RUN pip install -r requirements.txt              # 📂 Layer 2：編譯套件（+50MB）
RUN apt-get purge -y gcc && apt-get autoremove   # 📂 Layer 3：【宣稱】刪除 gcc（-300MB？）
```

原因在 layered file system（見 [../03-dockerfile/02-layers-and-caching.md](../03-dockerfile/02-layers-and-caching.md) <u>Section 2</u>）：
- Layer 是唯讀的。Layer 3 的「刪除」，本質上只是在 `gcc` 檔案上面貼一張隱形貼紙（**whiteout file**），告訴系統「以後使用者來看時，假裝看不到這個檔案」。
- Image 打包推上伺服器（例如 `devapptunn1`）時，Docker 會把 Layer 1、2、3 全部帶走。
- 最終容量：`100MB（底座）+ 300MB（活在 Layer 1 的 gcc）+ 50MB（套件）= 450 MB`

---
### 3.1 為什麼兩個 stage 能解決

```dockerfile
# ==== STAGE 1：第一塊獨立的千層蛋糕（Builder）====
FROM python:3.11 AS builder
RUN apt-get install -y gcc     # 🍰 這裡有 gcc 的肥胖 Layer（+300MB）
RUN pip wheel ...              # 🍰 這裡產生了套件成果（+50MB）

# ==== STAGE 2：第二塊全新、乾淨的千層蛋糕（Final）====
FROM python:3.11-slim          # 🎯 另起爐灶！這是一個完全獨立、只有 100MB 的地基
COPY --from=builder ...        # 🎯 伸手去 Stage 1 的硬碟「只拿走 50MB」
```

- Final stage 是從一個全新的 `FROM` 開始的另一疊 layer，`gcc` 那層從來不在這一疊裡。
- 最終 image 只有 `100MB（slim 底座）+ 50MB（套件成果）`。

> 刪除不能讓 layer 變小；只有「從沒放進最終那疊 layer」才不佔空間。
