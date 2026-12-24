# uv, pip

## uv

- package manager (for project)  
- similar to npm

---
### 3. The Tool You Must Use: `uv` (The "Dotnet CLI" of Python)

As a C# dev, you will hate standard Python `pip` because it's slow and global. You want `uv`.

It's written in Rust and is 10-100x faster than traditional tools.

- **Install a package:** Instead of `dotret add package OpenAI`, you run:

  Bash
  ```bash
  uv add openai
  ```

- **Restore packages:** Instead of `dotnet restore`, you run:

  Bash
  ```bash
  uv sync
  ```

- **Run the app:** Instead of `dotnet run`, you run:

  Bash
  ```bash
  uv run fastapi dev main.py
  ```

1. **Stop using `pip install` globally:** It's like installing every NuGet package into your Windows System32 folder. Always use a `.venv`.
2. **Commit your `uv.lock`:** Just like `packages.lock.json`, this ensures that every dev in your team (and your production server in HK) uses the exact same version of every library.
3. **Use `uv`:** It provides the "tight" feedback loop you're used to in Visual Studio.

---

## Core Difference

 

| Feature | pip | uv |
| :---- | :---- | :---- |
| **Speed** | Standard (can be slow) | **Extremely Fast** (often 10-100x faster) |
| **Written In** | Python | **Rust** |
| **Scope** | Only installs packages | Manages **Python versions, venvs, and installs** |
| **Reliability** | Can have "dependency hell" | Uses a sophisticated "resolver" to prevent conflicts |
| **Cleanup** | Leaves files everywhere | Uses a global cache (saves disk space) |

---

## Why uv so popular?

- **No "Python Not Found" errors:** `uv` can actually download and install Python itself. If you need Python 3.12 but only have 3.10, you just type `uv python install 3.12`.  
    
- **Disk Space:** If you have 10 projects using `python-dotenv`, `pip` downloads it 10 times. `uv` downloads it **once** in a central cache and "links" it to your projects, saving Gigabytes of space.  
    
- **Single Binary:** You don't even need Python installed to install `uv`. It’s a single file that manages everything else.

---

