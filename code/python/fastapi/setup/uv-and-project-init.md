# Setup

## Description

uv 

- package manager  
- similar to npm

![][image1]

---

## Setup

### \# 1.download uv on web

### \# 2\. Initialize the pyproject.toml (Your .csproj)

uv init

### \# 3\. Add the Core Dependencies

uv add \-r requirements.txt

### \# add Folder Structure

mkdir app, app/api, app/api/v1, app/api/v1/endpoints, app/core, app/db, app/models, app/schemas, app/services, app/tests; new-item app/\_\_init\_\_.py, app/main.py, app/api/\_\_init\_\_.py, app/api/v1/\_\_init\_\_.py, app/api/v1/api.py, app/core/\_\_init\_\_.py, app/core/config.py, app/db/\_\_init\_\_.py, app/db/session.py, app/models/\_\_init\_\_.py, app/schemas/\_\_init\_\_.py, app/services/\_\_init\_\_.py, .env \-ItemType File

### START COMMAND

 uv run fastapi dev app/main.py \--app app

[image1]: ../images/image1.png
