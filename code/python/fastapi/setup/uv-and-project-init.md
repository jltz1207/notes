# Setup

## Description

uv 

- package manager  
- similar to npm

| Action | Node.js (`npm`) | Python (`uv`) |
| --- | --- | --- |
| **The Command** | `npm install express` | `uv add fastapi` |
| **Manifest Update** | Updates `dependencies` in `package.json` | Updates `dependencies` in `pyproject.toml` |
| **Locking** | Creates/Updates `package-lock.json` | Creates/Updates `uv.lock` |
| **Storage** | Downloads code to `node_modules/` | Downloads code to `.venv/lib/python3.x/site-packages/` |
| **Binary Check** | Checks `npm-shrinkwrap.json` (optional) | Checks cryptographic hashes (always) |

---

## Setup

### \# 1.download uv on web

---
### \# 2\. Initialize the pyproject.toml (Your .csproj)

```shell
uv init
```

---
### \# 3\. Add the Core Dependencies

```shell
uv add -r requirements.txt
```

---
### \# add Folder Structure

```powershell
mkdir app, app/api, app/api/v1, app/api/v1/endpoints, app/core, app/db, app/models, app/schemas, app/services, app/tests; new-item app/__init__.py, app/main.py, app/api/__init__.py, app/api/v1/__init__.py, app/api/v1/api.py, app/core/__init__.py, app/core/config.py, app/db/__init__.py, app/db/session.py, app/models/__init__.py, app/schemas/__init__.py, app/services/__init__.py, .env -ItemType File
```

---
### START COMMAND

```shell
uv run fastapi dev app/main.py --app app
```

