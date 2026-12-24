# \_\_init\_\_.py

## Definition

**\_\_init\_\_.py** is the "Passport" for your folders. It tells the Python interpreter: *"This folder isn't just a collection of random files; it is a **Package** that can be imported."*

---
## What does it actually do?

### A. The Package Marker (Primary Role)

When you try to run `from app.api import users`, Python first looks into the `app` folder. If it doesn't find `__init__.py`, it might treat the folder as a "Namespace Package" (which has different rules) or refuse to see it as an importable module entirely.

> **Rule of Thumb:** Every folder in your `app/` directory should have an `__init__.py` file (even if it's empty) to ensure your imports work consistently.

---
### B. The Initialization Script

The code inside `__init__.py` runs **automatically** the very first time anyone imports that package.

* **C\# Analogy:** It’s like a **Static Constructor** for an entire folder.  
* **Use Case:** If you have a `db/` folder, you might put a `print("Database Layer Initialized")` in its `__init__.py`.
