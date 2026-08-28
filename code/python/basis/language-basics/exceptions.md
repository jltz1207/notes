
# try & except

- know the exact error message  
```python
except Exception as e:
    raise HTTPException(status_code=500, detail=f"Server Error: {e}")
```
