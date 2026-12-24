---
title: Pydantic 總覽
aliases: [Pydantic, data validation]
tags: [python, pydantic]
created: 2026-08-03
related: ["[[05-other-model-methods]]", "[[06-pydantic-library-types]]"]
---

# Pydantic

## Pydantic

**Pydantic** 是 Python 的資料驗證和設定管理 library。它替應用程式把關：進入 code 的資料（來自使用者、API 或 database），必須符合你預期的結構和型別。

- 處理 **request body 的解析**和**自動產生文件**（Swagger）。

```text
├── schemas/          # Pydantic Models (DTOs)
│   ├── user.py
│   └── token.py
├── services/          # Business Logic Layer
```

---
## 和 .net 比較

| 項目 | C#（System.ComponentModel） | Python（Pydantic） |
| :---- | :---- | :---- |
| **必填欄位** | `[Required] public string Name { get; set; }` | `name: str` |
| **字串長度** | `[StringLength(10)]` | `name: str = Field(max_length=10)` |
| **數字範圍** | `[Range(0, 100)]` | `score: int = Field(ge=0, le=100)` |
| **Email 格式** | `[EmailAddress]` | `email: EmailStr` |
| **Regex** | `[RegularExpression("...")]` | `code: str = Field(pattern=r"^[A-Z]{3}$")` |

C# 把 JSON deserialize 成 class 時，通常不是完全成功，就是拋出一般的 exception。Pydantic 是 **parser**，不只是 validator：它不只檢查型別，還會轉換型別。

- **C# 的例子**：有 `public int Age { get; set; }`，收到字串 `"25"` 時，很多 JSON library 可以處理；收到 `"abc"` 時，整個流程就 crash。
- **Pydantic 的例子**：它會嘗試「修正」資料。定義 `int` 而收到 `'123'` 時，自動轉成整數 `123`。處理網頁輸入時彈性大很多。

---
## Code 範例 1：基本用法

```python
from pydantic import BaseModel, Field, EmailStr
from typing import Optional

class StaffSchema(BaseModel):
    # Required: must be between 2 and 50 characters
    name: str = Field(..., min_length=2, max_length=50)

    # Automatic email format validation
    email: EmailStr

    # Numeric validation: must be greater than 0
    salary: float = Field(gt=0, description="Monthly base salary in HKD")

    # Optional field: defaults to "General" if not provided
    department: Optional[str] = "General"

# Example Usage:
try:
    # Valid Data
    user = StaffSchema(name="Jason", email="jason@tech.hk", salary=45000)
    print(f"Validated User: {user.name} - ${user.salary}")

    # Invalid Data (This will raise a ValidationError)
    invalid_user = StaffSchema(name="J", email="not-an-email", salary=-100)
except Exception as e:
    print(f"Validation Error: {e}")
```

---
## Code 範例 2：Staff CRUD schema（三個 model 的 pattern）

```python
from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from datetime import datetime

# --- Base Logic (Shared Fields) ---
class StaffBase(BaseModel):
    name: str = Field(..., min_length=2)
    email: EmailStr
    department: str = "General"

# --- 1. Create Schema (Input) ---
class StaffCreate(StaffBase):
    password: str = Field(..., min_length=8) # Only needed during creation

# --- 2. Update Schema (Partial Input) ---
class StaffUpdate(BaseModel):
    # All fields optional so user can update only what they want
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    base_salary: Optional[float] = Field(None, gt=0)

# --- 3. Response Schema (Output) ---
class StaffResponse(StaffBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        # This allows Pydantic to read data from SQLAlchemy models (ORM)
        from_attributes = True
```

```python
@router.post("/", response_model=StaffResponse, status_code=201)
async def create_staff(staff_in: StaffCreate):
    # staff_in is validated automatically
    new_staff = {"id": 1, **staff_in.model_dump(), "created_at": datetime.now(), "is_active": True}
    return new_staff

@router.patch("/{staff_id}", response_model=StaffResponse)
async def update_staff(staff_id: int, staff_in: StaffUpdate):
    # staff_in allows partial updates (e.g., only changing the email)
    stored_data = {"id": staff_id, "name": "Jason", "email": "old@tech.com"}

    # Merge only the fields the user actually sent
    update_data = staff_in.model_dump(exclude_unset=True)
    updated_item = {**stored_data, **update_data}
    return updated_item
```

