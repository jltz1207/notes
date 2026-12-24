---
title: FastAPI 執行與 debug
aliases: [main:app, run and debug]
tags: [python, fastapi, debugging]
created: 2026-08-03
related: ["[[02-running-uvicorn]]"]
---

# Run and Debug

1. Python: Select Interpreter → `..venv\Scripts\python.exe`
2. "create a launch.json file" → Python → FastApi
3. 自動產生檔案：

   ```json
   {
       "version": "0.2.0",
       "configurations": [
           {
               "name": "Python: FastAPI",
               "type": "python",
               "request": "launch",
               "module": "uvicorn",
               "args": [
                   "main:app", // Replace 'main' with your filename (e.g., app:app)
                   "--reload"
               ],
               "jinja": true
           }
       ]
   }
   ```

---
## main:app

> uvicorn 本身、CLI 選項與 `--reload` / `--workers` 的說明見 [server/02-running-uvicorn.md](../server/02-running-uvicorn.md)。

告訴 server 去哪裡找應用程式的 code：

- `main`：Python **module**（檔案）。Uvicorn 在目前的目錄找 `main.py`。
- `:`：分隔檔案和裡面的 object。
- `app`：`main.py` 裡存放 FastAPI instance 的**變數**。

```text
LoginFastapi/            <-- You are here in your terminal
├── .venv/
├── pyproject.toml
├── app/                 <-- This is a "Package"
│   ├── __init__.py
│   ├── main.py          <-- This is the "Module"
│   └── models.py
```

- 這種結構要寫 app.main:app
