# Pydantic Library

---
# Pydantic Library

- from pydantic import BaseModel

---
## ScretStr

- behaves like a string  
- but if try to print() the model / convert it to a string, it shows as '\*\*\*\*\*\*\*\*\*\*'.

```python
from pydantic import BaseModel, SecretStr

class Config(BaseModel):
    api_key: SecretStr

cfg = Config(api_key="12345")
print(cfg) # api_key=SecretStr('**********')
print(cfg.api_key.get_secret_value()) # '12345'
```

---
## EmailStr

- valid email format

```python
from pydantic import BaseModel, EmailStr

class User(BaseModel):
    email: EmailStr
```

---
## PositiveInt 

```python
from pydantic import BaseModel, PositiveInt

class Profile(BaseModel):
    age: PositiveInt # 0 or -5 will raise a ValidationError
```

| Type | What it validates |
| :---- | :---- |
| `HttpUrl` | A valid URL starting with `http` or `https`. |
| `FilePath` | A string that must point to an existing file on your computer. |
| `IPvAnyAddress` | A valid IPv4 or IPv6 address. |
| `PastDatetime` | A date/time that must be in the past. |
| `FutureDatetime` | A date/time that must be in the future. |

---

## Union Types (Multiple Types)

```python
class SearchResult(BaseModel):
    # 'data' can be a single string OR a list of strings
    data: str | list[str]

    # 'description' can be a string OR None (Optional)
    description: str | None = None
```
