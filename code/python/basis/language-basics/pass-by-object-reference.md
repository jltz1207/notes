---
title: Pass by Object Reference
aliases: [pass by object reference, mutable vs immutable]
tags: [python, syntax]
created: 2026-08-03
related: ["[[none-null]]", "[[type-hinting]]"]
---

# Pass by Object Reference

## 核心規則

把變數傳給 function 時，傳的是 object 的 **reference（記憶體位址）**。接下來會怎樣，要看這個 object 是 **mutable** 還是 **immutable**。

**Mutable object（dictionary、list、set）**

可以改變。把 dictionary 傳進 function 再修改，改的就是 function 外面**同一個 object**。

```python
def add_key(my_dict):
    my_dict["new_key"] = "added"  # Modifying the object at that memory address

data = {"name": "Jose"}
add_key(data)
print(data) # Output: {'name': 'Jose', 'new_key': 'added'}
```

**Immutable object（string、integer、tuple）**

不能改變。在 function 裡「修改」它時，Python 其實在記憶體建立**新的 object**，function 外面原本的不受影響。

```python
def change_number(n):
    n = n + 1  # This creates a NEW integer object and labels it 'n' locally

x = 10
change_number(x)
print(x) # Output: 10 (It did NOT change)
```
