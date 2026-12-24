# Package Dependencies

## The "Package Mapping"

### C\# & Python

| Feature | .NET / C\# | Python (Modern 2026\) |
| :---- | :---- | :---- |
| **Package Repository** | NuGet.org | **PyPI** (Python Package Index) |
| **Project File** | MyProject.csproj | **pyproject.toml** |
| **Lock File** | packages.lock.json | **uv.lock** or poetry.lock |
| **CLI Tool** | dotnet add package | **uv add** or pip install |
| **Isolation** | Global Assembly Cache / Local | **Virtual Environments (.venv)** |

---
### Javascript & Python

| Feature | Node.js (JS) | FastAPI (Modern Python) |
| :---- | :---- | :---- |
| **Project Manifest** | package.json | **pyproject.toml** |
| **Lock File** | package-lock.json | **uv.lock** (or poetry.lock) |
| **Dependencies** | "dependencies": { ... } | dependencies \= \[ ... \] |
| **Dev Dependencies** | "devDependencies": { ... } | dev-dependencies \= \[ ... \] |
| **Scripts** | "scripts": { "start": "..." } | \[tool.uv.scripts\] |

---

## why Lock File?

**1. The Problem: "It Works on My Machine"**

In a standard manifest file, you might define a dependency like this:

`fastapi >= 0.115.0` — Manifest provides range

If you install this today, you might get version **0.115.1**. If your colleague in Hong Kong installs it next week, they might get **0.116.0** because it's the "latest" version that fits your rule. If 0.116.0 has a bug, their app breaks while yours works perfectly.

**2. The Solution: Deterministic Builds**

The lock file solves this by recording the **exact version** and the **exact hash** of every single package and its sub-dependencies.

| Feature | Project Manifest (`pyproject.toml`) | Lock File (`uv.lock`) |
| --- | --- | --- |
| **Intent** | High-level (e.g., "I need a database driver"). | Low-level (e.g., "Use version 1.4.2"). |
| **Flexibility** | Ranges allowed (e.g., `^1.0.0`). | **Zero flexibility. Frozen.** |
| **Sub-deps** | Usually hidden. | Lists every "grandchild" dependency. |
| **Security** | None. | Contains **Hashes** to prevent malicious code injection. |

---

## The `pyproject.toml` (Your new `.csproj`)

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

**3. The Tool You Must Use:** `uv` **(The "Dotnet CLI" of Python)**

As a C# dev, you will hate standard Python `pip` because it's slow and global. You want `uv`. It's written in Rust and is 10-100x faster than traditional tools.

- **Install a package:** Instead of `dotnet add package OpenAI`, you run:

```bash
uv add openai
```

- **Restore packages:** Instead of `dotnet restore`, you run:

```bash
uv sync
```

- **Run the app:** Instead of `dotnet run`, you run:

```bash
uv run fastapi dev main.py
```

1. **Stop using `pip install` globally:** It's like installing every NuGet package into your Windows System32 folder. Always use a `.venv`.
2. **Commit your `uv.lock`:** Just like `packages.lock.json`, this ensures that every dev in your team (and your production server in HK) uses the exact same version of every library.
3. **Use `uv`:** It provides the "tight" feedback loop you're used to in Visual Studio.

---

.venv (Virtual Environment \~/bin)

**4. Virtual Environments: The "Local Bin" Concept**

In .NET, your dependencies are usually compiled into your `/bin` folder. In Python, we use a **Virtual Environment** (`.venv`).

- **What it is:** A hidden folder in your project that contains a private copy of the Python interpreter and all your "NuGet" packages.
- **Why:** This prevents "DLL Hell." Project A can use FastAPI 0.100 while Project B uses FastAPI 0.115 on the same machine without conflict.
