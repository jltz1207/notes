# Pass by Object Reference

## Core Rule

When you pass a variable to a function, you are passing the **memory address** of the object. However, what happens next depends on whether that object is **Mutable** or **Immutable**.

**Mutable Objects (Dictionaries, Lists, Sets)**

These are "changeable." If you pass a dictionary to a function and modify it, you are modifying the **exact same object** in memory that exists outside the function.

```python
def add_key(my_dict):
    my_dict["new_key"] = "added"  # Modifying the object at that memory address

data = {"name": "Jose"}
add_key(data)
print(data) # Output: {'name': 'Jose', 'new_key': 'added'}
```

**Immutable Objects (Strings, Integers, Tuples)**

These are "un-changeable." When you try to "modify" them inside a function, Python actually creates a **new object** in memory. The original outside the function remains untouched.

```python
def change_number(n):
    n = n + 1  # This creates a NEW integer object and labels it 'n' locally

x = 10
change_number(x)
print(x) # Output: 10 (It did NOT change)
```
