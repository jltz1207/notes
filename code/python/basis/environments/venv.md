# venv

## Virtual Environment (Venv) 

- Folder inside your project that contains its own copy of the Python interpreter and its own set of libraries

**Without venv**: Every project on your computer shares the same "backpack" of tools. If one project needs Version 1.1 and another needs Version 1.2, everything breaks.

**With venv:** Every project has its own private "toolbox."

---

## Setup venv with uv (latest way)

1. pip install uv (install uv in the global environment), **uv self update** (to latest version)

2. uv init 

| It essentially transforms an empty folder into a fully configured Python project, saving you from having to manually create configuration files or set up directory structures. Think of it as the "getting started" button for your codebase. |
| :---- |

3. uv venv (create venv directory)

4. uv add python-dotenv

5. uv add \-r requirement.txt

`uv` automatically looks for a virtual environment. If it doesn't find one, it **creates it for you**, activates it, installs the library, and creates a "lockfile" (to remember the version) all in one go.

---

## Setup venv with pip (older way)

1. python \-m venv venv  
- This tells Python to run the "venv" module to create a new folder named venv inside your project directory.  
- **Results:** New Folder contains a copy of python.exe and a site-packages folder where your libraries will live.

2. .\\venv\\Scripts\\Activate.ps1  
- changes your terminal's settings so that whenever you type `python` or `pip`, it uses the versions **inside that folder**, not the global ones.

3. pip install python-dotenv  
- Since you are now "active" inside the venv, `pip` looks at the local `site-packages` folder. It sees that it's empty, so it downloads and installs the library **right there** in your project folder.

![][image21]

---

![][image22]

[image21]: ../images/image21.png
[image22]: ../images/image22.png
