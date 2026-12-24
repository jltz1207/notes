---
title: 用 uv 建立 FastAPI 專案
aliases: [uv init, uv add]
tags: [python, fastapi, setup, uv]
created: 2026-08-03
related: ["[[02-package-dependencies]]"]
---

# Setup

## 說明

uv

- package manager
- 類似 npm

| 動作 | Node.js（`npm`） | Python（`uv`） |
| --- | --- | --- |
| **指令** | `npm install express` | `uv add fastapi` |
| **更新 manifest** | 更新 `package.json` 的 `dependencies` | 更新 `pyproject.toml` 的 `dependencies` |
| **Lock** | 建立 / 更新 `package-lock.json` | 建立 / 更新 `uv.lock` |
| **儲存** | 下載到 `node_modules/` | 下載到 `.venv/lib/python3.x/site-packages/` |
| **檢查** | 檢查 `npm-shrinkwrap.json`（選用） | 檢查 cryptographic hash（一定檢查） |

---
## Setup

### # 1. 從網站下載 uv

---
### # 2. 初始化 pyproject.toml（相當於 .csproj）

```shell
uv init
```

---
### # 3. 加入核心 dependency

```shell
uv add -r requirements.txt
```

---
### # 建立資料夾結構

```powershell
mkdir app, app/api, app/api/v1, app/api/v1/endpoints, app/core, app/db, app/models, app/schemas, app/services, app/tests; new-item app/__init__.py, app/main.py, app/api/__init__.py, app/api/v1/__init__.py, app/api/v1/api.py, app/core/__init__.py, app/core/config.py, app/db/__init__.py, app/db/session.py, app/models/__init__.py, app/schemas/__init__.py, app/services/__init__.py, .env -ItemType File
```

---
### 啟動指令（START COMMAND）

```shell
uv run fastapi dev app/main.py --app app
```
