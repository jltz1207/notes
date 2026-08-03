# File(...) Form(...)

## …

The `...` is Python's built-in `Ellipsis` object — it's FastAPI's way of saying **"this field is required, no default."** 

---

Content-Type: application/json → BaseModel / Body()   
Content-Type: multipart/form-data → Form() \+ File()   
Content-Type: application/x-www-form-urlencoded → Form() (no files) 

### Example

![][image74]

[image74]: ../images/image74.png
