---
title: os module 與 .env
aliases: [os module, os.environ]
tags: [python, config]
created: 2026-08-03
related: ["[[02-env-variables]]"]
---

# os & .env

## os

- Python code 和作業系統之間的介面

---
## os 可以做什麼？

1. 目錄導覽（目前的 working directory）
2. 處理路徑
3. 檔案系統的操作（mkdir）
4. 管理環境變數

---
## 管理環境變數

### os.environ

- 系統設定的 dictionary
- 所有環境變數的 mapping
- 存在 RAM 裡

**set 和 get**

```python
import os, getpass

def _set_env(var: str):
    if not os.environ.get(var):
        os.environ[var] = getpass.getpass(f"{var}: ")

_set_env("GOOGLE_API_KEY")
```

---
### os.getenv

- 查詢 secret 或設定的簡便方式，不會有 crash 的風險
- 作用類似 **os.environ**

**1. 語法**

```python
import os

# Syntax: os.getenv(key, default=None)
api_key = os.getenv("GOOGLE_API_KEY", "missing_key")
```

- `key`：要找的環境變數名稱（例如 `PORT`、`DB_URL`）。
- `default`：（選填）找不到 key 時回傳什麼。不寫就回傳 `None`。

---
### 差別（os.getenv() vs os.environ[]）

| 語法 | 行為 | 用途 |
| :---- | :---- | :---- |
| `os.environ["KEY"]` | **Crash**（拋出 `KeyError`） | **必要**的項目（例如 DB password） |
| `os.getenv("KEY")` | **回傳** `None`（不會 crash） | **選填**的項目（例如 log level） |
