# Run and Debug

1. Python: Select Interpreter \=\> `.\.venv\Scripts\python.exe`  
2. "create a launch.json file" \=\> Python \=\> FastApi  
3. Automatically generate a file  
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

- is a pointer that tells the server where to find the application code  
- `main`: This refers to the Python **module** (the file). Uvicorn looks for a file named `main.py` in your current directory.

  `:`: This is the separator between the file and the object inside it.

  `app`: This is the specific **variable** inside `main.py` that holds your FastAPI instance.

\~\~\~

```text
LoginFastapi/            <-- You are here in your terminal
├── .venv/
├── pyproject.toml
├── app/                 <-- This is a "Package"
│   ├── __init__.py
│   ├── main.py          <-- This is the "Module"
│   └── models.py
```

- In this case, app.main:app is needed

---
