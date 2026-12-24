---
title: Python if…else
aliases: [if else, match case]
tags: [python, syntax, control-flow]
created: 2026-08-03
related: ["[[loops]]"]
---

# If…Else

```python
if b > a:
  print("b is greater than a")
elif a == b:
  print("a and b are equal")
else:
  print("a is greater than b")
```

---
## Short Hand

```python
print("A") if a > b else print("B")
```

---
## And

```python
if a > b and c > a:
```

---
## Or

```python
if a > b or a > c:
```

---
## Not

```python
if not a > b:
```

---
## Nested If

```python
if x > 10:
  print("Above ten,")
  if x > 20:
    print("and also above 20!")
  else:
    print("but not above 20.")
```

---
## Pass (meaningless, avoid error)

```python
if b > a:
  pass
```

---
## Switch (match/case)

```python
day = 4
match day:
  case 1:
    print("Monday")
  case 2:
    print("Tuesday")
  case 3:
    print("Wednesday")
  case 4:
    print("Thursday")
  case 5:
    print("Friday")
  case 6:
    print("Saturday")
  case 7:
    print("Sunday")
  case _: # default value
    print("Looking forward to the Weekend")
```

```python
day = 4
match day:
  case 1 | 2 | 3 | 4 | 5:
    print("Today is a weekday")
  case 6 | 7:
    print("I love weekends!")
```

```python
month = 5
day = 4
match day:
  case 1 | 2 | 3 | 4 | 5 if month == 4: # extra condition
    print("A weekday in April")
  case 1 | 2 | 3 | 4 | 5 if month == 5:
    print("A weekday in May")
  case _:
    print("No match")
```
