# uv, pip

## uv

- package manager (for project)  
- similar to npm

![][image19]  
![][image20]  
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

[image19]: ../images/image19.png
[image20]: ../images/image20.png
