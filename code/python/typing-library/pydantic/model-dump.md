# Model Namespace

In Pydantic V2, all the built-in helper methods are prefixed with model\_ to avoid clashing with your own field names (like id or schema).

---
# model\_dump()

## model\_dump() (To Dictionary)

- converts your validated model instance back into a standard Python dictionary

```python
user = User(id=1, name="Alice")
data_dict = user.model_dump()
# Result: {'id': 1, 'name': 'Alice'}
```

---
### exclude\_unset

- giving the fields only when passing to init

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
### exclude (The "Privacy" Shield)

- pass a set of field names to exclude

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
### include (The "Focus" Lens) 

- specify the only fields you care about. (set)

```python
# Only get the username
minimal_data = user.model_dump(include={"username"})
# Result: {'username': 'alice'}
```

---

## Nested Filtering

### 1\) Basic Nested Filtering

- only for one user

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
### 2\) Filtering Lists (The `__all__` keyword) 

- special key **{"\_\_all\_\_"}** to apply a filter to every item in that list.  
- for a list of data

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
### 3\) Deep Nesting

- company 的所有 department 的所有 employee的 salary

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
