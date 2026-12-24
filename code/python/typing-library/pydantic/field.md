# Field

## Summary of `Field` Capabilities 

| Category | Arguments | Use Case |
| :---- | :---- | :---- |
| **Numbers** | gt, lt, ge, le, multiple\_of | Prices, ages, counts |
| **Strings** | min\_length, max\_length, pattern | Usernames, codes, IDs |
| **Metadata** | title, description, examples | Documentation, UI generation |
| **Mapping** | alias, validation\_alias | Consuming non-Pythonic APIs |
| **Secrets** | exclude | Hiding passwords/tokens |

---

## Numeric Constraints

When dealing with numbers, you often need to define ranges. `Field` provides several shorthand arguments for this:

- `gt` / `ge`: Greater than / Greater than or equal to.
- `lt` / `le`: Less than / Less than or equal to.
- `multiple_of`: Ensures the number is divisible by a specific value.

```python
from pydantic import BaseModel, Field

class InventoryItem(BaseModel):
    quantity: int = Field(ge=0, le=1000)
    price: float = Field(gt=0)
    batch_number: int = Field(multiple_of=10)
```

---

## String Constraints 

Strings are the most common source of "messy" data. `Field` helps you enforce formatting without writing custom regex every time (though you can do that too).

- `min_length` / `max_length`: Self-explanatory.
- `pattern`: Takes a Regular Expression (Regex) to enforce specific formats (like a hex code or a specific ID format).

```python
class Profile(BaseModel):
    username: str = Field(min_length=3, max_length=15)
    hex_color: str = Field(pattern=r"^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$")
```

---

## Metadata and Documentation 

- adding extra context to your data  
- other tools (like FastAPI or documentation generators) use it to explain to humans (and other developers) what that data actually represents

- `title` / `description`: Adds human-readable context to the field.
- `examples`: Provides a list of example values for API documentation.
- `alias`: This is a lifesaver when your Python code uses `snake_case` but the API you're consuming uses `camelCase`.

---
### Code Example

```python
from pydantic import BaseModel, Field

class APIResponse(BaseModel):
    status_code: int = Field(
        title="HTTP Status Code",
        description="The standard web status code for the response",
        examples=[200, 404, 500]
    )
    payload: dict = Field(
        description="The actual data returned from the database",
        deprecated=True # Signals to others to stop using this field
    )
```

```python
first_name: str = Field(alias="FirstName")
```

**Extra Custom Metadata (json\_schema\_extra)**

- If the standard fields (title, description, examples) aren't enough, you can add anything you want via json\_schema\_extra

```python
class UIComponent(BaseModel):
    username: str = Field(
        json_schema_extra={
            "icon": "user-avatar",
            "ui_section": "header",
            "searchable": True
        }
    )
```

---

## Default Values, default\_factory

- **default**: The value is calculated **once** when your code first starts.  
- **default\_factory**: calculated when object is created

**3. `default_factory`**

This is the most important part.

- A `default` value (like `default="123"`) is **static**—every new user would start with "123" unless you changed it.
- A `default_factory` is **dynamic.** it takes a function (a "factory") and runs that function every single time a new object is created. This ensures that no two users accidentally share the same ID.

---
### Code

```python
from datetime import datetime
from uuid import uuid4

class LogEntry(BaseModel):
    uid: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.now)
    tags: list[str] = Field(default_factory=list)
```

---

## Controlling Serialization

- use **Field** to tell Pydantic how to behave when you turn the model back into a dictionary or JSON

- **exclude**: If set to True, this field will be omitted when you call ***model\_dump()***. Perfect for sensitive data like passwords.

```python
class UserAccount(BaseModel):
    username: str
    password_hash: str = Field(exclude=True)
```

---
