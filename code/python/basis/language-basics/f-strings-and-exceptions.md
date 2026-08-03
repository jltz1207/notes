# F-Strings

## F-Strings

```python
name = "Jason"
count = 5

# Put variables inside curly braces { }
message = f"Hello {name}, you have {count} new notifications."
print(message)
```

# try & except

- know the exact error message  
```python
except Exception as e:
    raise HTTPException(status_code=500, detail=f"Server Error: {e}")
```
