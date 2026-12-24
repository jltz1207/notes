---
title: Python Sets
aliases: [set]
tags: [python, syntax, collections]
created: 2026-08-03
related: ["[[lists]]", "[[tuples]]"]
---

# Set

- unchangeable
- unordered
- unindexed
- not allow duplicate values

```python
thisset = {"apple", "banana", "cherry"}
thisset = {"apple", "banana", "cherry", True, 1, 2}
```

---
## Constructor

```python
thisset = set(("apple", "banana", "cherry"))
```

---
## Add

```python
thisset = {"apple", "banana", "cherry"}
thisset.add("orange")

thisset = {"apple", "banana", "cherry"} # subject
tropical = {"pineapple", "mango", "papaya"}
thisset.update(tropical)

thisset = {"apple", "banana", "cherry"}
mylist = ["kiwi", "orange"]
thisset.update(mylist) # add any iterable
```

---
## Remove

```python
thisset = {"apple", "banana", "cherry"}
thisset.remove("banana")

thisset.discard("banana")

x = thisset.pop() # remove random item

thisset.clear() # empty the set

del thisset # delete the set
```

---
## Loop / Access

```python
thisset = {"apple", "banana", "cherry"}
for x in thisset:
  print(x)
```

---
## Union

```python
set1 = {"a", "b", "c"}
set2 = {1, 2, 3}
set3 = set1.union(set2) # works with multiple types, "|" can't

set3 = set1 | set2 # use | instead of union

myset = set1.union(set2, set3, set4) # with multiple sets

myset = set1 | set2 | set3 | set4
```

---
## Update

- changes the original set, instead of returning a new set

```python
set1 = {"a", "b", "c"}
set2 = {1, 2, 3}
set1.update(set2)
```

---
## Intersection

- keeps only duplicates

```python
set1 = {"apple", "banana", "cherry"}
set2 = {"google", "microsoft", "apple"}
set3 = set1.intersection(set2)

set3 = set1 & set2

set1.intersection_update(set2) # change the original set, instead of returning a new set
```

---
## Difference

```python
set1 = {"apple", "banana", "cherry"}
set2 = {"google", "microsoft", "apple"}
set3 = set1.difference(set2) # {'banana', 'cherry'}

set3 = set1 - set2

set1.difference_update(set2)

set3 = set1.symmetric_difference(set2) # {'google', 'banana', 'microsoft', 'cherry'} # items not present in both sets
```
