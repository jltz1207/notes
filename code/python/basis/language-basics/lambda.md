---
title: Lambda function
aliases: [lambda, anonymous function]
tags: [python, syntax]
created: 2026-08-03
related: ["[[get-getattr]]", "[[name-and-main]]"]
---

# Lambda

## Lambda

- 「用完就丟」的單行 function
- 相當於 JavaScript 的 arrow function（=>）

---
### 拆解

```python
# lambda (input) : (what to return)
lambda u : u["score"]
```

---
### 和 arrow function 比較

| 項目 | JavaScript（ES6+） | Python |
| :---- | :---- | :---- |
| 語法 | `(u) => u.score` | `lambda u: u.score` |
| 用在 map | `users.map(u => u.name)` | `map(lambda u: u.name, users)` |
| 用在 filter | `users.filter(u => u.age > 10)` | `filter(lambda u: u.age > 10, users)` |
| 用在 sort | `users.sort((a, b) => a.score - b.score)` | `users.sort(key=lambda u: u.score)` |

---
### 用途

(A) 排序

```python
# Sorting a list of SQLAlchemy User objects by their 'created_at' date
users.sort(key=lambda u: u.created_at)

# Case-insensitive sorting of strings
names = ["alice", "Bob", "charlie"]
names.sort(key=lambda name: name.lower())
```

(B) 轉換資料（map）

```python
user_ids = list(map(lambda u: u.id, users))

# Equivalent to the JS:
# const userIds = users.map(u => u.id)
```

(C) 直接過濾

```python
# Keep only users who have a verified email
verified_users = filter(lambda u: u.is_verified, all_users)
```

(D) 對 object 取 min / max

```python
# Find the user object with the highest score
top_user = max(users, key=lambda u: u.score)

print(f"Winner: {top_user.username}")
```
