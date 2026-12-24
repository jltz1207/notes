# File

## Steps for setup

### 1\. Image Folder

```python
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI

app = FastAPI()
app.mount("/images", StaticFiles(directory="app/static/images"), name="images")
```

- “/images” \=\> **url subfolder**  
- “app/static/images” \=\> relative path from **starting point (webapi)**  
- Access via: [http://localhost:8000/images/profile.jpg](http://localhost:8000/images/profile.jpg)

---

### 2\. handle request

- form-data (including image file)  
- support by **FastAPI 0.113.0+**

#### (A) form-data

**Input**  
| Key | Value | Type |
| :---- | :---- | :---- |
| `username` | jason_dev | Text |
| `email` | jason@example.com | Text |
| `otp_type` | LOGIN | Text |
| `avatar` | [Select your image file] | File |

**Sol 1\) Pydantic \+ File**  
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

- wrap form fields into **Pydantic Model**

**Sol 2\) Pydantic**  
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

#### (B) Upload data

```python
from fastapi import UploadFile

async def create_profile(
    data:UploadFile
):
    ...
```

**or** 

```python
@app.post("/upload-raw")
async def upload_raw(request: Request):
    binary_data = await request.body()
    # Now you can save 'binary_data' using the 'wb' mode we talked about
    return {"size": len(binary_data)}
```

---

## 3\. handle file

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

- library used: pathlib, shutil
