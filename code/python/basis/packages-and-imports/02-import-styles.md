---
title: Absolute 與 relative import
aliases: [absolute import, relative import]
tags: [python, import, package]
created: 2026-08-03
related: ["[[01-packages-and-init]]"]
---

# Absolute vs Relative Imports

## Absolute import

寫出從專案根目錄或 site-packages 資料夾開始的完整路徑。

* **例子**：`from my_app.utils import helper`
* **優點**：很清楚；搬動做 import 的檔案，不會壞掉。
* **缺點**：最上層的 package 改名時，每個 import 都要改。

---
## Relative import

用點（.）表示目前的 package 和上層的 package。

* **例子**：`from . import helper`（同一個資料夾）或 `from ..auth import login`（往上一層）。
* **優點**：簡潔；package 可以搬移（主資料夾很容易改名）。
* **缺點**：**重要限制**：檔案必須作為 package 的一部分被 import 才能用。包含 relative import 的檔案，不能直接用 `python file.py` 執行。

---
# 存取 package 裡的 object

一般情況

```python
from app.db.session import Base
```

直接存取 object（例子）

```python
import app
app.db.session.Base
```

---
## 使用情境

### 不同 package 有同名的 object

1. from enum import Enum
2. from sqlalchemy import Enum

**解法**

1. **import enum**
- **用 enum.Enum 存取第一個 package 的 Enum**
