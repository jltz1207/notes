---
title: pathlib
aliases: [pathlib, Path]
tags: [python, path]
created: 2026-08-22
related: ["[[01-os-module]]"]
---

## 核心概念：路徑是物件，不是字串

`pathlib` 是 Python 3.4 引入的模組，把「路徑」從**字串**升級為**物件**。這個轉變帶來的差異，跟把 SQL 從字串拼接改成 ORM 是同一類的改進——不只是語法糖，而是把隱含的規則變成型別可以檢查的東西。

舊寫法的問題：

```python
import os

# String concatenation: fragile, platform-dependent
path = base_dir + "/" + "chroma_db" + "/" + "index.sqlite"

# os.path is better but verbose and stringly-typed
path = os.path.join(base_dir, "chroma_db", "index.sqlite")
parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
```

`os.path` 是一堆對字串操作的**函式**，路徑本身沒有任何行為。`pathlib` 把這些函式變成路徑物件的**方法**，可以串接。

```python
from pathlib import Path

path = Path(base_dir) / "chroma_db" / "index.sqlite"
parent = Path(__file__).resolve().parent.parent
```

---
## `/` 運算子

這是 `pathlib` 最顯眼的特徵。`Path` 覆寫了 `__truediv__`，所以除法運算子變成路徑拼接：

```python
root = Path("C:/Users/user/Documents")
db = root / "chroma_db"          # Path('C:/Users/user/Documents/chroma_db')
file = db / "chroma.sqlite3"     # Path('C:/Users/user/Documents/chroma_db/chroma.sqlite3')
```

不管你寫 `/` 還是 `\`，輸出都會用該平台的正確分隔符號。這就是為什麼跨平台不用改程式碼——你在 Windows 開發、部署到 Linux，同一行 `PROJECT_ROOT / "chroma_db"` 兩邊都對。

> 注意 `/` 的左邊必須是 `Path` 物件。`"some/str" / Path("x")` 會失敗，要用 `Path("some/str") / "x"`。

---
## 常用屬性

用 `/home/jason/projects/rag/data/report.pdf` 當例子：

| 屬性 | 回傳 | 型別 |
|---|---|---|
| `.name` | `report.pdf` | str |
| `.stem` | `report` | str |
| `.suffix` | `.pdf` | str |
| `.suffixes` | `['.pdf']` | list[str] |
| `.parent` | `/home/jason/projects/rag/data` | **Path** |
| `.parents[1]` | `/home/jason/projects/rag` | Path |
| `.parts` | `('/', 'home', 'jason', ...)` | tuple[str] |
| `.stem` + `.suffix` | 合起來等於 `.name` | — |

關鍵是 **`.parent` 回傳 `Path` 而非 `str`**，所以可以繼續串：

```python
Path(__file__).resolve().parent.parent / "chroma_db"
```

`.parents` 是一個可迭代序列，這就是為什麼前面那個 `find_project_root()` 能用 `for parent in Path(__file__).resolve().parents` 一路往上走。

`.suffixes` 對 `archive.tar.gz` 這種會回傳 `['.tar', '.gz']`，而 `.suffix` 只給 `.gz`——處理壓縮檔時要注意這個差異。

---
## `.resolve()` 到底做什麼

三件事：轉絕對路徑、展開 `..` 和 `.`、解析 symlink。

```python
Path("./chroma_db").resolve()
# → WindowsPath('C:/Users/user/Documents/jason-codespace/chroma_db')
# 但這取決於 CWD！
```

這正是你前面踩到的坑的本質：**相對路徑的解析基準是 CWD，不是原始碼位置**。`resolve()` 只是把當下的 CWD 固定下來，並不能解決 CWD 本身就是錯的問題——所以才要用 `__file__` 當錨點。

相關但不同的三個方法：

| 方法 | 行為 | 檔案不存在時 |
|---|---|---|
| `.resolve()` | 絕對化 + 解析 symlink | 正常運作（Python 3.6+） |
| `.absolute()` | 只絕對化，**不**清理 `..` | 正常 |
| `.expanduser()` | 展開 `~` 成家目錄 | 正常 |

處理使用者輸入的路徑時，慣例是 `Path(user_input).expanduser().resolve()`。

---
## 查詢與操作

```python
p = Path("./chroma_db")

p.exists()      # bool
p.is_file()
p.is_dir()
p.stat().st_size    # bytes
p.stat().st_mtime   # 修改時間 (timestamp)
```

```python
p.mkdir(parents=True, exist_ok=True)   # 等同 mkdir -p
p.unlink(missing_ok=True)              # 刪檔，不存在也不報錯
p.rename(new_path)
```

`parents=True` 會建立中間所有層級，`exist_ok=True` 讓已存在時不拋 `FileExistsError`。兩個一起用就是「確保這個目錄存在」的標準寫法——這在 ingestion pipeline 啟動時很常用。

> `.mkdir()` 只能建目錄。要刪非空目錄仍需 `shutil.rmtree()`，`pathlib` 沒有提供。

---
## 讀寫的捷徑

小檔案可以省掉 `open()`：

```python
text = Path("config.json").read_text(encoding="utf-8")
Path("out.md").write_text(content, encoding="utf-8")

