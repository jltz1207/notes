---
title: Package 與 __init__.py
aliases: [package, __init__.py, __pycache__, __all__]
tags: [python, import, package]
created: 2026-08-03
related: ["[[02-import-styles]]"]
---

# Packages & `__init__.py`

---
# Packages

## Import

from (path) import (class/func/obj)

**Python 怎麼處理 import**

Python 看到 `import` 時，依序做這些事：

1. 找到檔案（例如 `math_helper.py`）。
2. **執行**檔案裡的所有 code，初始化這個 module。
3. 建立 namespace，讓你可以存取指定的部分。

沒有 `if __name__ == "__main__":` 保護時，最上層的 code（靠左對齊、不在 function 裡）會在第二步立刻執行。

> import = 執行檔案裡的所有 code

---
### 流程

1. [main.py](http://main.py)
2. 執行被 import 的 package 裡的所有 code
3. 執行 main.py 剩下的 code

---
## Pycache

```text
> __pycache__
∨ utils
  ∨ __pycache__
      math_util.cpython-3...
      string_util.cpython-3...
    🐍 math_util.py
```

- 在 script 裡 import module 時，會自動 cache 到 `__pycache__`
- 不用每次重新 compile
- 類似 /bin

**1. 運作流程**

執行 Python script 或 import module 時，Python 會：

1. **讀 source code**：讀 `.py` 檔（人看得懂的）。
2. **Compile**：轉成 **bytecode**（`.pyc` 檔）。
3. **Cache**：把 `.pyc` 檔存到 `__pycache__` 資料夾。
4. **執行**：由 **Python Virtual Machine（PVM）** 執行 bytecode。

**2. 為什麼需要？**

主要是為了**速度**。

- 下次啟動 FastAPI server 時，Python 檢查 `.py` 檔有沒有改過。
- 沒有改過，就跳過 compile，直接從 `__pycache__` 載入 `.pyc`。
- 應用程式啟動會快很多。

---
## `__init__.py`

```text
∨ utils
    __init__.py
    math_util.py
    string_util.py
```

---
### (A) 辨認 package

- 意思是「把這個資料夾當成 library」。

---
### 舊版 vs 新版

**舊版**

- 有 `__init__.py` → 這個目錄是 package

**新版（Python 3.3 起）**

- 不再必要
- 任何包含 Python script 的目錄都可以當成 package

---
### (B) Package 層級的初始化

- 第一次 import 某個 package 時，會執行 `__init__.py` 裡的 code
- 可以設定整個 package 需要的 global variable / logging

---
### (C) 簡化 import

#### 例子

`utils/__init__.py`

```python
from .math_util import add
from .string_util import capitalize
```

main.py

```python
from utils import add, capitalize
```

#### Relative import

#### . 的寫法

- 「.」是 relative import，在目前的 package / 目錄「utils」裡找
- 沒有「.」時，從 entry point「[main.py](http://main.py)」開始找

#### .. 的寫法

- 往上一層 package 找

```python
# utils > m_util > math_util.py > ...
from ..general import general_util

def add(a, b):
    return a + b
```

```text
∨ utils
  ∨ m_util
      math_util.py
  ∨ s_util
      string_util.py
    __init__.py
    general.py
```

#### Import 錯誤

- 從哪裡執行 code，會影響 import 的結果。

假設：`__init__.py` 是 entry point

```text
∨ utils
  > __pycache__
    __init__.py   <-- (entry point)
    math_util.py
    string_util.py
```

```text
ImportError: attempted relative import with no known parent package
```

**說明**

- 它不會往「上」看自己所在的資料夾，所以不知道有上層的 package。
- 從 `__init__.py` 的角度，看不到任何目錄 / package。

1. **資料夾的實際情況**：你看到 `__init__.py` 在 `my_package` 裡面。
2. **Script 的實際情況**：執行 `python __init__.py` 時，Python 忽略 `my_package` 資料夾，把 `__init__.py` 當成最上層。
3. **衝突**：檔案裡寫 `from . import utils` 時，Python 要找上層 package。它以為自己就在最上層，找不到，所以 crash。

---
## `__all__`

```python
# app > schemas > __init__.py
from .users import UserBase, UserCreate, UserUpdate, UserLogin, UserRes...

__all__ = ["UserBase", "UserCreate", "UserUpdate", "UserLogin", "UserRe...
```

- 告訴 Python：**「`import *` 只匯出這些東西。」**

---
### 沒有 `__all__`

```python
from package import *
```

- import 所有東西

例子

`__init__.py`

```python
import os
import sys
import datetime
from .users import UserBase

# No __all__ defined here
```

開發者使用你的 package：

main.py

```python
from my_package import *

# The developer wanted UserBase, but now they also have:
# os, sys, and datetime
```

#### 壞處

- **Shadowing**：開發者已經有名為 `os` 的變數（例如存「作業系統」的字串）時，`import *` 會用 Python 的 `os` module **覆寫**它。
- **混淆**：輸入 `os.` 按 autocomplete，會看到一大串 function，心想「我有 import os 嗎？這是哪裡來的？」
- **Bloat（臃腫）**：script 的記憶體裡，多了這個檔案根本不打算用的 module 的 reference。
