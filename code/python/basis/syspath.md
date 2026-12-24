---
title: Python -m 與直接執行檔案的差異
aliases: [sys.path, python -m]
tags: [python, import, module]
created: 2026-08-17
related: ["[[02-import-styles]]", "[[01-packages-and-init]]"]
---

# Python `-m` 與直接執行檔案的差異

> [!abstract] 一句話總結
> `-m` 把參數當作 **module path** 用 import 機制解析，`sys.path[0]` 放的是 **CWD**；直接執行檔案則把 `sys.path[0]` 設成 **腳本所在目錄**，導致從專案根目錄開始的 import 全部找不到。

---
## 1. 語法層面

```bash
py ingestion/loader.py      # 檔案路徑 → 當「腳本」執行
py -m ingestion.loader      # module 路徑 → 走 import 機制
```

分隔符號不同不是巧合：

| | 分隔符 | 副檔名 | 解析者 |
|---|---|---|---|
| 檔案路徑 | `/` 或 `\` | 要 `.py` | 檔案系統 |
| module 路徑 | `.` | 不要 `.py` | import machinery |

---
## 2. 核心差異：`sys.path[0]` 放什麼

這是 90% 的 `ModuleNotFoundError` 的根因。

| 執行方式 | `sys.path[0]` |
|---|---|
| `py ingestion/loader.py` | 腳本所在目錄 → `<project>/ingestion` |
| `py -m ingestion.loader` | 目前工作目錄 CWD → `<project>` |

所以：

```text
project/
├── ingestion/
│   └── loader.py      ← from core.config import settings
└── core/
    └── config.py
```

- 直接執行 → `sys.path[0] = project/ingestion` → 看不到 `core/` → **炸**
- `-m`（站在 `project/`）→ `sys.path[0] = project` → `core` 是 top-level package → **OK**

---
### 驗證方法（read-then-verify）

在目標模組開頭加一行：

```python
import sys; print("sys.path[0] =", sys.path[0])
```

兩種方式各跑一次，差異直接肉眼可見。

> [!warning] `-m` 的前提是 CWD 正確
> `-m` 修的是「起點」，不是「魔法」。如果 CWD 不是專案根目錄，一樣會失敗。真正的規則是：**CWD 必須是能看到所有 top-level package 的那一層**。

---
## 3. 連帶影響：package context

| | 直接執行檔案 | `-m` |
|---|---|---|
| `__name__` | `"__main__"` | `"__main__"` |
| `__package__` | `None` 或 `""` | `"ingestion"`（正確設定） |
| `ingestion/__init__.py` | **不會**執行 | **會**執行（整條 package 鏈都 import） |
| relative import `from .utils import x` | ✗ `attempted relative import with no known parent package` | ✓ |

重點：

- `if __name__ == "__main__":` 這個 guard 在**兩種模式下都會觸發**，所以它不是判斷依據。
- relative import 失敗的錯誤訊息很有辨識度，看到 `no known parent package` 就知道是這題。

---
## 4. `-m` 跑 package 本身

若目標是 package 而非 module：

```bash
py -m ingestion       # 執行 ingestion/__main__.py
```

這正是這些常見指令的運作方式：

```bash
py -m http.server
py -m pytest
py -m venv .venv
```