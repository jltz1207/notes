---
title: Package Dependencies
aliases: [pyproject.toml, uv.lock, lock file]
tags: [python, fastapi, setup, uv]
created: 2026-08-03
related: ["[[04-init-py]]", "[[01-uv-and-project-init]]"]
---

# Package Dependencies

## Package 對照

### C# & Python

| 項目 | .NET / C# | Python（2026 的做法） |
| :---- | :---- | :---- |
| **Package repository** | NuGet.org | **PyPI**（Python Package Index） |
| **專案檔** | MyProject.csproj | **pyproject.toml** |
| **Lock file** | packages.lock.json | **uv.lock** 或 poetry.lock |
| **CLI tool** | dotnet add package | **uv add** 或 pip install |
| **隔離** | Global Assembly Cache / Local | **Virtual environment（.venv）** |

---
### Javascript & Python

| 項目 | Node.js（JS） | FastAPI（現代的 Python） |
| :---- | :---- | :---- |
| **專案 manifest** | package.json | **pyproject.toml** |
| **Lock file** | package-lock.json | **uv.lock**（或 poetry.lock） |
| **Dependencies** | "dependencies": { ... } | dependencies = [ ... ] |
| **Dev dependencies** | "devDependencies": { ... } | dev-dependencies = [ ... ] |
| **Scripts** | "scripts": { "start": "..." } | [tool.uv.scripts] |

---
## 為什麼需要 lock file？

**1. 問題：「我的電腦可以跑」**

標準的 manifest 可能這樣定義 dependency：

`fastapi >= 0.115.0`，manifest 給的是範圍。

- 今天安裝，可能拿到 **0.115.1**。
- 香港的同事下星期安裝，可能拿到 **0.116.0**，因為那是符合規則的「最新」版本。
- 如果 0.116.0 有 bug，同事的 app 會壞掉，你的卻完全正常。

**2. 解法：確定性的 build**

Lock file 記錄每個 package 和 sub-dependency 的**確切版本**和**確切 hash**。

| 項目 | 專案 manifest（`pyproject.toml`） | Lock file（`uv.lock`） |
| --- | --- | --- |
| **意圖** | 高階（例如「需要 database driver」） | 低階（例如「用 1.4.2 版」） |
| **彈性** | 可以寫範圍（例如 `^1.0.0`） | **沒有彈性，完全固定** |
| **Sub-dependency** | 通常看不到 | 列出每個間接的 dependency |
| **安全** | 沒有 | 包含 **hash**，防止植入惡意 code |

---
## `pyproject.toml`（相當於 `.csproj`）

```toml
[project]
name = "hk-ai-backend"
version = "0.1.0"
dependencies = [
    "fastapi[standard]>=0.115.0",
    "pydantic-settings>=2.4.0",
    "openai>=1.40.0",
    "pgvector>=0.3.0",
]

[tool.uv]
dev-dependencies = [
    "pytest>=8.0.0",
    "httpx>=0.27.0",
]
```

---
## uv (CLI)

**3. 一定要用的工具：`uv`（Python 的「Dotnet CLI」）**

從 C# 過來的人不會喜歡標準的 `pip`，因為它慢，而且預設全域安裝。該用的是 `uv`：用 Rust 寫的，比傳統工具快 10-100x。

- **安裝 package**：相當於 `dotnet add package OpenAI`：

```bash
uv add openai
```

- **還原 package**：相當於 `dotnet restore`：

```bash
uv sync
```

- **執行 app**：相當於 `dotnet run`：

```bash
uv run fastapi dev main.py
```

1. **不要全域使用 `pip install`**：就像把每個 NuGet package 都裝進 Windows 的 System32。一律使用 `.venv`。
2. **把 `uv.lock` 加進 commit**：和 `packages.lock.json` 一樣，確保團隊每個人（以及 production server）用的 library 版本完全相同。
3. **用 `uv`**：它提供和 Visual Studio 一樣快速的開發回饋。

---
## .venv（virtual environment，類似 /bin）

**4. Virtual environment：相當於本地的 bin**

.NET 的 dependency 通常編譯到 `/bin` 資料夾；Python 用 **virtual environment**（`.venv`）。

- **是什麼**：專案裡的隱藏資料夾，有自己的一份 Python interpreter 和所有 package。
- **為什麼**：避免 "DLL Hell"。同一台電腦上，Project A 用 FastAPI 0.100，Project B 用 FastAPI 0.115，不會衝突。
