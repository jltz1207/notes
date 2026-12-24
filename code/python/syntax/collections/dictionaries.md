# Dictionaries

- key:value pairs
- ordered — as of Python 3.7, dictionaries are ordered. In Python 3.6 and earlier, dictionaries are unordered.
- changeable
- not allow duplicates
- any data type for value

```python
thisdict = {
  "brand": "Ford",
  "model": "Mustang",
  "year": 1964
}
```

---
## Access Dictionary Items

```python
x = thisdict["brand"]

x = thisdict.get("model")
```

---
## Constructor

```python
thisdict = dict(name = "John", age = 36, country = "Norway")
```

---
## Get Keys

```python
x = thisdict.keys() # dict_keys(['brand', 'model', 'year'])
```

---
## Get Values

```python
x = thisdict.values() # dict_values(['Ford', 'Mustang', 1964])
```

---
## Get Items

```python
x = thisdict.items() # dict_items([('brand', 'Ford'), ('model', 'Mustang'), ('year', 1964)])
```

---
## Check

```python
if "model" in thisdict: # check key
```

---
## Change Value

```python
thisdict["year"] = 2018

thisdict.update({"year": 2020})
```

---
## Add

```python
thisdict["color"] = "red" # new key

thisdict.update({"color": "red"})
```

---
## Remove

```python
thisdict.pop("model") # with key

thisdict.popitem() # remove the last item

del thisdict["model"] # with key

thisdict.clear() # make it empty
```

---
## Loop

```python
for x in thisdict:
  print(x) # show key

for x in thisdict:
  print(thisdict[x]) # show value

for x in thisdict.values():
  print(x) # show value

for x in thisdict.keys():
  print(x) # show key

for x, y in thisdict.items():
  print(x, y)
# brand Ford
# model Mustang
# year 1964
```

---
## Copy

```python
mydict = thisdict.copy()

mydict = dict(thisdict)
```

---
## Nested Dictionaries

```python
myfamily = {
  "child1" : {
    "name" : "Emil",
    "year" : 2004
  },
  "child2" : {
    "name" : "Tobias",
    "year" : 2007
  },
  "child3" : {
    "name" : "Linus",
    "year" : 2011
  }
}

child1 = {
  "name" : "Emil",
  "year" : 2004
}
child2 = {
  "name" : "Tobias",
  "year" : 2007
}
child3 = {
  "name" : "Linus",
  "year" : 2011
}
myfamily = {
  "child1" : child1,
  "child2" : child2,
  "child3" : child3
}
```

---
### Access

```python
print(myfamily["child2"]["name"])
```

---
### Loop

```python
for x, obj in myfamily.items():
  print(x)

  for y in obj:
    print(y + ':', obj[y])
```
