---
title: Python Dictionaries
aliases: [dictionary, dict]
tags: [python, syntax, collections]
created: 2026-08-03
related: ["[[lists]]"]
---

# Dictionaries

- key:value 的配對
- 有順序：從 Python 3.7 開始，dictionary 有順序；Python 3.6 和更早的版本沒有順序
- 可以修改
- key 不能重複
- value 可以是任何資料型別

```python
thisdict = {
  "brand": "Ford",
  "model": "Mustang",
  "year": 1964
}
```

---
## 存取項目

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
## 取得 key

```python
x = thisdict.keys() # dict_keys(['brand', 'model', 'year'])
```

---
## 取得 value

```python
x = thisdict.values() # dict_values(['Ford', 'Mustang', 1964])
```

---
## 取得 item

```python
x = thisdict.items() # dict_items([('brand', 'Ford'), ('model', 'Mustang'), ('year', 1964)])
```

---
## 檢查

```python
if "model" in thisdict: # check key
```

---
## 修改 value

```python
thisdict["year"] = 2018

thisdict.update({"year": 2020})
```

---
## 新增

```python
thisdict["color"] = "red" # new key

thisdict.update({"color": "red"})
```

---
## 刪除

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
## 巢狀 dictionary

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
### 存取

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
