# lifespan

## lifespan

- **lifespan** is a FastAPI feature that lets you define code that runs **once at startup and once at shutdown** of the entire application — not per-request

**FastAPI will:**

* Call `lifespan(app)` when the server boots  
* Run everything **before** `yield` as startup logic  
* Run everything **after** `yield` as shutdown logic  
* Keep the app serving requests **at** the `yield`

**why never ends?**

`![][image10]`

**flow:** 

1. reach “async with lifespan(app)  
2. first yield  
3. second yield  
4. await serve\_requests\_forever() \# until shut down  
5. shut down  
6. runs remaining code (after yield)

---

### Example

**client.py**  
@asynccontextmanager  
async def checkpointer\_lifespan():  
    global \_saver  
    clean\_url \= settings.DATABASE\_URL.replace("postgresql+psycopg://", "postgresql://")  
    async with AsyncPostgresSaver.from\_conn\_string(clean\_url) as saver:  
        await saver.setup()  
        \_saver \= saver  
        yield  
        \_saver \= None

- when start up, runs til **yield**  
- when shut down, resume from **yield**

**main.py**  
@asynccontextmanager  
async def lifespan(app: FastAPI):  
    async with checkpointer\_lifespan():  
        yield

app \= FastAPI(openapi\_tags\=tags\_metadata, lifespan\=lifespan)

---

### Two yield operation

![][image11]

[image10]: ../images/image10.png
[image11]: ../images/image11.png
