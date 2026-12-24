# UploadFile & bytes

## Fastapi File Handling

Fastapi offers two ways to receive files: `bytes` (using `File()`) and `UploadFile`. You almost always want to use `UploadFile` because it is much more efficient and feature-rich.  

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

## Comparison

- summary: UploadFile superiors, because it is much more efficient and feature-rich


| Feature | `bytes` (`File`) | `UploadFile` |
| :---- | :---- | :---- |
| **Storage** | Read entirely into memory. | Stored in **memory** up to a limit, then automatically spilled to **disk**. |
| **File Size** | Risk of crashing the server on large files (OOM). | Great for **large files** (videos, heavy PDFs, images). |
| **Metadata** | No access to filename or content type directly. | Easy access to **filename**, **content-type**, etc. |
| **API style** | Acts like raw data. | Acts like a standard **Python file-like object**. |

---
