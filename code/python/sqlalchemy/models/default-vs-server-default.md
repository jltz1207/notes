---
title: default 與 server_default
aliases: [server_default, default]
tags: [python, sqlalchemy, model]
created: 2026-08-03
related: ["[[column-vs-mapped-column]]", "[[enum]]"]
---

# default vs server\_ default

## default vs server\_ default

The core difference is where the calculation happens: default executes inside your Python application, while server\_default executes inside your database engine (SQL Server, PostgreSQL, MySQL, etc.).

---
### Python-side: `default` 

- **How it works:** When you create an object and call `db.commit()`, SQLAlchemy evaluates the default value in Python and injects it into the `INSERT` statement sent to the database.
- **Database perspective:** The database receives a fully formed value. As far as the database is concerned, you provided that data manually.
- **Best used for:** Dynamic Python logic, generating UUIDs via Python libraries, or passing values that depend on Python state.

---
### Database-side: server\_default

- **How it works:** SQLAlchemy does *not* send a value for this column during an `INSERT` statement. Instead, it lets the table's schema definition handle it natively inside the database engine.
- **Database perspective:** The database looks at its own internal schema (e.g., `DEFAULT NOW()`), calculates the value, and writes it to the table.
- **Best used for:** High-performance database functions (like timestamps), default text flags, or tables that are modified by multiple applications outside of Python.

---
## Example (Code)

```python
# 1. Python-Side Default
# Passes a reference to the Python function. Python runs it on insert.
status: Mapped[str] = mapped_column(String, default="active")
python_uuid: Mapped[uuid.UUID] = mapped_column(default=uuid.uuid4)

# 2. Database-Side (Server) Default
# Adds "DEFAULT 'pending'" and "DEFAULT gen_random_uuid()" to the SQL table schema
role: Mapped[str] = mapped_column(String, server_default="pending")
db_uuid: Mapped[uuid.UUID] = mapped_column(server_default=func.gen_random_uuid())

# 3. Modern Hybrid Best Practice (Timestamps)
# Combining both ensures Python sees it immediately, and the DB guards it eternally
created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    default=func.now(),        # Python triggers SQL execution
    server_default=func.now()  # DB schema fallback
)
```

---
### Why hybrid approach?

---
### **1\. 徹底消除「延遲載入（Lazy Loading）」的效能陷阱**

如果**只使用** `server_default`，當 Python 程式碼執行完 `db.commit()` 後，SQLAlchemy 在RAM中是不知道這個預設值到底是什麼的。

一旦你的程式碼嘗試讀取這個欄位（例如列印日誌，或者將其傳遞給 Pydantic 的回應模型返回給前端）：

```python
print(new_doc.created_at)
```

SQLAlchemy 發現本地快取為空，就會立刻**暫停目前業務，被迫向資料庫發送一條額外的、同步的 `SELECT` 查詢**來獲取這個值。

* **混合方法的優勢**：通過同時配置 Python 端的 `default=func.now()`，SQLAlchemy 會在網路請求發送**之前**，就在本地記憶體中為該欄位快取好佔位標記。當資料寫入成功後，API 可以直接從本地 RAM 讀取並返回資料，**省去了二次網路請求和資料庫 CPU 開銷**。

\- \- \- \- \- \- 

2\. 提供全方位的「資料安全氣囊」

如果只使用 Python 端的 default，你的Schema本身是沒有兜底機制的。這意味著，一旦有資料繞過你的 FastAPI 應用程式寫入資料庫，這個欄位就會變成 NULL 甚至引發報錯。

- sql insert 時，不能自動insert

\- \- \- \- \- \- 

3\. Prevent timing bugs

在處理 created\_at（建立時間）等時間戳記欄位時，初學者很容易寫出這樣的錯誤程式碼  

```python
# ❌ 在生產環境中非常危險
created_at = mapped_column(DateTime, default=datetime.utcnow)
```

---
## Flow \- Create

**Step 1: Python Instantiation**

You create your model instance in your FastAPI code:

```python
new_doc = Document(filename="invoice.pdf")
db.add(new_doc)
```

**Step 2: Session Commit (`db.commit()`)**

When you commit, SQLAlchemy dynamically compiles the raw `INSERT` SQL statement.

- If using `default` (Python-side): SQLAlchemy executes the Python function (like `uuid.uuid4()`) right now inside your server's RAM, takes the resulting string/object, and injects it directly into the SQL payload.
- If using `server_default` (Database-side): SQLAlchemy completely leaves that column out of the SQL `INSERT` statement.

**Step 3: Database Engine Processing**

SQLAlchemy transmits the SQL payload over the network to PostgreSQL.

- For `default` columns: PostgreSQL simply receives the pre-calculated value sent by Python and writes it straight to the disk.
- For `server_default` columns: PostgreSQL notices that no value was provided for this column. It looks at its own internal table blueprint schema, runs its native internal function (like `gen_random_uuid()` or `NOW()`), and writes the generated value to disk.
