# default vs server\_ default

## default vs server\_ default

The core difference is where the calculation happens: default executes inside your Python application, while server\_default executes inside your database engine (SQL Server, PostgreSQL, MySQL, etc.).

### Python-side: `default` 

![][image36]

### Database-side: server\_default

![][image37]

---

## Example (Code)

![][image38]

\- \- \- \- \- \- 

### Why hybrid approach?

### **1\. 徹底消除「延遲載入（Lazy Loading）」的效能陷阱**

如果**只使用** `server_default`，當 Python 程式碼執行完 `db.commit()` 後，SQLAlchemy 在RAM中是不知道這個預設值到底是什麼的。

一旦你的程式碼嘗試讀取這個欄位（例如列印日誌，或者將其傳遞給 Pydantic 的回應模型返回給前端）：

print(new\_doc.created\_at) 

SQLAlchemy 發現本地快取為空，就會立刻**暫停目前業務，被迫向資料庫發送一條額外的、同步的 `SELECT` 查詢**來獲取這個值。

* **混合方法的優勢**：通過同時配置 Python 端的 `default=func.now()`，SQLAlchemy 會在網路請求發送**之前**，就在本地記憶體中為該欄位快取好佔位標記。當資料寫入成功後，API 可以直接從本地 RAM 讀取並返回資料，**省去了二次網路請求和資料庫 CPU 開銷**。

\- \- \- \- \- \- 

2\. 提供全方位的「資料安全氣囊」

如果只使用 Python 端的 default，你的Schema本身是沒有兜底機制的。這意味著，一旦有資料繞過你的 FastAPI 應用程式寫入資料庫，這個欄位就會變成 NULL 甚至引發報錯。

- sql insert 時，不能自動insert

\- \- \- \- \- \- 

3\. Prevent timing bugs

在處理 created\_at（建立時間）等時間戳記欄位時，初學者很容易寫出這樣的錯誤程式碼  
\# ❌ 在生產環境中非常危險  
created\_at \= mapped\_column(DateTime, default=datetime.utcnow)

---

## Flow \- Create

![][image39]

[image36]: images/image36.png
[image37]: images/image37.png
[image38]: images/image38.png
[image39]: images/image39.png
