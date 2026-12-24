---
title: File(...) 與 Form(...)
aliases: [File, Form, multipart/form-data]
tags: [python, fastapi, file-handling]
created: 2026-08-03
related: ["[[01-bytes-vs-stream]]", "[[04-file-upload-setup]]"]
---

# File(...) Form(...)

## …

`...` 是 Python 內建的 `Ellipsis` object。在 FastAPI 裡的意思是 **「這個欄位必填，沒有預設值」**。

---
## Content-Type 對應的寫法

- Content-Type: application/json → BaseModel / Body()
- Content-Type: multipart/form-data → Form() + File()
- Content-Type: application/x-www-form-urlencoded → Form()（不能有檔案）

---
### 例子

```python
@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),                     # required file field
    knowledge_base_id: str = Form(...),                # required form field
    title: str = Form(...),                            # required form field
    description: str | None = Form(None),              # optional, defaults to None
    is_public: bool = Form(False),                      # optional, defaults to False
):
```
