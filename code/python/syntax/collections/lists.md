---
title: Python Lists
aliases: [list]
tags: [python, syntax, collections]
created: 2026-08-03
related: ["[[dictionaries]]", "[[sets]]"]
---

# List

- changeable
- allow duplicates
- ordered (based on original order)
- can be of any data type:

```python
list1 = ["apple", "banana", "cherry"]
list2 = [1, 5, 7, 9, 3]
list3 = [True, False, False]
```

```python
list1 = ["abc", 34, True, 40, "male"]
```

---
## Create

```python
thislist = ["apple", "banana", "cherry"]
print(thislist)

thislist = list(("apple", "banana", "cherry")) # note the double round-brackets
```

---
## Length

```python
print(len(thislist))
```

---
## Access

```python
print(thislist[1])

print(thislist[-1]) # last item

thislist = ["apple", "banana", "cherry", "orange", "kiwi", "melon", "mango"]

print(thislist[2:5]) # 2 to 4

print(thislist[:4]) # 0 to 3

print(thislist[2:]) # 2 to end

print(thislist[-4:-1]) # last 4 to last one (excluded)
```

---
## Check

```python
thislist = ["apple", "banana", "cherry"]
if "apple" in thislist:
```

---
## Change Value

```python
thislist[1] = "blackcurrant"

thislist[1:3] = ["blackcurrant", "watermelon"]

thislist = ["apple", "banana", "cherry"]
thislist[1:2] = ["blackcurrant", "watermelon"] # insert two values, replacing "banana"

thislist = ["apple", "banana", "cherry"]
thislist[1:3] = ["watermelon"] # ['apple', 'watermelon']

thislist = ["apple", "banana", "cherry"]
thislist.insert(2, "watermelon") # insert a new list item at pos 2 without replacement

thislist.append("orange") # add to the end of the list
```

---
## Remove

```python
thislist = ["apple", "banana", "cherry"]
thislist.remove("banana")

thislist.pop(1) # with index

thislist.pop() # remove last item

del thislist[0] # with index

del thislist # delete the list

thislist.clear() # empty the list
```

---
## Loop

```python
thislist = ["apple", "banana", "cherry"]
for x in thislist:
  print(x)

for i in range(len(thislist)): # from 0 to length - 1
  print(thislist[i])

i = 0
while i < len(thislist):
  print(thislist[i])
  i = i + 1

newlist = [print(x) for x in thislist]

newlist = [x for x in fruits if x != "apple"]

newlist = [x for x in range(10)]
```

---
## Sorting

```python
thislist = ["orange", "mango", "kiwi", "pineapple", "banana"]
thislist.sort() # ascending

thislist.sort(reverse = True) # desc

def myfunc(n):
  return abs(n - 50)

thislist = [100, 50, 65, 82, 23]
thislist.sort(key = myfunc)
print(thislist)

thislist = ["banana", "Orange", "Kiwi", "cherry"]
thislist.sort() # ['Kiwi', 'Orange', 'banana', 'cherry'] # case-sensitive

thislist = ["banana", "Orange", "Kiwi", "cherry"]
thislist.sort(key = str.lower) # ['banana', 'cherry', 'Kiwi', 'Orange']

thislist = ["banana", "Orange", "Kiwi", "cherry"]
thislist.reverse() # ['cherry', 'Kiwi', 'Orange', 'banana'] # reverse the order
```

---
## Copy

```python
thislist = ["apple", "banana", "cherry"]
mylist = thislist.copy()

thislist = ["apple", "banana", "cherry"]
mylist = list(thislist)

thislist = ["apple", "banana", "cherry"]
mylist = thislist[:]
```

---
## Join Lists

```python
list1 = ["a", "b", "c"]
list2 = [1, 2, 3]
list3 = list1 + list2

list1 = ["a", "b", "c"]
list2 = [1, 2, 3]
list1.extend(list2) # ['a', 'b', 'c', 1, 2, 3]
```
