# unpacking (\* and \*\*)

## Unpacking

### \*\*

- Dictionary to Python object

| The Dictionary | Becomes | The Class Argument |
| :---- | :---- | :---- |
| `"username": "jason"` | → | `username="jason"` |
| `"email": "j@test.com"` | → | `email="j@test.com"` |
| `"age": 25` | → | `age=25` |

**Example**  
```python
user_dict = {"username": "jason", "email": "j@test.com", "age": 25}

# Instead of: User(username=user_dict["username"],
email=user_dict["email"]...)
# Use the double star to unpack the whole dictionary:
new_user = User(**user_dict)
```

---

\*

- Positional Unpacking  
- **List/turple to objects**  
- matches the items by their **Order** (index)

```python
point = [10, 20, 30]

def set_coordinates(x, y, z):
    print(f"X: {x}, Y: {y}, Z: {z}")

# The manual way:
set_coordinates(point[0], point[1], point[2])

# The unpacking way:
set_coordinates(*point)
```
```python
results = ["Success", "200 OK", "User1", "User2", "User3"]

status, message, *data = results

print(status)  # "Success"
print(message) # "200 OK"
print(data)    # ["User1", "User2", "User3"] -> It put the rest in a new list!
```
```python
admins = ["Alice", "Bob"]
users = ["Jason", "Marie"]

# Combine them into one list
all_staff = [*admins, *users, "Guest"]

# Result: ["Alice", "Bob", "Jason", "Marie", "Guest"]
```

---
# \*

---
# \*

- means **"everything after this point must be passed as a keyword argument."**   
- It enforces keyword-only arguments.

---

## Example 

- keyword-only enforced

```python
def setup_retriever(kb_id, *, limit):
    print(f"ID: {kb_id}, Limit: {limit}")

# This works fine (kb_id is positional, limit is explicitly named):
setup_retriever("finance_db", limit=5)

# This will CRASH with a TypeError:
setup_retriever("finance_db", 5)
```
