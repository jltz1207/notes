# Python Syntax

---
# List Comprehensions (The Python Shortcut)

## List Comprehensions

```python
# The "Old" way
active_usernames = []
for user in users:
    if user.is_active:
        active_usernames.append(user.username)

# The "Pythonic" way (List Comprehension)
active_usernames = [u.username for u in users if u.is_active]
```

---
## Complicated Example

```python
shipping_tiers = [
    f"{o['user']}: " + (
        "Free Express" if o["total"] >= 100 else "Free Standard"
    ) if o["status"] == "VIP" else (
        "Discounted Standard ($5)" if o["total"] >= 100 else "Standard ($10)"
    ) if o["status"] == "Regular" else (
        "Standard ($10)" if o["total"] >= 150 else "High-Rate ($15)"
    )
    for o in orders
]

print(shipping_tiers)
```

---
# in

## To check if a key is inside a dictionary

```python
my_dict = {"name": "Alice", "age": 25}
if "name" in my_dict:
    print("Key exists!")
```

---
# getattr, get

While both `getattr()` and `.get()` are used to retrieve values dynamically in Python, they are used for completely different data structures.

* Use **`getattr()`** when dealing with **Objects** (to read their fields, properties, or methods).  
* Use **`.get()`** when dealing with **Dictionaries** (to read keys from key-value pairs).

| Feature | getattr(obj, attribute) | dict.get(key) |
| :---- | :---- | :---- |
| **Target Data Type** | **Objects** (Class instances, modules, functions) | **Dictionaries** (or dict-like data structures) |
| **Access Syntax** | Equivalent to obj.attribute | Equivalent to dict\["key"\] |
| **Missing Failure** | Raises an AttributeError (unless default given) | Returns None (unless default given) |

---

## Example

```python
# ai_msg is an OBJECT
# ai_msg.response_metadata is a DICTIONARY

# Step 1: Use getattr() to safely grab the dictionary from the object
metadata_dict = getattr(ai_msg, "response_metadata", {})

# Step 2: Use .get() to safely grab a specific key from that dictionary
model_used = metadata_dict.get("model_name", "unknown-model")
```

---
# enumerate, zip

## Enumerate

```python
>>> seasons = ['Spring', 'Summer', 'Fall', 'Winter']
>>> list(enumerate(seasons))
[(0, 'Spring'), (1, 'Summer'), (2, 'Fall'), (3, 'Winter')]
```
```python
for page_idx, page in enumerate(reader.pages):
    page_text = (page.extract_text() or "").strip()
    if not page_text:
        continue
    chunks = split_text(page_text)
    for chunk_idx, chunk in enumerate(chunks):
        documents.append(chunk)
```

---
### Example (with start argument）

```python
tasks = ["Write code", "Review PR", "Deploy to prod", "Drink coffee"]

# We pass start=1 so our list starts at 1 instead of 0
for priority, task in enumerate(tasks, start=1):
    print(f"{priority}. {task}")
```

---

## Zip

- If result\["responses"\] has 3 items, but result\["response\_metadata"\] only has 2 items, the loop will only run 2 times. The 3rd memory will be completely ignored.

```python
names = ["Alice", "Bob", "Charlie"]
scores = [85, 92, 78]

# Zip them together
paired = list(zip(names, scores))
print(paired)
# Output: [('Alice', 85), ('Bob', 92), ('Charlie', 78)]
```
```python
for name, score in zip(names, scores):
    print(f"{name} got a score of {score}")
```

---
# copy(), for dict, list, set

```python
user = dict(username="jose", age=25)
user = {"username": "jose", "age": 25}
```

- py object to py dictionary

```python
user2 = user.copy()
```

- create a shallow copy of most mutable built-in collections  
- e.g. dict, list, set
