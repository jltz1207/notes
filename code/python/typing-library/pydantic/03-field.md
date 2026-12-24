---
title: Pydantic Field
aliases: [Field, field constraints]
tags: [python, pydantic]
created: 2026-08-03
related: ["[[02-basemodel]]", "[[04-model-dump]]"]
---

# Field

## `Field` 功能總覽

| 類別 | 參數 | 用途 |
| :---- | :---- | :---- |
| **數字** | gt, lt, ge, le, multiple_of | 價格、年齡、數量 |
| **字串** | min_length, max_length, pattern | 使用者名稱、代碼、ID |
| **Metadata** | title, description, examples | 文件、產生 UI |
| **對應** | alias, validation_alias | 接收命名不符合 Python 慣例的 API |
| **機密** | exclude | 隱藏 password / token |

---
## 數字的限制

處理數字時常要限制範圍，`Field` 提供幾個簡寫參數：

- `gt` / `ge`：大於 / 大於或等於
- `lt` / `le`：小於 / 小於或等於
- `multiple_of`：必須是某個數的倍數

```python
from pydantic import BaseModel, Field

class InventoryItem(BaseModel):
    quantity: int = Field(ge=0, le=1000)
    price: float = Field(gt=0)
    batch_number: int = Field(multiple_of=10)
```

---
## 字串的限制

字串是最常出現「髒」資料的地方。`Field` 可以強制格式，不用每次自己寫 regex（但也可以寫）。

- `min_length` / `max_length`：最短 / 最長長度。
- `pattern`：用 regular expression（regex）強制特定格式（例如 hex 色碼或特定的 ID 格式）。

```python
class Profile(BaseModel):
    username: str = Field(min_length=3, max_length=15)
    hex_color: str = Field(pattern=r"^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$")
```

---
## Metadata 與文件

- 替資料加上額外的說明
- 其他工具（例如 FastAPI 或文件產生器）用它向人（和其他開發者）解釋資料代表什麼

- `title` / `description`：替欄位加上人看得懂的說明。
- `examples`：API 文件用的範例值。
- `alias`：Python code 用 `snake_case`，但你接收的 API 用 `camelCase` 時很有用。

---
### Code 範例

```python
from pydantic import BaseModel, Field

class APIResponse(BaseModel):
    status_code: int = Field(
        title="HTTP Status Code",
        description="The standard web status code for the response",
        examples=[200, 404, 500]
    )
    payload: dict = Field(
        description="The actual data returned from the database",
        deprecated=True # Signals to others to stop using this field
    )
```

```python
first_name: str = Field(alias="FirstName")
```

**額外的自訂 metadata（json_schema_extra）**

- 標準欄位（title、description、examples）不夠用時，可以用 json_schema_extra 加任何東西

```python
class UIComponent(BaseModel):
    username: str = Field(
        json_schema_extra={
            "icon": "user-avatar",
            "ui_section": "header",
            "searchable": True
        }
    )
```

---
## 預設值與 default_factory

- **default**：code 一開始執行時計算**一次**。
- **default_factory**：建立 object 時才計算。

**3. `default_factory`**

這是最重要的部分。

- `default`（例如 `default="123"`）是**靜態**的：每個新 user 一開始都是 "123"，除非你改掉。
- `default_factory` 是**動態**的：它接收一個 function（factory），每次建立新的 object 都執行一次，所以不會有兩個 user 意外共用同一個 ID。

---
### Code

```python
from datetime import datetime
from uuid import uuid4

class LogEntry(BaseModel):
    uid: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.now)
    tags: list[str] = Field(default_factory=list)
```

---
## 控制 serialization

- 用 **Field** 告訴 Pydantic：把 model 轉回 dictionary 或 JSON 時要怎麼處理
- **exclude**：設成 True 時，呼叫 ***model_dump()*** 會略過這個欄位。適合 password 之類的敏感資料。

```python
class UserAccount(BaseModel):
    username: str
    password_hash: str = Field(exclude=True)
```
