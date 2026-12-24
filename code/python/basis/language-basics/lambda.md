# Lambda

## Lambda

-  a "disposable" one-line function  
- direct equivalent of a JavaScript Arrow Function (=\>).

---
### Breaking down

```python
# lambda (input) : (what to return)
lambda u : u["score"]
```

---
### Comparing to Arrow function

| Feature | JavaScript (ES6+) | Python |
| :---- | :---- | :---- |
| Syntax | `(u) -> u.score` | `lambda u: u.score` |
| Usage in Map | `users.map(u -> u.name)` | `map(lambda u: u.name, users)` |
| Usage in Filter | `users.filter(u -> u.age > 10)` | `filter(lambda u: u.age > 10, users)` |
| Usage in Sort | `users.sort((a, b) => a.score - b.score)` | `users.sort(key=lambda u: u.score)` |

---
### Use

(A) Sorting   
```python
# Sorting a list of SQLAlchemy User objects by their 'created_at' date
users.sort(key=lambda u: u.created_at)

# Case-insensitive sorting of strings
names = ["alice", "Bob", "charlie"]
names.sort(key=lambda name: name.lower())
```

(B) Data Transformation (map)  
```python
user_ids = list(map(lambda u: u.id, users))

# Equivalent to the JS:
# const userIds = users.map(u => u.id)
```

(C) Inline Filtering  
```python
# Keep only users who have a verified email
verified_users = filter(lambda u: u.is_verified, all_users)
```

(D) min/max with object  
```python
# Find the user object with the highest score
top_user = max(users, key=lambda u: u.score)

print(f"Winner: {top_user.username}")
```
