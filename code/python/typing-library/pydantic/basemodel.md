# BaseModel

## BaseModel

```python
from pydantic import BaseModel

class User(BaseModel):
    id: int
    name: str
    is_active: bool = True  # Default value
```

- define a class that inherits from BaseModel  
- is the foundation of everything in Pydantic.

---
## Powerful

1. **data validation**  
     
2. **Type Coercion**: If you pass id="123" (a string), Pydantic is smart enough to convert it to the integer 123\.  
   ```python
   # Pydantic handles all of these automatically:
   s = Settings(volume="11", debug_mode="yes")
   # Result: volume=11, debug_mode=True
   ```

---
## Life Cycle (from raw input to validated object)

- **Parsing:** It takes your input (like a dictionary or JSON).
- **Coercion:** It attempts to "coerce" types (e.g., turning the string `"10"` into the integer `10`).
- **Validation:** It checks if the data meets constraints (e.g., `min_length` or custom validators).
- **Construction:** If everything passes, it creates the object instance. If not, it raises a `ValidationError` immediately.
