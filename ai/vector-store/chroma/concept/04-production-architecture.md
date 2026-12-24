---
title: ChromaDB Production 架構
aliases: [client-server mode, HttpClient, distributed Chroma]
tags: [vector-store, chroma, production]
created: 2026-08-17
related: ["[[03-embedding-pipeline]]", "[[ai/vector-store/chroma/concept/00-overview]]"]
---

# Production Architecture

## Client-server mode（production 的「標準」做法）

正式的應用不會在 web server 裡用 `PersistentClient`，而是把 Chroma 跑成獨立的 service（通常是 Docker container），再用 `HttpClient` 連線。

```python
import chromadb
# Instead of a local path, you use a URL
client = chromadb.HttpClient(host="chroma-server.company.com", port=8000)
```

---
### 為什麼？

**並行（concurrency）**
- 多個使用者 / script 可以同時連到同一個 database，不會出現 "Database is Locked" 錯誤。

**Separation of concerns（資源競爭）**
- 可以給 Chroma server 更多 RAM 或更好的 GPU，不用重啟主要網站。

**Scalability**
- 流量變大時，可以把 Chroma 放在 load balancer 後面。

**安全**
- 分開之後，可以把 AI server 放在 private network 裡。
- Web server 對公開網路開放，使用者才能連到網站。
- AI server 隱藏起來，只有 web server 可以連到它。攻擊者就不能直接偷走 vector 或清空 database。

---
## 把 ChromaDB 放進 Docker

Production 需要獨立封裝的環境。官方的做法是用 Docker 執行 Chroma，確保開發和 production server 上的 Python、SQLite 和 HNSW 版本完全一樣。

**快速指令：**

```bash
docker run -d -p 8000:8000 chromadb/chroma
```

**Docker 上 production 的檢查清單：**

- **Persistent volume**：一定要 map 一個 volume（例如 `-v chroma_data:/chroma/chroma`），container 重啟時資料才不會被刪掉。
- **環境變數**：
  - `IS_PERSISTENT=TRUE`：確保資料存到磁碟。
  - `ALLOW_RESET=FALSE`：**非常重要（CRITICAL）**。避免惡意使用者呼叫 `.reset()` API 清空整個 database。

---
## 2026 的分散式架構

到 2026 年，Chroma 已發展出**分散式架構**，可以處理極大的工作量（數百萬筆記錄）。

| 部署層級 | 容量 | 技術 |
| :--- | :--- | :--- |
| **本機 / embedded** | < 1M 筆 | SQLite（單一檔案） |
| **單節點 server** | 1M - 10M 筆 | Docker + SQLite |
| **分散式（cloud）** | 10M+ 筆 | S3 / object storage + 託管的 indexing |

---
## 備份與災難復原

本機 / 單節點的 Chroma 建在 **SQLite** 上，備份策略很簡單，但一定要做：

1. **Snapshot**：定期把 `chroma.sqlite3` 檔案和 `index` 資料夾複製到安全的備份位置。
2. **Point-in-time recovery**：在分散式模式，Chroma 支援 fork 資料集。出問題時，可以退回例如 2 小時前的版本。

---
## 上 production（總結）

| 如果你在…… | 用這個架構 |
| :--- | :--- |
| **測試 / prototype** | `PersistentClient(path="./db")` |
| **小型 production 應用** | 單一 VPS 上的 **Docker container**（例如 DigitalOcean、AWS EC2） |
| **企業規模** | **Kubernetes**，後端用 S3 / object storage |
