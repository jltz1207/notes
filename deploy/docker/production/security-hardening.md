# Security Hardening

## 安全性硬化（Security Hardening)

- 不論是在處理企業級系統（如 HRM 系統），還是在部署關鍵的 API 服務，這三點都能有效防止駭客發動「容器逃逸」或竊取機密資料

## 1\. Overriding root execution privileges (停用 Root 權限)

❌ 預設的危險：

在預設情況下，如果你沒有在 Dockerfile 裡特別指定，Docker 容器內的所有程序都是以 root（最高管理員）身份在執行。

如果你的 FastAPI 或 C\# 應用程式存在漏洞（例如被植入木馬），駭客控制該程序後，就直接擁有了容器內的 Root 權限。配合某些系統漏洞，他們甚至能直接突圍，拿到你外面的實體伺服器（Host）的 Root 控制權。

### **🟢 安全做法：建立並切換到非特權用戶（`USER`）**

在 `Dockerfile` 中，在安裝完必要的套件後、程式啟動之前，強行切換成一個自訂的、權限極低的帳號：

![][image113]

---

## 2\. Scanning images for vulnerabilities (映像檔漏洞掃描)

### **❌ 隱形坑：**

你所引用的基礎映像檔（例如 `python:3.12`、`node:20`、甚至作業系統層 `ubuntu`），其底層的 Linux 系統套件（如 `OpenSSL`、`glibc`）可能早就藏有已知的安全漏洞（CVE）。你沒去掃描，就等於帶病上線。

### **🟢 安全做法：使用 `Trivy` 進行全方位安檢**

`Trivy` 是目前業界最主流、速度最快的開源安全掃描工具（`docker scan` 過去曾與 Snyk 合作，但目前社群更推崇 Trivy）。

你可以在 CI/CD 流程（如 GitHub Actions）中，或者在本地部署前，下一行指令直接對你的 Image 照 X 光：

![][image114]

### **📋 它會為你抓出：**

* **OS Packages 漏洞**：底層 Linux 的漏洞，並告訴你升級到哪一個版本就能修復。  
* **Language-specific 漏洞**：檢查你 `requirements.txt` 或 `package.json` 裡面的套件（例如舊版的 `requests` 或 `pydantic`）有沒有安全隱憂。

---

## **3\. Handling API keys and production secrets safely (安全處理生產機密)**

### **❌ 致命錯誤：把金鑰寫在 `Dockerfile` 裡**

絕對不要在 `Dockerfile` 裡寫類似 `ENV DATABASE_PASSWORD="super-secret"` 的程式碼！ 因為 Docker 鏡像的每一層（Layer）都是**永久保存且可被逆向工程的**。就算你後來在下一行寫 `RUN unset DATABASE_PASSWORD` 把它刪掉，駭客只要用 `docker history <image_id>` 查閱歷史紀錄，一樣能把第一層印出來的密碼看得一清二楚。

### **🟢 安全做法：運行時注入（Runtime Injection）**

機密資料（如資料庫密碼、第三方 API Keys）應該在容器啟動的那一刻（Runtime）才從外面送進去，絕對不留痕跡在 Image 本身。

* **本地開發/測試**：使用 `docker-compose.yml` 的 `env_file` 功能，將變數鎖在不進入 Git 版控的 `.env` 檔案中。

![][image115]

[image113]: ../images/image113.png
[image114]: ../images/image114.png
[image115]: ../images/image115.png
