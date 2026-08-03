## LifeTime (Scoped vs Transient)

### **Scoped** (default)

- async def route(db \= Depends(get\_db, use\_cache \=True)  
- async def route(db \= Depends(get\_db)

* Shares one instance across the entire HTTP request lifecycle. 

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

| One Lifecycle: Even though three different things (the `UserService`, the `PaymentService`, and the endpoint itself) asked for `get_db_session`, FastAPI only executed the `get_db_session` generator once.  Transaction Safety: Because they all shared `DB-Conn-a3f12b`, you can run a safe transaction where everything either succeeds together, or gets rolled back together.  |
| :---- |

\- \- \- \- \- \- \- \- \- \- \- \- \- \-

### Transient

- async def route(db \= Depends(get\_db, use\_cache \= False)

* Instantiates a fresh copy every single time the dependency is called. 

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

---
