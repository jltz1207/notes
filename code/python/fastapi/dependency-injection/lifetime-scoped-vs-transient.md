## LifeTime (Scoped vs Transient)

### **Scoped** (default)

- async def route(db \= Depends(get\_db, use\_cache \=True)  
- async def route(db \= Depends(get\_db)

* Shares one instance across the entire HTTP request lifecycle. 

![][image18]

| ![][image19] One Lifecycle: Even though three different things (the `UserService`, the `PaymentService`, and the endpoint itself) asked for `get_db_session`, FastAPI only executed the `get_db_session` generator once.  Transaction Safety: Because they all shared `DB-Conn-a3f12b`, you can run a safe transaction where everything either succeeds together, or gets rolled back together.  |
| :---- |

\- \- \- \- \- \- \- \- \- \- \- \- \- \-

### Transient

- async def route(db \= Depends(get\_db, use\_cache \= False)

* Instantiates a fresh copy every single time the dependency is called. 

![][image20]

---

[image18]: ../images/image18.png
[image19]: ../images/image19.png
[image20]: ../images/image20.png
