# Python Syntax

# List Comprehensions (The Python Shortcut)

## List Comprehensions

![][image31]

## Complicated Example

![][image32]

# in

## To check if a key is inside a dictionary

my\_dict \= {"name": "Alice", "age": 25}   
if "name" in my\_dict:   
print("Key exists\!") 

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

![][image33]

# enumerate, zip

## Enumerate

![][image34]![][image35]

\- \- \- \- \- \- \- \-

### Example (with start argument）

![][image36]

---

## Zip

- If result\["responses"\] has 3 items, but result\["response\_metadata"\] only has 2 items, the loop will only run 2 times. The 3rd memory will be completely ignored.

![][image37]  
![][image38]

# copy(), for dict, list, set

user \= dict(username="jose", age=25)  
user \= {“username”: “jose”, “age”: 25}

- py object to py dictionary

user2 \= user.copy()

- create a shallow copy of most mutable built-in collections  
- e.g. dict, list, set

[image31]: ../images/image31.png
[image32]: ../images/image32.png
[image33]: ../images/image33.png
[image34]: ../images/image34.png
[image35]: ../images/image35.png
[image36]: ../images/image36.png
[image37]: ../images/image37.png
[image38]: ../images/image38.png
