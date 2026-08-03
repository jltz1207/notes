# Practice

# llm (improve performance)

## Set Timeout, retries

### Flow

![][image138]

### Code

![][image139]

---

## Cache LLM Model 

- instead of create in every time

### Wrong Example

- init model again in every calls

### ![][image140]

# batch

\- executes tasks **concurrently** 

---

### **Sync `batch` vs. Async `abatch`**

* **`batch()` (Synchronous):** Uses a thread pool (`ThreadPoolExecutor`) behind the scenes to run items concurrently.  
  ![][image141]  
* **`abatch()` (Asynchronous):** Uses non-blocking `asyncio` coroutines, making it significantly lighter on memory and system resources when handling high-volume I/O-bound tasks like calling LLM APIs.

![][image142]

---

## Code

![][image143]  
---

[image138]: ../images/image138.png
[image139]: ../images/image139.png
[image140]: ../images/image140.png
[image141]: ../images/image141.png
[image142]: ../images/image142.png
[image143]: ../images/image143.png
