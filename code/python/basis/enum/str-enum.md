---
title: str 與 Enum 一起繼承
aliases: [str Enum, StrEnum]
tags: [python, enum]
created: 2026-08-25
related: ["[[enum]]"]
---

## 同時繼承 str 和 Enum
```python
from enum import Enum

class Route(str, Enum):
    VECTOR = "vector"

Route.VECTOR              # 既是 enum 成員，也是字串
Route.VECTOR == "vector"  # True ← 因為它「就是」字串 "vector"
```

---
## (str, Enum) vs (Enum)
### `純 Enum`: 一定要透過 `.value`
```python
from enum import Enum

class Route(Enum):
    VECTOR = "vector"
    SQL = "sql"

Route.VECTOR          # <Route.VECTOR: 'vector'> ← 這是 enum 成員,不是字串
Route.VECTOR.value    # "vector" ← 要拿到裡面的值,必須加 .value
Route.VECTOR.name     # "VECTOR" ← 成員的名字(左邊那個)

Route.VECTOR == "vector"        # False ← 成員本身不是字串
Route.VECTOR.value == "vector"  # True  ← 要比對值,得先 .value
```
- 重點:純 Enum 的成員不是字串,它是一個包住值的「盒子」。要拿盒子裡的東西,一律用 .value

---
### `str, Enum`: 成員本身就是字串,`.value` 變成可選
```python
from enum import Enum

class Route(str, Enum):
    VECTOR = "vector"
    SQL = "sql"

Route.VECTOR          # <Route.VECTOR: 'vector'> ← 印出來長一樣
Route.VECTOR.value    # "vector" ← .value 一樣可以用
Route.VECTOR == "vector"  # True ← 但因為它「就是」字串,可以直接比,不用 .value
```

差別在最後一行:因為多繼承了 `str`,成員本身就是字串,所以**不用 `.value` 也能直接當字串用**。

---
## Enum 是特例:member 不是普通 attribute,而是 instance

問題在於 VECTOR 到底是什麽。你可能以為 VECTOR 只是 class 裡的一個變數(class attribute)。但 Enum 有一套特殊機制(metaclass),它會把你寫的每一行:

```python
class Route(str, Enum):
    VECTOR = "vector"   # 你以為這只是個變數
```


- **偷偷轉換成一個 `Route` 的 instance**。也就是說,`Route.VECTOR` 背後其實等於「用 `Route` 這個 class 造出來的一個 object」,概念上像:

```python
Route.VECTOR  ≈  Route("vector")   # 一個 Route 的 instance
```

所以 `VECTOR` 不是「class 旁邊的變數」,它**就是 Route 的 instance**。