---
title: Python Variables
aliases: [variable, casting]
tags: [python, syntax]
created: 2026-08-03
related: ["[[output]]"]
---

# Variables

## Casting

```python
x = str(3)    # x will be '3'
y = int(3)    # y will be 3
z = float(3)  # z will be 3.0

z = float("3")   # z will be 3.0
w = float("4.2") # w will be 4.2

y = int(2.8) # y will be 2
z = int("3") # z will be 3

y = str(2)    # y will be '2'
z = str(3.0)  # z will be '3.0'
```

---
## Type

```python
x = 1
print(type(x)) # <class 'int'>
```

---
## Multiple Values

```python
x, y, z = 1, "a", 2.0

x = y = z = "Orange"

fruits = ["apple", "banana", "cherry"]
x, y, z = fruits
```