blob = Path("model.onnx").read_bytes()
```

> [!warning] Windows 上一定要指定 `encoding="utf-8"`
> 不指定的話用的是 `locale.getpreferredencoding()`，在繁中 Windows 是 **cp950（Big5）**。讀 UTF-8 的繁中檔案會拋 `UnicodeDecodeError`，或更糟——靜靜地讀成亂碼。這是你處理中文文件 ingestion 時的高頻地雷。
>
> Python 3.15 起預設會改成 UTF-8（PEP 686），但現在還是要明寫。

需要串流或逐行處理大檔時，還是要用 `with p.open(encoding="utf-8") as f:`。

---
## 遍歷檔案

```python
p = Path("./data")

list(p.iterdir())              # 只有直接子項，不遞迴
list(p.glob("*.pdf"))          # 當層 pdf
list(p.rglob("*.pdf"))         # 遞迴所有子目錄
list(p.glob("**/*.pdf"))       # 同上，rglob 是這個的縮寫
```

這幾個回傳的都是 **generator**，不是 list。對大目錄來說是好事（記憶體友善），但也代表你不能重複迭代，需要多次使用要先 `list()` 起來。

對你的 ingestion pipeline 來說，典型用法是：

```python
DATA_DIR = PROJECT_ROOT / "data"

pdf_files = sorted(DATA_DIR.rglob("*.pdf"))
for pdf in pdf_files:
    loader = PyPDFLoader(str(pdf))
    ...
```

`sorted()` 很重要——`glob` 的順序**不保證**，不排序的話每次 ingestion 的 document 順序可能不同。如果你用 index 當 chunk id 的一部分，這會讓 id 不穩定，破壞前面提到的 idempotent 重跑。

---
## `Path` vs `str` 的邊界

`Path` 實作了 `os.PathLike`，所以標準函式庫大多能直接吃：

```python
open(p)                    # ✅
json.load(p.open())        # ✅
os.path.join(p, "x")       # ✅ 但回傳 str
```

問題出在**第三方套件**。很多套件內部用 `isinstance(x, str)` 檢查，或直接對參數做字串操作，傳 `Path` 就會炸。你已經遇過的例子：

```python
Chroma(persist_directory=str(CHROMA_DIR))   # 需要 str()
PyPDFLoader(str(pdf_path))                  # 需要 str()
```

**慣用做法：內部一律用 `Path` 運算，只在傳給外部 API 的邊界轉成 `str`。** 這跟 DDD 裡「domain model 用富型別、邊界才做序列化」是同一個模式。

---
## 三個子類別

```python
Path("x")          # 自動變成 PosixPath 或 WindowsPath
PurePath("x")      # 純路徑運算，不碰檔案系統
PurePosixPath("x") # 在 Windows 上也能操作 Linux 風格路徑
```

`PurePath` 系列的用途是**在 A 平台上處理 B 平台的路徑**。你在 Windows 開發但要產生 Linux 部署的設定檔時會用到：

```python
from pathlib import PurePosixPath

# Generate a container path from Windows, without touching the local FS
container_path = PurePosixPath("/app/data") / filename
```

直接用 `Path` 的話，在 Windows 上會產出 `\app\data\...`，寫進 Dockerfile 或 config 就錯了。

---
## 對照速查

| 舊寫法 | pathlib |
|---|---|
| `os.path.join(a, b)` | `Path(a) / b` |
| `os.path.abspath(p)` | `Path(p).resolve()` |
| `os.path.dirname(p)` | `Path(p).parent` |
| `os.path.basename(p)` | `Path(p).name` |
| `os.path.splitext(p)[0]` | `Path(p).stem` |
| `os.path.exists(p)` | `Path(p).exists()` |
| `os.makedirs(p, exist_ok=True)` | `Path(p).mkdir(parents=True, exist_ok=True)` |
| `glob.glob(f"{p}/**/*.py", recursive=True)` | `Path(p).rglob("*.py")` |
| `os.remove(p)` | `Path(p).unlink()` |
| `open(p).read()` | `Path(p).read_text(encoding="utf-8")` |

`shutil` 的功能（`copy`、`move`、`rmtree`）**沒有**被 `pathlib` 吸收，那些仍要用 `shutil`，但可以直接傳 `Path` 進去。

---

需要的話我可以把這整理成 Obsidian 筆記格式，加上 `[VERIFY]` 標記和跟 AsistAi 專案結構的對照。