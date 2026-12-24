---
title: List comprehension 與常用 builtins
aliases: [list comprehension, enumerate, zip]
tags: [python, syntax]
created: 2026-08-03
related: ["[[exceptions]]"]
---

# Python 語法

---
# List comprehension（Python 的簡寫）

## List comprehension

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
## 複雜的例子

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

## 檢查 key 在不在 dictionary 裡

```python
my_dict = {"name": "Alice", "age": 25}
if "name" in my_dict:
    print("Key exists!")
```

---
# getattr, get

`getattr()` 和 `.get()` 都是動態取值，但用在完全不同的資料結構。

* **`getattr()`** 用在 **object**（讀取欄位、property 或 method）。
* **`.get()`** 用在 **dictionary**（用 key 讀取 key-value）。

| 項目 | getattr(obj, attribute) | dict.get(key) |
| :---- | :---- | :---- |
| **對象** | **Object**（class instance、module、function） | **Dictionary**（或類似 dict 的結構） |
| **相當於** | obj.attribute | dict["key"] |
| **找不到時** | 拋出 AttributeError（除非有給預設值） | 回傳 None（除非有給預設值） |

---
## 例子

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
### 例子（使用 start 參數）

```python
tasks = ["Write code", "Review PR", "Deploy to prod", "Drink coffee"]

# We pass start=1 so our list starts at 1 instead of 0
for priority, task in enumerate(tasks, start=1):
    print(f"{priority}. {task}")
```

---
## Zip

- 如果 result["responses"] 有 3 個，result["response_metadata"] 只有 2 個，loop 只會跑 2 次，第 3 個 memory 會完全被忽略。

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
# copy()：用於 dict、list、set

```python
user = dict(username="jose", age=25)
user = {"username": "jose", "age": 25}
```

- Python object 轉成 Python dictionary

```python
user2 = user.copy()
```

- 替大多數可變的內建 collection 建立 shallow copy
- 例如 dict、list、set
