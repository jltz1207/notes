# File

## Steps for setup

### 1\. Image Folder

from fastapi.staticfiles import StaticFiles  
from fastapi import FastAPI

app \= FastAPI()  
app.mount("/images", StaticFiles(directory="app/static/images"), name="images")

- “/images” \=\> **url subfolder**  
- “app/static/images” \=\> relative path from **starting point (webapi)**  
- Access via: [http://localhost:8000/images/profile.jpg](http://localhost:8000/images/profile.jpg)

---

### 2\. handle request

- form-data (including image file)  
- support by **FastAPI 0.113.0+**

#### (A) form-data

**Input**  
![][image61]

**Sol 1\) Pydantic \+ File**  
![][image62]

- wrap form fields into **Pydantic Model**

**Sol 2\) Pydantic**  
![][image63]

---

#### (B) Upload data

from fastapi import UploadFile

async def create\_profile(  
    data:UploadFile  
):

**or** 

**![][image64]**

## ---

## 3\. handle file

![][image65]

- library used: pathlib, shutil

[image61]: ../images/image61.png
[image62]: ../images/image62.png
[image63]: ../images/image63.png
[image64]: ../images/image64.png
[image65]: ../images/image65.png
