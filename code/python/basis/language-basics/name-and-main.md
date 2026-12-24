---
title: __name__ 與 "__main__"
aliases: [__name__, __main__]
tags: [python, syntax, module]
created: 2026-08-03
related: ["[[lambda]]", "[[none-null]]"]
---

# `__name__` 和 "`__main__`"

- `__name__` 是內建的 attribute
- 在 entry point 裡，它的值是 "`__main__`"
- 在其他被 import 的檔案裡（例如 setup.py），它的值是 "setup"

---
## 用途

- 確保某些 code 只在直接執行該檔案（例如 [main.py](http://main.py)）時才跑
- 讓其他 module 可以 import 它，不會自動執行 script 層級的 code
