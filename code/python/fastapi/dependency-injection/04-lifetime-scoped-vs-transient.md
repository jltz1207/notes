---
title: Dependency lifetime：scoped 與 transient
aliases: [use_cache, scoped, transient]
tags: [python, fastapi, dependency-injection]
created: 2026-08-03
related: ["[[04-sqlalchemy-session]]", "[[02-di-concept-and-lifecycle]]", "[[03-simple-example]]"]
---

## LifeTime (Scoped vs Transient)

### **Scoped**（預設）

- `async def route(db = Depends(get_db, use_cache=True))`
- `async def route(db = Depends(get_db))`

* 整個 HTTP request 生命週期共用同一個 instance。

```text
[ HTTP Request Begins ]
              |
    ---------------------
    v                   v
[ AuthService ]     [ PaymentService ]
    |  (Needs DB)       |  (Needs DB)
    v                   v
[ get_db() -> Connection_A ]     [ (Re-uses Cached Connection_A) ]
    ---------------------
              v
       [ Run Endpoint Logic ]
              |
       [ HTTP Request Ends ]  ---> [ Connection_A.close() runs once ]
```

```python
# --- 3. Sub-dependencies that consume the DB Session ---
def get_user_service(db: DatabaseConnection = Depends(get_db_session), use_cache=True)):
    # This service performs user-related DB operations
    db.execute_query("SELECT * FROM users WHERE id = 1")
    return "User: Alice"

def get_payment_service(db: DatabaseConnection = Depends(get_db_session, use_cache=T...)):
    # This service performs payment-related DB operations
    db.execute_query("UPDATE payments SET status = 'success'")
    return "Payment: Successful"

# --- 4. The Endpoint ---
@app.get("/checkout")
def checkout(
    user = Depends(get_user_service),
    payment = Depends(get_payment_service),
    # We can even inject the DB directly into the endpoint as well!
    db: DatabaseConnection = Depends(get_db_session, use_cache=True)
):
    db.execute_query("COMMIT TRANSACTION")
    return {
        "status": "completed",
        "user": user,
        "payment": payment,
        "shared_connection_id": db.connection_id
    }
```

- **只有一個生命週期**：`UserService`、`PaymentService` 和 endpoint 本身都要求 `get_db_session`，但 FastAPI 只執行 `get_db_session` generator 一次。
- **Transaction 安全**：三者共用 `DB-Conn-a3f12b`，所以可以跑安全的 transaction：全部一起成功，或全部一起 rollback。

---
### Transient

- `async def route(db = Depends(get_db, use_cache=False))`

* 每次呼叫 dependency 都建立全新的 instance。

```text
[ HTTP Request Begins ]
              |
    ---------------------
    v                   v
[ AuthService ]     [ PaymentService ]
    |  (Needs DB)       |  (Needs DB)
    v                   v
[ get_db() -> Connection_A ]     [ get_db() -> Connection_B ]
    ---------------------
              v
       [ Run Endpoint Logic ]
              |
       [ HTTP Request Ends ]  ---> [ Connection_A AND Connection_B close ]
```