---
### 說明

#### (A) class StaffBase(BaseModel):

* 繼承 BaseModel（Pydantic 的核心 class），就像 `class StaffBase : IEntity`

  | 項目 | C# / .NET | FastAPI / Pydantic |
  | :---- | :---- | :---- |
  | **定義 object** | `public class StaffBase { ... }` | `class StaffBase(BaseModel):` |
  | **型別安全** | `public string Name { get; set; }` | `name: str` |
  | **驗證邏輯** | `[Required]`, `[EmailAddress]` | `EmailStr`, `Field(...)` |
  | **Deserialization** | `JsonSerializer.Deserialize<T>` | 由 `BaseModel` 自動處理 |

`BaseModel` 實際上做了什麼：

- **自動解析**：把收到的 JSON 轉成 Python object。使用者傳來字串 `"50000"`，`BaseModel` 看到 type hint 是 `float`，會自動轉換。
- **驗證輸入**：檢查必填欄位都在、型別都正確。不符合時，在你的 function 邏輯開始之前就拋出錯誤。
- **JSON serialization**：提供 `.model_dump()`（轉成 dictionary）和 `.model_dump_json()`（轉成 JSON 字串）等 method。
- **編輯器支援**：結構已經定義好，VS Code 可以對 class 的每個欄位提供 auto-completion（IntelliSense）。

#### (B) `{"id": 1, **staff_in.model_dump()}`

- 回傳的資料型別是 **dictionary**（JSON 形式）
- Pydantic 再把它轉成 Python object

**Response 的流程**

1. **Dictionary**：`{"id": 1, "name": "Jason", ...}`
2. **Pydantic object**：FastAPI 自動執行 `StaffResponse(**dictionary)`。少了欄位，就會出現 server error。
3. **JSON**：Pydantic object 變成純字串，透過網路送出。

| 步驟 | 格式 | 例子 |
| :---- | :---- | :---- |
| **1. Request** | 原始 JSON | `{"name": 'Jason', "salary": 50000}` |
| **2. 驗證** | Pydantic model | `name: str`, `salary: float` |
| **3. 邏輯** | Python object | `staff.name`（現在可以用 dot notation） |

**model_dump()**

- 把驗證過的 Pydantic object 轉回一般的 Python dictionary

**`**staff_in.model_dump()`**

- `**` 是 unpack operator
- 展開後的結果：

  ```json
  {
      "id": 1,
      "name": "Jason",
      "email": "jason@tech.hk",
      "created_at": "2026-03-27...",
      "is_active": true
  }
  ```

  （`name` 和 `email` 欄位來自展開的 `**staff_in.model_dump()`）

對熟悉 **C# 或現代 JavaScript** 的人來說，這和 **spread operator（ ... ）** 一樣。

- **JavaScript**：`const newStaff = { id: 1, ...staffIn, isActive: true };`

---
## Code 範例 3：寫入 DB

```python
# 1. Start with the Pydantic Input (StaffCreate)
# 2. Convert to Dictionary
data_dict = staff_in.model_dump()

# 3. Convert to SQLAlchemy Object (The Python Database Object)
db_staff = Staff(**data_dict) # Unpacking the dict into the DB Class

# 4. Save to Database
db.add(db_staff)
db.commit()
db.refresh(db_staff)

# 5. Return the DB Object (FastAPI will turn this back into Pydantic for the response)
return db_staff
```

---
## 重點 function

```python
data.model_dump()
```

- 把 **Pydantic model** 轉成 **Python dictionary**

```python
data.model_dump_json()
```

- 把 Pydantic model 轉成 JSON 格式的字串

```python
user_pydantic = UserResponse.model_validate(db_user)
```

- 把 db model 轉成 Pydantic model
