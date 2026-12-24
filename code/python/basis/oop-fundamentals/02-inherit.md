---
title: Python 繼承
aliases: [inheritance, multiple inheritance, MRO]
tags: [python, oop]
created: 2026-08-25
related: ["[[03-decorators]]", "[[01-init&call]]"]
---

## 什麽是繼承

在 Python，class 可以「繼承」另一個 class，拿到它的能力：

```python
class Animal:
    def eat(self):
        return "eating"

class Dog(Animal):   # Dog 繼承 Animal
    pass

d = Dog()
d.eat()   # "eating" ← Dog 沒寫 eat，但從 Animal 拿到了
```

`Dog(Animal)` 就是「Dog 繼承 Animal」。括號裡放的就是「父類別」。

---
## 多重繼承：括號裡放兩個

Python 允許一個 class 同時繼承多個父類別，用逗號分開：

```python
class Dog(Animal, Runnable):   # 同時繼承兩個
    pass
```

這樣 `Dog` 同時擁有 `Animal` 和 `Runnable` 的能力。
- class Dog(Animal, Runnable) 就是說 Dog 同時是 `Animal`，也是 `Runnable`。

---
## 一般的class

```python
class Dog(Animal, Runnable):
    pass

Dog          # 這是 class 本身
d = Dog()    # 這是 instance(object)

isinstance(d, Animal)   # True ← instance 是 Animal
isinstance(Dog, Animal) # False ← class 本身不是 Animal
```

- Dog 這個 class 不是一隻狗,d 才是一隻狗。