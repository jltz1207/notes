---
title: 安全性硬化（Security Hardening）
aliases: [non-root user, Docker secrets, security hardening]
tags: [docker, security, non-root, trivy, secrets]
created: 2026-08-04
related: ["[[01-volumes]]", "[[01-multi-stage-builds]]", "[[02-env-and-depends-on]]", "[[01-images]]"]
updated: 2026-12-20
---
# 安全性硬化（Security Hardening）

不論是企業級系統（例如 HRM 系統），還是部署關鍵的 API 服務，以下三點能有效防止駭客發動「container 逃逸」或竊取機密資料：
1. 不用 root 執行
2. 掃描 image 漏洞
3. 機密在 runtime 注入

---
## 1. 停用 root 權限

### 1.1 預設的危險

Dockerfile 沒特別指定時，container 內所有 process 都以 **root**（最高管理員）身份執行。

- FastAPI 或 C# 應用程式有漏洞（例如被植入木馬），駭客控制該 process 後，就直接擁有 container 內的 root 權限。
- 配合某些系統漏洞，他們甚至能突圍，拿到外面實體伺服器（host）的 root 控制權。

---
### 1.2 做法：建立並切換到非特權使用者（`USER`）

在 Dockerfile 中，裝完必要套件後、程式啟動前，切換成自訂、權限極低的帳號：

```dockerfile
# ... 前面用 root 權限裝好 pip 或 dotnet 套件 ...

# 1. 在 Linux 系統中建立一個名為 appuser 的低權限群組與用戶
RUN addgroup -S appgroup && adduser -S appuser -G appgroup

# 2. 將專案目錄的擁有權轉交給這個新用戶
COPY --chown=appuser:appgroup . /app

# 3. 關鍵核心：切換用戶！接下來的指令和啟動後的程序，都只有平民權限
USER appuser

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

> `addgroup -S` / `adduser -S -G` 是 Alpine（BusyBox）的語法；Debian 系的 `python:3.11-slim` 參數不同（例如 `groupadd -r` / `useradd -r -g`）（推論，未實測）。

<br/>

> 改用 non-root user 之後，要寫資料的目錄（掛 named volume 的地方）也要先在 image 裡建好並 `chown`，否則 volume 屬於 root、寫不進去，見 [../04-storage-and-networking/01-volumes.md](../04-storage-and-networking/01-volumes.md) <u>Section 2.5</u>。

---
## 2. 掃描 image 漏洞

### 2.1 隱形坑

引用的 base image（例如 `python:3.12`、`node:20`、甚至作業系統層的 `ubuntu`），底層的 Linux 系統套件（如 `OpenSSL`、`glibc`）可能早就有已知漏洞（CVE）。

> 沒掃描就上線，等於帶病上線。

---
### 2.2 做法：用 Trivy 掃描

Trivy 是目前主流、速度很快的開源安全掃描工具。
- `docker scan` 過去曾與 Snyk 合作，但目前社群更推崇 Trivy。

可以放在 CI/CD 流程（如 GitHub Actions）中，或在本地部署前，用一行指令掃描 image：

```bash
trivy image loginapi:v2
```

它會抓出：
- **OS packages 漏洞**：底層 Linux 的漏洞，並告訴你升級到哪個版本能修復。
- **Language-specific 漏洞**：檢查 `requirements.txt` 或 `package.json` 裡的套件（例如舊版的 `requests` 或 `pydantic`）有沒有安全問題。

---
## 3. 安全處理 production 機密

### 3.1 致命錯誤：把金鑰寫進 Dockerfile

> [!warning]
> 絕對不要在 Dockerfile 寫 `ENV DATABASE_PASSWORD="super-secret"`。

- Image 的每一層都是**永久保存且可被逆向的**。
- 就算下一行寫 `RUN unset DATABASE_PASSWORD` 刪掉，駭客只要用 `docker history <image_id>` 查閱歷史紀錄，一樣能看到前一層的密碼。
    - 原理同 [01-multi-stage-builds.md](01-multi-stage-builds.md) <u>Section 3</u>：後面的層刪不掉前面層的內容。

---
### 3.2 做法：runtime 注入

機密（資料庫密碼、第三方 API key）應該在 container 啟動的那一刻（runtime）才從外面送進去，不在 image 本身留下痕跡。

- **本地開發／測試**：用 `docker-compose.yml` 的 `env_file`，把變數放在不進 Git 版控的 `.env` 檔案裡。

```yaml
env_file:
  - .env.prod
```

- `.env` 的用法見 [../05-compose/02-env-and-depends-on.md](../05-compose/02-env-and-depends-on.md) <u>Section 1</u>。
- Build 時需要的憑證（例如 npm token）用 `docker build --secret`，見 [../02-cli/01-images.md](../02-cli/01-images.md) <u>Section 1.1</u>。
