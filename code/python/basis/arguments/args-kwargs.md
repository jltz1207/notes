---
title: "*args 與 **kwargs"
aliases: [args, kwargs]
tags: [python, arguments]
created: 2026-08-25
related: ["[[keyword-only&positional-only]]", "[[unpacking]]"]
---

## **kwargs

- `**kwargs` 讓 function 接收任意數量的 keyword arguments，全部打包成一個 dict。名字 kwargs 只是慣例（keyword arguments），`關鍵是那兩個 **`；叫 **options、**config 都行。

```python
def f(**kwargs):
    print(kwargs)          # 就是一個普通 dict
    print(type(kwargs))    # <class 'dict'>

f(a=1, b=2, c=3)
# {'a': 1, 'b': 2, 'c': 3}
# <class 'dict'>
```

- 呼叫端傳進來的每個 `key=value`，都變成 dict 裡的一個 entry

---
## *args
- `*args` 收集的數量沒有上限，是「無限多」個

```python
def f(*args):
    print(args)

f()                    # ()             ← 零個也行
f(1)                   # (1,)           ← 一個
f(1, 2, 3, 4, 5)       # (1, 2, 3, 4, 5) ← 五個
f(*range(100))         # (0, 1, ..., 99) ← 一百個
```

---
## 跟 `*args` 是一對

兩者機制對稱，差別在收 positional 還是 keyword：

| 語法 | 收集什麼 | 打包成 |
|---|---|---|
| `*args` | 多出來的 positional arguments | `tuple` |
| `**kwargs` | 多出來的 keyword arguments | `dict` |

```python
def f(*args, **kwargs):
    print(args)      # tuple
    print(kwargs)    # dict

f(1, 2, 3, x=3, y=4)
# args   = (1, 2, 3)
# kwargs = {'x': 3, 'y': 4}
```

---
## 分別的數量

| 東西 | 能有幾個 |
|---|---|
| `*args` | **最多一個**（一個 function 只能有一個 `*args`） |
| `**kwargs` | **最多一個**（同上） |
| `*args` 收集到的 **element** | **無限多**（傳幾個收幾個） |
| `**kwargs` 收集到的 **entry** | **無限多**（同上） |