---
title: Python Tuples
aliases: [tuple]
tags: [python, syntax, collections]
created: 2026-08-03
related: ["[[sets]]"]
---

# Tuples

- ordered
- unchangeable
- allow duplicate values
- can be any type

```python
tuple1 = ("abc", 34, True, 40, "male")

thistuple = ("apple", "banana", "cherry")
```

---
## Length

```python
len(thistuple)
```

---
## Constructor

```python
thistuple = tuple(("apple", "banana", "cherry"))
```

---
## Access

```python
print(thistuple[-1])

print(thistuple[2:5])

print(thistuple[:4])

print(thistuple[2:])
```

---
## Check

```python
thistuple = ("apple", "banana", "cherry")
if "apple" in thistuple:
```

---
## Change Tuple Values (unchangeable)

```python
x = ("apple", "banana", "cherry")
y = list(x)
y[1] = "kiwi"
x = tuple(y)
```

---
## Add

```python
thistuple = ("apple", "banana", "cherry")
y = list(thistuple)
y.append("orange")
thistuple = tuple(y)

thistuple = ("apple", "banana", "cherry")
y = ("orange",) # add tuple to tuple
thistuple += y
```

---
## Unpack

```python
fruits = ("apple", "banana", "cherry")
(green, yellow, red) = fruits

fruits = ("apple", "banana", "cherry", "strawberry", "raspberry")
(green, yellow, *red) = fruits # red = ("cherry", "strawberry", "raspberry")
```

---
## Loop

```python
thistuple = ("apple", "banana", "cherry")
for x in thistuple:
  print(x)

thistuple = ("apple", "banana", "cherry")
for i in range(len(thistuple)):
  print(thistuple[i])

while i < len(thistuple):
  print(thistuple[i])
  i = i + 1
```

---
## Join

```python
tuple1 = ("a", "b", "c")
tuple2 = (1, 2, 3)
tuple3 = tuple1 + tuple2

fruits = ("apple", "banana", "cherry")
mytuple = fruits * 2
```
