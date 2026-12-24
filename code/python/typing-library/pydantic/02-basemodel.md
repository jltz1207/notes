---
title: Pydantic BaseModel
aliases: [BaseModel, model validation]
tags: [python, pydantic]
created: 2026-08-03
related: ["[[03-field]]"]
---

# BaseModel

## BaseModel

```python
from pydantic import BaseModel

class User(BaseModel):
    id: int
    name: str
    is_active: bool = True  # Default value
```

- 定義一個繼承 BaseModel 的 class
- 是 Pydantic 所有功能的基礎

---
## 強大的地方

1. **資料驗證**

2. **型別轉換（type coercion）**：傳入 id="123"（字串）時，Pydantic 會自動轉成整數 123。

   ```python
   # Pydantic handles all of these automatically:
   s = Settings(volume="11", debug_mode="yes")
   # Result: volume=11, debug_mode=True
   ```

---
## 生命週期（從原始輸入到驗證過的 object）

- **解析（parsing）**：接收輸入（例如 dictionary 或 JSON）。
- **轉換（coercion）**：嘗試轉換型別（例如把字串 `"10"` 變成整數 `10`）。
- **驗證（validation）**：檢查資料符不符合限制（例如 `min_length` 或自訂的 validator）。
- **建立（construction）**：全部通過就建立 object instance；沒通過就立刻拋出 `ValidationError`。
