# Architecture (Async \+ Sync)

# Event Loop (One Thread)

### Event loop

- The **Event Loop** is the core engine, or the "beating heart," of any asynchronous program (like your FastAPI and LangGraph application). 

- the event loop is a continuous, infinite **`while True` loop** managed by Python that constantly checks for things to do, executes them, and coordinates pauses when tasks are waiting on external events (like the internet or a database). 

![][image92]\\

**Handle Request:**

**4. Handling Requests**

When a client finally hits your endpoint:

1. The event loop detects the new incoming socket connection.
2. It packages your FastAPI route handler and your LangGraph workflow into an asynchronous task object.
3. It drops that task right into its **Ready Queue** to start processing it on the next loop tick.

- it is started **the exact moment you launch your server application** and runs continuously until the server is shut down. 

---

## ONE Main Event Loop Thread

By default, **there is exactly 1 main event loop thread per application process.** 

When you boot up your FastAPI application using Uvicorn, it spins up a single process, sets up exactly **one** event loop on that process's main thread, and routes all your asynchronous endpoints through it. 

![][image94]  
![][image95]

---

## Hidden Thread Pool (ThreadPoolExecutor)

The single-threaded event loop relies entirely on **cooperative multitasking**. A task must explicitly say `await` to give up control of the thread.

However, two massive categories of operations cannot cooperate:

1. **Blocking I/O operations** that don't support async at the operating system level (like reading files from a hard drive).  
   ```python
   def blocking_io_task():
       # 1. Local File I/O: Reading a large file synchronously
       with open("large_log_file.txt", "r") as f:
           data = f.read()
   ```  
     
2. **CPU-bound operations** that require heavy math or computation, meaning the CPU is physically busy calculating and cannot pause to look for network tokens.  
   ```python
   def cpu_bound_task():
       # Calculating millions of password hashes (Intense CPU work)
       # The CPU core is trapped inside this loop for a few seconds
       counter = 0
       for i in range(10_000_000):
           hashlib.sha256(b"secure_password_string").hexdigest()
           counter += 1

       return f"Processed {counter} heavy calculations"
   ```

If you ran these directly on the main event loop thread, the entire application would lock up. To solve this, the event loop maintains a pool of actual background operating system threads and delegates these problematic tasks to them.

\- \- \- \- \- \- \- \-

1. Your code runs into `await asyncio.to_thread(heavy_task)`.  
2. The main thread reads this command and says, *"I know `heavy_task` contains code that will freeze me. I am not going to run a single line of it myself."*  
3. The main thread packages up `heavy_task` and hands it directly to an idle worker inside the **background thread pool**.  
4. **The Parallel Run:**  
   * **The Background Thread** starts executing the heavy code (the `time.sleep` or the massive `for` loop) and gets completely blocked/busy doing it.  
   * **The Main Thread** instantly walks away, stays completely free, and continues running the event loop to handle other users or read incoming Gemini tokens.  
5. **The Return:** When the background thread finishes the calculation, it alerts the event loop, and the main thread picks up the result to finish your request.

![][image98]

- not wake the thread immediately


# Thread Pools for Synchronous Code

## **The Internal Thread Pool (Multiple Threads)**

* **For:** Endpoints defined with standard `def` (blocking/synchronous code), or when explicitly using `anyio.to_thread.run_sync()`.  
* **Mechanism:** A thread pool (managed by AnyIO/Starlette, typically up to 40+ worker threads by default).  
* **Behavior:** Blocking. When a request hits a synchronous endpoint, FastAPI offloads the entire function execution to a separate worker thread from this pool. This isolates the blocking call so it **does not freeze the main async event loop thread**.

```python
from fastapi import FastAPI
import asyncio
import time

app = FastAPI()

# ---------------------------------------------------
# 1. RUNS ON THE SINGLE ASYNC EVENT LOOP THREAD
# Non-blocking: Freezes nothing. Thousands of users can hit this concurrently.
# ---------------------------------------------------
@app.get("/async-endpoint")
async def handle_async():
    await asyncio.sleep(1)  # Yields control back to the event loop thread
    return {"status": "success"}


# ---------------------------------------------------
# 2. RUNS ON A THREAD FROM THE THREAD POOL
# Blocking: Consumes 1 thread from the pool until finished, but keeps
# the main event loop free for async requests.
# ---------------------------------------------------
@app.get("/sync-endpoint")
def handle_sync():
    time.sleep(1)  # Blocks only THIS worker thread in the pool
    return {"status": "success"}
```

- “async def” : FastAPI registers and executes that function on the event loop’s main thread

# Handles Mass User

## **How FastAPI Actually Scales to Mass Users**

To handle massive concurrency safely, production architectures layer several mechanisms on top of the event loop:

![][image100]

### **A. Multi-Processing (Bypassing Python's GIL)**

Because Python has a Global Interpreter Lock (GIL), multiple threads in one Python process cannot execute Python code in parallel on separate CPU cores.

Production setups run **multiple process workers** via ASGI servers like Uvicorn or Gunicorn:

* On an 8-core CPU server, you run 8 Uvicorn worker processes.  
* Each process gets its own CPU core, Python interpreter, and dedicated event loop thread.

### **B. Internal Thread Pools for Synchronous Code**

FastAPI handles synchronous functions intelligently:

* If you define an endpoint with regular def endpoint() (without async), FastAPI automatically runs it inside an **internal Starlette thread pool** (defaulting to \~40 threads) rather than on the main event loop.  
* This prevents blocking code from halting the async event loop.

### **C. Horizontal Cluster Scaling**

To serve hundreds of millions of users, the application is containerized (Docker/Kubernetes) and scaled across dozens or hundreds of virtual servers behind a load balancer (like AWS ALB or Nginx).

[image92]: ../images/image92.png
[image94]: ../images/image94.png
[image95]: ../images/image95.png
[image98]: ../images/image98.png
[image100]: ../images/image100.png
