---
title: __init__.py
aliases: [__init__.py, package marker]
tags: [python, fastapi, package]
created: 2026-08-03
related: ["[[03-folder-structure]]", "[[02-package-dependencies]]"]
---

# `__init__.py`

## 定義

**`__init__.py`** 告訴 Python interpreter：*「這個資料夾不是一堆隨意的檔案，而是可以 import 的 **package**。」*

---
## 它實際上做什麼？

### A. 標記 package（主要作用）

執行 `from app.api import users` 時，Python 先看 `app` 資料夾。沒有 `__init__.py` 時，可能把資料夾當成 "Namespace Package"（規則不同），或完全不當成可以 import 的 module。

> **經驗法則**：`app/` 目錄裡的每個資料夾都應該有 `__init__.py`（空的也可以），import 才會一致。

---
### B. 初始化 script

第一次有人 import 這個 package 時，`__init__.py` 裡的 code 會**自動**執行。

* **對照 C#**：像是整個資料夾的 **static constructor**。
* **用途**：例如 `db/` 資料夾的 `__init__.py` 可以放 `print("Database Layer Initialized")`。
