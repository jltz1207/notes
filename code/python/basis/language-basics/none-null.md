---
title: Python 的 None 與 null
aliases: ["None", "null"]
tags: [python, syntax]
created: 2026-08-04
related: ["[[name-and-main]]", "[[pass-by-object-reference]]"]
---

## 1. Python 的 `None` 是什麼？

`None` 是 Python 的特殊常數，代表**沒有值**，也就是 **null**。

* **它是一個 object**：`None` 是 `NoneType` class 唯一的 instance。
* **它是 singleton**：每次用 `None`，都是指向記憶體裡同一個 object。
* **它等同 `False`**：在布林判斷裡（例如 `if`），`None` 是 falsy。

```python
result = None

print(type(None))  # Output: <class 'NoneType'>

```

---
## 2. 為什麼 Python 沒有 `null`？

這純粹是 Python 作者 Guido van Rossum 的語言設計選擇。很多語言用 `null` 或 `nil`，Python 選了 `None`，因為它重視好讀、接近英文的 code。

在 Python 用 `null`，會得到 `NameError`：

```python
# This will crash!
data = null  # 💥 NameError: name 'null' is not defined

```
