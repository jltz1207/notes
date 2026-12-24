## 1. What is `None` in Python?

`None` is a special constant in Python used to signify the **absence of a value** or a **null value**.

* **It is an object:** `None` is the sole instance of the `NoneType` class.
* **It is a singleton:** Every time you use `None`, you are referencing the exact same object in memory.
* **It evaluates to `False`:** In a boolean context (like an `if` statement), `None` is falsy.

```python
result = None

print(type(None))  # Output: <class 'NoneType'>

```

---
## 2. Why doesn't Python have `null`?

It’s purely a language design choice by Python's creator, Guido van Rossum. Many programming languages use `null` or `nil`, but Python chose `None` to align with its philosophy of readable, English-like code.

If you try to use `null` in Python, you will get a `NameError`:

```python
# This will crash!
data = null  # 💥 NameError: name 'null' is not defined

```