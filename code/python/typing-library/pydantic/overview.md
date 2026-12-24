# Pydantic

## Pydantic

**Pydantic** is a data validation and settings management library for Python. It is the "gatekeeper" for your application's data, ensuring that the information coming into your code (from a user, an API, or a database) matches the exact structure and type you expect.

- handles **request body parsing** and **automatic documentation** (Swagger).

```text
├── schemas/          # Pydantic Models (DTOs)
│   ├── user.py
│   └── token.py
├── services/          # Business Logic Layer
```

---

## Compare to .net


| Feature | C# (System.ComponentModel) | Python (Pydantic) |
| :---- | :---- | :---- |
| **Required Field** | `[Required] public string Name { get; set; }` | `name: str` |
| **String Length** | `[StringLength(10)]` | `name: str = Field(max_length=10)` |
| **Numeric Range** | `[Range(0, 100)]` | `score: int = Field(ge=0, le=100)` |
| **Email Format** | `[EmailAddress]` | `email: EmailStr` |
| **Regex** | `[RegularExpression("...")]` | `code: str = Field(pattern=r"^[A-Z]{3}$")` |

In C#, when you deserialize JSON into a class, it typically either works perfectly or throws a generic exception. Pydantic is a **parser**, not just a validator. It doesn't just check the type; it coerces it.

- **C# Example:** If you have `public int Age { get; set; }` and receive the string `"25"`, many JSON libraries will handle it, but if you receive `"abc"`, the whole process crashes.
- **Pydantic Example:** It attempts to "fix" data. If you define an `int` and get `'123'`, Pydantic converts it to the integer `123` automatically. This is much more flexible for web inputs.

---

## Code Example 1: Basic Usage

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

## Code Example 2:  Staff CRUD Schemas (Three-Model Pattern)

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
### Explanation

#### (A) class StaffBase(BaseModel):

* inherit from BaseModel (core class from Pydantic)  (like `class StaffBase : IEntity`)

  | Feature | C# / .NET | FastAPI / Pydantic |
  | :---- | :---- | :---- |
  | **Defining the Object** | `public class StaffBase { ... }` | `class StaffBase(BaseModel):` |
  | **Type Safety** | `public string Name { get; set; }` | `name: str` |
  | **Validation Logic** | `[Required]`, `[EmailAddress]` | `EmailStr`, `Field(...)` |
  | **Deserialization** | `JsonSerializer.Deserialize<T>` | Automatic via `BaseModel` |


What `BaseModel` actually does for you:

- **Automatic Parsing:** It converts incoming JSON into Python objects. If a user sends a string `"50000"`, `BaseModel` sees your type hint `float` and converts it automatically.
- **Input Validation:** It checks that all required fields are present and that the data types match. If they don't, it raises an error before your function logic even starts.
- **JSON Serialization:** It provides methods like `.model_dump()` (to turn the object into a Dictionary) or `.model_dump_json()` (to turn it into a JSON string).
- **Editor Support:** Because you've defined the structure, VS Code will give you Auto-completion (IntelliSense) for every field in that class.

#### (B)  {"id": 1, \*\*staff\_in.model\_dump()}

- Return data type \=\> **JSON Dictionary**  
- Pydantic translates the JSON Dictionary into the Python Object

**The "Response" Flow**  
1. **Dictionary:** `{"id": 1, "name": "Jason", ...}`
2. **Pydantic Object:** FastAPI automatically runs `StaffResponse(**dictionary)`. If a field is missing, you get a server error.
3. **JSON:** The Pydantic object is turned into a raw string to be sent over the internet.

| Step | Format | Example |
| :---- | :---- | :---- |
| **1. Request** | Raw JSON | `{"name": 'Jason', "salary": 50000}` |
| **2. Validation** | Pydantic Model | `name: str`, `salary: float` |
| **3. Logic** | Python Object | `staff.name` (You can now use dot notation!) |
**\~\~\~**

**model\_dump()**

- convert your validated Pydantic object back into a plain Python Dictionary

\*\*staff\_in.model\_dump()

- \*\* unpack operator  
- unpacked result  
  ```json
  {
      "id": 1,
      "name": "Jason",
      "email": "jason@tech.hk",
      "created_at": "2026-03-27...",
      "is_active": true
  }
  ```
  (the `name` and `email` fields come from the unpacked `**staff_in.model_dump()`)

If you are coming from **C# or Modern JavaScript**, this is exactly the same as the **Spread Operator ( ... )**.

- **JavaScript:** `const newStaff = { id: 1, ...staffIn, isActive: true };`

---

## Code Example 3: To DB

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
## Highlighted function

```python
data.model_dump()
```

- convert **Pydantic model** to **python dictionary**

```python
data.model_dump_json()
```

- convert Pydantic model to JSON-formatted string

```python
user_pydantic = UserResponse.model_validate(db_user)
```

- convert db model to pydantic model
