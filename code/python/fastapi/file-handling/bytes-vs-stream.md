# Bytes vs Stream

## Bytes vs Stream

### Bytes

- In-Memory  
* The entire payload is transferred and loaded into the server's RAM before your code can even start interacting with it.


- Use **Bytes** when the data is small, and you need to inspect, modify, or pass the *whole* thing around instantly (like a small JSON string or a user avatar) 

\[ Client \] \====( Entire 100MB File )====\> \[ Server RAM \] \====\> \[ Your Code Processes It \] 

```python
# The 'data' variable holds all 50 Megabytes right now
@app.post("/bytes")
async def process_bytes(data: bytes = File(...)):
    print(type(data)) # <class 'bytes'>
    return {"length": len(data)}
```

---

### Stream

- chunked/Flowing  
* The data is broken into tiny, manageable pieces (chunks). Your code starts processing the first chunk while the second chunk is still traveling over the network.


- Use a **Stream** whenever you are dealing with files of unknown sizes, large assets (videos, audio, heavy PDFs), or real-time data data feeds.   
  


\[ Client \] \===(chunk 3)=== (chunk 2)=== (chunk 1)===\> \[ Your Code Processes Chunk 1 \]  
                                                    				  \[ Server RAM stays empty/low \]

```python
@app.post("/stream")
async def process_stream(file: UploadFile = File(...)):
    # We read 1024 bytes (1 KB) at a time, keeping RAM footprint tiny
    while chunk := await file.read(1024):
        process_chunk_logic(chunk)

    await file.close()
```

---

## Comparison

| Feature | Bytes (`File()`) | Stream (`UploadFile` / Buffers) |
| :---- | :---- | :---- |
| **Memory Blueprint** | High & Spiky. Takes up RAM equal to the exact size of the data. | Low & Flat. Only takes up enough RAM to hold the current chunk. |
| **Processing Start** | Delayed. You must wait for the *entire* transfer to finish. | Immediate. You can process data as soon as the first chunk arrives. |
| **Size Limitations** | Strict. Limited by your server's available hardware RAM. | Infinite. Can handle gigabytes or terabytes of data effortlessly. |
| **Data Type** | A static immutable/mutable sequence of integers (0-255). | An active, open connection/pointer you read from over time. |

---

## Handling 

- two ways to access blob

---
## (A) Bytes

- raw binary data  
- used up ram

- **Option A: `await file.read()`**
  - **The Return Object:** `<class 'bytes'>`
  - **What it is:** A raw, immutable sequence of binary data.
  - **Analogy:** It is like a **frozen ice block**. The data is all there, but it is "frozen" in memory. You cannot "seek" (move back and forth) through it without re-processing it.
  - **Code Example:**

```python
contents = await file.read()
print(type(contents)) # Output: <class 'bytes'>
print(len(contents))  # Output: 1048576 (if the file is 1MB)
```

—

---
## (B) File-like object

- handle/pointer to the data

- **The Return Object:** `<class 'tempfile.SpooledTemporaryFile'>` (or a `_io.BytesIO` wrapper).
  - **What it is:** A File-Like Object. It is a "pointer" or a "handle" to the data.
  - **Analogy:** It is like a **running faucet**. The data isn't all in the bucket (RAM) yet; the object just knows how to "pour" the data out when you ask for it.
  - **Key Capabilities:** It has methods like `.read()`, `.write()`, and critically `.seek()`.
  - **Code Example:**

```python
file_handle = file.file
print(type(file_handle)) # Output: <class 'tempfile.SpooledTemporaryFile'>
# You can move the 'playhead' to the start of the file
file_handle.seek(0)
```

---
