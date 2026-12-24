---
title: model_dump
aliases: [model_dump, exclude_unset]
tags: [python, pydantic]
created: 2026-08-03
related: ["[[03-field]]", "[[05-other-model-methods]]"]
---

# Model Namespace

Pydantic V2 的內建 method 都以 `model_` 開頭，避免和你自己的欄位名稱（例如 id 或 schema）衝突。

---
# model_dump()

## model_dump()（轉成 dictionary）

- 把驗證過的 model instance 轉回標準的 Python dictionary

```python
user = User(id=1, name="Alice")
data_dict = user.model_dump()
# Result: {'id': 1, 'name': 'Alice'}
```

---
### exclude_unset

- 只輸出建立時有傳入的欄位

```python
class UserProfile(BaseModel):
    username: str
    bio: str = "No bio provided"
    is_active: bool = True

# User only wants to update their username
user = UserProfile(username="coder123")

print(user.model_dump())
# {'username': 'coder123', 'bio': 'No bio provided', 'is_active': True}

print(user.model_dump(exclude_unset=True))
# {'username': 'coder123'}  <-- Perfect for database PATCH updates!
```

---
### exclude（保護隱私）

- 傳入一個 set，列出要排除的欄位名稱

```python
class UserAccount(BaseModel):
    username: str
    password_hash: str
    internal_id: int

user = UserAccount(username="alice", password_hash="secret_123", internal_id=99)

# Strip out the sensitive stuff
public_data = user.model_dump(exclude={"password_hash", "internal_id"})
# Result: {'username': 'alice'}
```

---
### include（只留需要的）

- 指定只要哪些欄位（set）

```python
# Only get the username
minimal_data = user.model_dump(include={"username"})
# Result: {'username': 'alice'}
```

---
## 巢狀過濾

### 1) 基本的巢狀過濾

- 只針對一個 user

```python
from pydantic import BaseModel

class Address(BaseModel):
    street: str
    zip_code: str

class User(BaseModel):
    name: str
    address: Address

user = User(
    name="Alice",
    address=Address(street="123 Main St", zip_code="90210")
)

# Filtering: Exclude 'zip_code' inside the 'address' field
filtered_data = user.model_dump(exclude={"address": {"zip_code"}})

print(filtered_data)
# Output: {'name': 'Alice', 'address': {'street': '123 Main St'}}
```

---
### 2) 過濾 list（`__all__` keyword）

- 用特殊的 key **{"`__all__`"}**，把 filter 套用到 list 的每個項目
- 用於 list 形式的資料

```python
class Chapter(BaseModel):
    number: int
    title: str
    text: str

class Book(BaseModel):
    title: str
    chapters: list[Chapter]

# Assume 'my_book' has 50 chapters with long text...
# We exclude 'text' from EVERY chapter in the 'chapters' list:
table_of_contents = my_book.model_dump(
    exclude={
        "chapters": {
            "__all__": {"text"}
        }
    }
)
```

---
### 3) 更深的巢狀

- company 的所有 department 的所有 employee 的 salary

```python
# Path: Company -> Departments -> Employees -> Salary
# To exclude salary from a company-wide dump:
company.model_dump(
    exclude={
        "departments": {
            "__all__": {
                "employees": {
                    "__all__": {"salary"}
                }
            }
        }
    }
)
```
