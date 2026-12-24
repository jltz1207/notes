# Absolute vs Relative Imports

## Absolute Imports

These specify the full path from the project's root or the site-packages folder.

* **Example:** `from my_app.utils import helper`  
* **Pros:** Very clear; won't break if you move the file doing the importing.  
* **Cons:** If you rename your top-level package, you have to change every import.

---
## Relative Imports

These use dots (.) to indicate the current and parent packages.

* **Example:** `from . import helper` (Same folder) or `from ..auth import login` (Up one folder).  
* **Pros:** Concise; makes the package "portable" (you can rename the main folder easily).  
* **Cons:** **Crucial Constraint:** They only work if the file is imported as part of a package. You cannot run a file containing relative imports directly with `python file.py`.

---
# Accessing Package Object

General Case  

```python
from app.db.session import Base
```

Directly Acess Object (Example)  

```python
import app
app.db.session.Base
```

---

## Usecase

### using same named objects under different package

1. from enum import Enum  
2. from sqlalchemy import Enum

**Solution**

1. **import enum**  
- **enum.Enum to access the first package**
