---
title: BuildKit
aliases: [BuildKit, cache mount, secret mount]
tags: [docker, buildkit, build-cache]
created: 2026-08-04
related: ["[[02-layers-and-caching]]", "[[02-minimal-base-images]]", "[[04-security-hardening]]"]
updated: 2026-10-29
---
# BuildKit

新版 Docker 預設自動啟用 BuildKit。

---
## 1. 平行編譯（Parallel Build）

傳統的 Docker build engine 是一個**線性狀態機（linear state machine）**：從第一行指令走到最後一行，就算各個 stage 之間毫無關聯，也必須排隊。

BuildKit 下，`docker build` 的第一步是根據 Dockerfile 畫出一張 **DAG（Directed Acyclic Graph，有向無環圖）**，算出 stage 之間的依賴樹：

```text
[Stage 1: 前端建置] ──▶ npm install ──▶ npm run build ──┐
                                                       ├──▶ [Stage 3: 最終 Final]
[Stage 2: 後端建置] ──▶ pip install ────────────────────┘
```

- BuildKit 發現 Stage 1（前端）與 Stage 2（後端）在被最終的 Stage 3 `COPY` 之前，layer 和執行路徑完全平行、互不干涉。
- 它會同時替 Stage 1 和 Stage 2 各開獨立的執行緒（thread）與虛擬快照空間。
- 伺服器（例如 `devapptunn1`）或開發主機是 8 核心 CPU 時，BuildKit 會同時用上這 8 顆核心，平行下載 npm 與 pip。

> 原本要排隊 5 分鐘的流程，平行後的總時間取決於最慢的那一個 stage。

---
## 2. `--mount=type=cache`：`requirements.txt` 改了也不必全部重下載

### 2.1 問題

只要 `requirements.txt` 變動，`COPY requirements.txt` 那層的 hash 就變了。

- Docker 走到 `COPY requirements.txt .` 這一行，拿新改的檔案比對歷史紀錄（layers），發現「歷史紀錄裡沒有這個版本的 `requirements.txt`」。
- Layer cache 在這裡當場斷掉（cache miss），之後的所有 layer 都必須重來（見 [../03-dockerfile/02-layers-and-caching.md](../03-dockerfile/02-layers-and-caching.md) <u>Section 4</u>）。
- 結果 `pip` 只能把那幾百 MB 的套件全部重新下載、GCC 全部重新編譯。

> 傳統 Docker cache 只會拿整層的歷史快照做比對：只多加了 1 個套件，前面 99 個也要重下載。

---
### 2.2 用法

```dockerfile
FROM python:3.11-slim
WORKDIR /app

COPY requirements.txt .

# 💡 這行就寫在 Dockerfile 裡面，此時它只是「一行劇本」
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

COPY . .
CMD ["python", "main.py"]
```

---
### 2.3 BuildKit 在底層做了什麼

1. 在 host 的硬碟裡開一塊**持久化的獨立 cache 資料夾**。
2. 這行 `RUN` 開始執行時，BuildKit 像插 USB 一樣，把這個外部資料夾臨時掛載（mount）到 container 內的 `/root/.cache/pip`（pip 預設存放下載 `.whl` cache 的地方）。
3. `pip` 開始運作。即使 `requirements.txt` 改了、Docker 沒收了 layer cache，`pip` 一看 `/root/.cache/pip`，發現上次下載好的 99 個套件 cache 檔都在。
4. `pip` 直接從 cache 撈出這 99 個套件，只透過網路下載新增的那 1 個。
5. 指令執行完畢，BuildKit 卸載（unmount）這個資料夾，再把最終成品固化成目前的 layer。

> Cache 資料夾的內容**不會**進入 image layer，所以不會讓 image 變大（推論：依步驟 5 的 unmount 順序）。

<br/>

> **Cache 資料夾在哪裡**：
>
> 用 `--mount=type=cache` 時，BuildKit 在 host 上替這些檔案建立專屬空間，由 Docker 內部的子系統管理。
>
> 在 Windows（Docker Desktop）上，它位於 Linux 那一側（虛擬機／WSL2 系統）裡，**不是**安裝 Docker Desktop 的 Windows 程式資料夾。

---
## 3. 這塊 cache 不是揮發性的

1. **跨越開關機**：重開機後 cache 還在。
2. **跨越不同專案（全公司共享）**
    - 電腦裡同時在開發好幾個專案（例如一個 HRMIS2 系統、另一個 AI 網站規劃工具）。
    - 只要兩個專案的 Dockerfile 都寫了同一個 cache target，就共用同一塊 cache：

```dockerfile
RUN --mount=type=cache,target=/root/.cache/pip
```

3. **跨越清理（原筆記說法）**
    - 原筆記：執行 `docker system prune -a` 想清空間時，Docker 會刪掉所有沒在用的 container 和 image，但預設不會動這塊 BuildKit cache。

> [!warning] 這一點可能不正確（未實測）
> 推論：`docker system prune` 執行前的確認提示會列出「unused build cache」，加 `-a` 時是「all build cache」，代表它**會**清掉 BuildKit cache。只清 build cache 可以用 `docker builder prune`。需要實測確認。
