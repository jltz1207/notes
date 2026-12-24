---
title: FastAPI 檔案上傳設定
aliases: [file upload, python-multipart]
tags: [python, fastapi, file-handling]
created: 2026-08-03
related: ["[[03-file-form-dependencies]]", "[[02-uploadfile-vs-bytes]]"]
---

# File

## 設定步驟

### 1. 圖片資料夾

```python
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI

app = FastAPI()
app.mount("/images", StaticFiles(directory="app/static/images"), name="images")
```

- "/images" → **URL 的子路徑**
- "app/static/images" → 相對於**啟動位置**（webapi）的路徑
- 存取網址：[http://localhost:8000/images/profile.jpg](http://localhost:8000/images/profile.jpg)

---
### 2. 處理 request

- form-data（包含圖片檔）
- **FastAPI 0.113.0+** 支援

#### (A) form-data

**輸入**

| Key | Value | 型別 |
| :---- | :---- | :---- |
| `username` | jason_dev | 文字 |
| `email` | jason@example.com | 文字 |
| `otp_type` | LOGIN | 文字 |
| `avatar` | [選擇圖片檔] | 檔案 |

**解法 1）Pydantic + File**

```python
from typing import Annotated
from pydantic import BaseModel
from fastapi import FastAPI, Form, File, UploadFile

class UserProfile(BaseModel):
    username: str
    email: str
    otp_type: str  # You could use the Enum we made here!

@app.post("/upload profile")
async def profile_upload(
    # 'Annotated' tells FastAPI to extract this from the Form
    profile_data: Annotated[UserProfile, Form()],
    # Files are still usually handled as separate parameters
    avatar: UploadFile = File(...)
):
    # Process the file using the shutil logic we wrote
    return {"user": profile_data.username, "file_received": avatar.filename}
```

- 把 form 欄位包成 **Pydantic model**

**解法 2）Pydantic**

```python
class UserProfile(BaseModel):
    username: str
    email: str
    otp_type: str
    # The file is now a part of the model!
    avatar: UploadFile

@app.post("/upload-profile")
async def profile_upload(
    # One parameter to rule them all
    data: Annotated[UserProfile, Form()]
):
    # Access the file through the model
    filename = data.avatar.filename
    content = await data.avatar.read()

    return {
        "username": data.username,
        "filename": filename,
        "byte_count": len(content)
    }
```

---
#### (B) 上傳資料

```python
from fastapi import UploadFile

async def create_profile(
    data:UploadFile
):
    ...
```

**或**

```python
@app.post("/upload-raw")
async def upload_raw(request: Request):
    binary_data = await request.body()
    # Now you can save 'binary_data' using the 'wb' mode we talked about
    return {"size": len(binary_data)}
```

---
## 3. 處理檔案

```python
from fastapi  import UploadFile
from typing import Optional
from pathlib import Path
import shutil
class OtherService:
  @staticmethod
  async def uploadImage(file:UploadFile, folder: str, name: Optional[str]):
    try:
      if not file:
        return None
      currentPath = str(Path(__file__).resolve())
      base_path = currentPath.split("services")[0]
      print(base_path)
      target_dir = Path(base_path) / "static" / "images" / folder
      target_dir.mkdir(parents=True, exist_ok=True)

      fileExtension = file.filename.split(".")[-1]
      fileName = f"{name}.{fileExtension}" if name else file.filename
      file_path = base_path / fileName
      # save to disk
      with open(file_path, "wb") as buffer:
        shutil.copy(file.file, buffer)
      return str(file_path)
    except:
      print("Internal Error in uploadImage")
      return None
```

- 使用的 library：pathlib、shutil
