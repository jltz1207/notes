---
title: UploadFile 與 bytes
aliases: [UploadFile, SpooledTemporaryFile]
tags: [python, fastapi, file-handling]
created: 2026-08-03
related: ["[[04-file-upload-setup]]"]
---

# UploadFile & bytes

## FastAPI 的檔案處理

FastAPI 接收檔案有兩種方式：`bytes`（用 `File()`）和 `UploadFile`。幾乎所有情況都應該用 `UploadFile`，因為它更有效率，功能也更多。

---
### bytes

```python
@router.post("/upload", response_model=DocumentUploadResponse)
async def uploadDocument(file: UploadFile = File(...), knowledge_base_id: str = Form(...), db:Session = D
# validation by pydantic

# check bytes
# check extension, inside [pdf,docx]
try:
    metadata = {
        "knowledge_base_id": knowledge_base_id
    }
    allowed_extension = ["pdf", "md", "docx"]
    file_ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if file_ext not in allowed_extension:
        raise HTTPException(status_code=400, detail="File extension not allowed.")

    file_bytes = await file.read()
    if len(file_bytes) > 10 * 1024 * 1024: # 10 MB
        raise HTTPException(status_code=400, detail="File size is too large. Limit: 10MB.")
```

```python
from fastapi import FastAPI, File

app = FastAPI()

@app.post("/filesize/")
async def get_file_size(file: bytes = File(...)):
    # 'file' is just a standard Python bytes object here
    file_size = len(file)

    return {
        "file_size": file_size,
        "message": "File received entirely in memory!"
    }
```

---
### UploadFile

---
## 比較

- 總結：`UploadFile` 比較好，更有效率，功能更多

| 項目 | `bytes`（`File`） | `UploadFile` |
| :---- | :---- | :---- |
| **儲存** | 全部讀進記憶體 | 先放**記憶體**，超過上限後自動寫到**磁碟** |
| **檔案大小** | 大檔案可能讓 server crash（OOM） | 適合**大檔案**（影片、大的 PDF、圖片） |
| **Metadata** | 不能直接取得檔名或 content type | 容易取得**檔名**、**content-type** 等 |
| **API 風格** | 像原始資料 | 像標準的 **Python file-like object** |
