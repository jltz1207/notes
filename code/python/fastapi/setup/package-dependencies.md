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

![][image5]  
---

## The `pyproject.toml` (Your new `.csproj`)

![][image6]

---

## uv (CLI)

![][image7]  
![][image8]

---

.venv (Virtual Environment \~/bin)  
![][image9]

[image5]: ../images/image5.png
[image6]: ../images/image6.png
[image7]: ../images/image7.png
[image8]: ../images/image8.png
[image9]: ../images/image9.png
