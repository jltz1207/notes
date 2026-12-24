# Packages & \_\_init\_\_.py

---
# Packages

## Import

from (path) import (class/func/obj)

**How Python Processes Imports**

When Python sees an `import` statement, it follows these steps:

1. It locates the file (e.g., `math_helper.py`).
2. It **executes** all the code in that file to initialize the module.
3. It creates a namespace so you can access the specific parts you asked for.

Without the `if __name__ == "__main__":` guard, any code sitting at the "top level" (left-aligned, not inside a function) runs immediately during that second step.

\=\> Execute al the code inside the file

---
### Flow

1. [main.py](http://main.py)  
2. run all code inside import packages  
3. run remaining code inside main.py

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

- anytime you import a module from script, it will automatically be cached inside Pycache  
- no need to keep re-compiling  
- similar to /bin

**1. How it Works (The Workflow)**

When you run a Python script or import a module, Python goes through these steps:

1. **Source Code:** It reads your `.py` file (human-readable).
2. **Compilation:** It converts that code into **Bytecode** (`.pyc` files).
3. **Caching:** It saves those `.pyc` files inside the `__pycache__` folder.
4. **Execution:** The **Python Virtual Machine (PVM)** runs the bytecode.

**2. Why do we need it?**

The main reason is **Speed**.

- The next time you run your FastAPI server, Python checks if the `.py` file has changed.
- If it hasn't, it skips the "Compilation" step and loads the `.pyc` file directly from `__pycache__`.
- This makes your application start up much faster.

---

## \_\_init\_\_.py

```text
∨ utils
    __init__.py
    math_util.py
    string_util.py
```

\~\~\~

---
### (A) Package Recognition

- "Treat this folder as a library."

---
### Old vs New

**Older Version**

- \_\_init\_\_.py \=\> this directory is a package

**Newer Version (Python 3.3)**

- No longer necessary  
- Any directory that contains Python scripts is able to be considered as a package

---
### (B) Package-Level Initialization

- when any package is imported, code inside (\_\_init\_\_.py) will be executed in very first time  
- can set up global variables / logging that the whole package needs.

---
### (C) Simplifying Imports 

#### Example

utils/\_\_init\_\_.py

```python
from .math_util import add
from .string_util import capitalize
```

main.py

```python
from utils import add, capitalize
```

#### Relative Imports

#### . notation

- “.” Relative Imports, looking into the current package/directory “utils”  
- if no “.”, it is finding from the entry point “[main.py](http://main.py)”

#### .. notation

- look into the parent parent directory (2 levels up)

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

\~\~\~

#### Import Errors

- Depending on where you run the code the import is gonna work differently.

GIVEN:  \_\_init\_\_.py is the entry points

```text
∨ utils
  > __pycache__
    __init__.py   <-- (entry point)
    math_util.py
    string_util.py
```

```
ImportError: attempted relative import with no known parent package
```

**Explanation**

- doesn't look "up" at the folder containing it, so it has no idea that a parent package even exists.  
- In the aspect of \_\_init\_\_.py, doesn’t see any directory/package

1. **The "Folder" Reality:** You see `__init__.py` inside `my_package`.
2. **The "Script" Reality:** When you run `python __init__.py`, Python ignores the `my_package` folder. It thinks `__init__.py` is the top-level king of the hill.
3. **The Conflict:** When that file says `from . import utils`, Python looks for a parent. Since it thinks it's at the top, it says: *"Parent? What parent? I'm the only one here!"* — and crashes.

---

## \_\_all\_\_

```python
# app > schemas > __init__.py
from .users import UserBase, UserCreate, UserUpdate, UserLogin, UserRes...

__all__ = ["UserBase", "UserCreate", "UserUpdate", "UserLogin", "UserRe...
```

- telling Python: **"Only allow these specific things to be exported."**

---
### Without  \_\_all\_\_

```python
from package import *
```

- import everything 

Example

\_\_init\_\_.py

```python
import os
import sys
import datetime
from .users import UserBase

# No __all__ defined here
```

Developer users your package:

main.py

```python
from my_package import *

# The developer wanted UserBase, but now they also have:
# os, sys, and datetime
```

#### Bad:

- **Shadowing:** If the developer already had a variable named `os` (maybe for "Operating System" strings), your `import *` just **overwrote** their variable with the actual Python `os` module.  
- **Confusion:** If they type `os.` and hit autocomplete, they see a massive list of functions. They might think, *"Wait, did I import os? Where did this come from?"*  
- **loat:** Your script's memory now holds references to modules you never intended to use in that specific file.

---
