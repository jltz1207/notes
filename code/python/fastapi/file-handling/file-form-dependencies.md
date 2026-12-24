# File(...) Form(...)

## …

The `...` is Python's built-in `Ellipsis` object — it's FastAPI's way of saying **"this field is required, no default."** 

---

Content-Type: application/json → BaseModel / Body()   
Content-Type: multipart/form-data → Form() \+ File()   
Content-Type: application/x-www-form-urlencoded → Form() (no files) 

---
### Example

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
