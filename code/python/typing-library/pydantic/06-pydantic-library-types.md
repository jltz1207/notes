---
title: Pydantic 內建型別
aliases: [SecretStr, EmailStr, PositiveInt]
tags: [python, pydantic, typing]
created: 2026-08-03
related: ["[[code/python/typing-library/pydantic/01-overview]]"]
---

# Pydantic Library

---
# Pydantic Library

- from pydantic import BaseModel

---
## SecretStr

- 用起來像字串
- 但 print() model 或轉成字串時，會顯示 '**********'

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

- 必須是有效的 email 格式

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

| 型別 | 驗證什麼 |
| :---- | :---- |
| `HttpUrl` | 有效的 URL，以 `http` 或 `https` 開頭 |
| `FilePath` | 字串必須指向電腦上存在的檔案 |
| `IPvAnyAddress` | 有效的 IPv4 或 IPv6 位址 |
| `PastDatetime` | 日期 / 時間必須在過去 |
| `FutureDatetime` | 日期 / 時間必須在未來 |

---
## Union type（多種型別）

```python
class SearchResult(BaseModel):
    # 'data' can be a single string OR a list of strings
    data: str | list[str]

    # 'description' can be a string OR None (Optional)
    description: str | None = None
```
