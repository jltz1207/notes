---
title: Bytes 與 stream
aliases: [bytes vs stream]
tags: [python, fastapi, file-handling]
created: 2026-08-03
related: ["[[03-file-form-dependencies]]"]
---

# Bytes vs Stream

## Bytes vs Stream

### Bytes

- 放在記憶體裡
* 整個內容先傳完、載入 server 的 RAM，你的 code 才能開始處理。

- 資料很小，而且需要立刻檢查、修改或傳遞*整份*內容時用 **bytes**（例如小的 JSON 字串或使用者頭像）

```text
[ Client ] ====( Entire 100MB File )====> [ Server RAM ] ====> [ Your Code Processes It ]
```

```python
# The 'data' variable holds all 50 Megabytes right now
@app.post("/bytes")
async def process_bytes(data: bytes = File(...)):
    print(type(data)) # <class 'bytes'>
    return {"length": len(data)}
```

---
### Stream

- 分段（chunked）傳送
* 資料拆成很小的 chunk。第二個 chunk 還在網路上傳時，你的 code 已經開始處理第一個。

- 檔案大小不明、檔案很大（影片、音訊、大的 PDF），或即時的資料來源，就用 **stream**

```text
[ Client ] ===(chunk 3)=== (chunk 2)=== (chunk 1)===> [ Your Code Processes Chunk 1 ]
                                                      [ Server RAM stays empty/low ]
```

```python
@app.post("/stream")
async def process_stream(file: UploadFile = File(...)):
    # We read 1024 bytes (1 KB) at a time, keeping RAM footprint tiny
    while chunk := await file.read(1024):
        process_chunk_logic(chunk)

    await file.close()
```

---
## 比較

| 項目 | Bytes（`File()`） | Stream（`UploadFile` / buffer） |
| :---- | :---- | :---- |
| **記憶體用量** | 高，會突然飆升。佔用的 RAM 和資料大小一樣 | 低而平穩。只佔用放得下目前 chunk 的 RAM |
| **開始處理的時間** | 較晚，要等*整份*傳完 | 立刻，第一個 chunk 到了就能處理 |
| **大小限制** | 嚴格，受 server 可用的 RAM 限制 | 沒有上限，可以處理 GB 或 TB 級的資料 |
| **資料型別** | 一串固定的整數（0-255），immutable 或 mutable | 開著的連線 / pointer，隨時間逐步讀取 |

---
## 處理方式

- 存取 blob 有兩種方式

---
## (A) Bytes

- 原始的二進位資料
- 會佔用 RAM

- **做法 A：`await file.read()`**
  - **回傳的 object**：`<class 'bytes'>`
  - **是什麼**：一串原始、immutable 的二進位資料。
  - **特性**：資料全部都在記憶體裡，不能用 seek 前後移動，要重新處理才行。
  - **Code 範例**：

```python
contents = await file.read()
print(type(contents)) # Output: <class 'bytes'>
print(len(contents))  # Output: 1048576 (if the file is 1MB)
```

---
## (B) File-like object

- 指向資料的 handle / pointer

- **回傳的 object**：`<class 'tempfile.SpooledTemporaryFile'>`（或 `_io.BytesIO` wrapper）。
  - **是什麼**：file-like object，也就是指向資料的 pointer 或 handle。
  - **特性**：資料還沒有全部放進 RAM，你要求時它才讀出來。
  - **主要功能**：有 `.read()`、`.write()`，以及很重要的 `.seek()`。
  - **Code 範例**：

```python
file_handle = file.file
print(type(file_handle)) # Output: <class 'tempfile.SpooledTemporaryFile'>
# You can move the 'playhead' to the start of the file
file_handle.seek(0)
```
