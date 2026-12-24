---
title: Router 結構與 tags
aliases: [APIRouter, include_router, tags]
tags: [python, fastapi, routing]
created: 2026-08-03
related: ["[[02-router-assembly-example]]"]
---

# Router(API)

## 資料夾結構

```text
    ├── api/               # Controllers / Routing Layer
    │   ├── __init__.py
    │   ├── v1/            # Versioning
    │   │   ├── api.py     # Main router assembly
    │   │   └── endpoints/ # Individual Route files
    │   │       ├── users.py
    │   │       └── ai_tasks.py
```

---
## 要掌握的重點

**1. Routing：導覽層**

FastAPI 的 routing 不只是 URL 路徑，也包括怎麼把各種 AI 功能分成有邏輯的群組。

**要掌握的概念：**

- **Path 和 query parameter**：
  - *Path*：`/users/{user_id}`（特定的資源）。
  - *Query*：`/users?limit=10`（過濾 / 分頁）。
- **APIRouter（拆分 controller）**：怎麼用 `app.include_router()`，避免 `main.py` 變成 2,000 行。
- **Tags 和 metadata**：怎麼用 `tags=["AI"]` 參數，讓 Swagger UI（OpenAPI）對 frontend 同事來說保持整齊。
- **Status code**：用 decorator 的 `status_code` 參數，分清楚什麼時候回傳 `201 Created`、什麼時候回傳 `200 OK`。

---
## include_router()

### app.include_router()

- 把 route 拆成較小的檔案，再用 `app.include_router()` 接進主應用程式。

(main.py)

```python
app = FastAPI()

# Include the routers with prefixes and tags
app.include_router(
    users.router,
    prefix="/users",
    tags=["Users"]
)
```

- import 各個 router 並註冊，這是 **routing assembly** 階段。

(api.py)

```python
api_router = APIRouter()
api_router.include_router(users.router, prefix="/users", tags=["Users"])
```

- 可以把另一個檔案定義的一組 route（sub-router），接到更大的 router 或主應用程式。

---
### v1

- **`v1` 的解法**：舊邏輯留在 `/v1/users`，改良後的新邏輯放在 `/v2/users`。使用者有時間遷移，他們的 app 也不會壞掉。

---
## Tags 和 metadata

兩者主要控制 API 在自動產生的 **Swagger UI** 怎麼呈現，讓 API 的文件更完整、專業。

- Tags：把 endpoint 分組。
- Metadata：說明各組的內容。

---
### Tags：分組

- 把相關的 endpoint 放在一起
- 畫面上的差別：
  ![Swagger UI 的 Users 區塊：GET /api/v1/users/（Get Users）和 GET /api/v1/users/info（Getinfo）](images/image28.png)

```python
# app/api/v1/endpoints/users.py
router = APIRouter(tags=["Users"]) # Everything in this file is now 'Tagged' as Users

@router.get("/")
async def get_users():
    return {"message": "All users"}
```

```python
api_router.include_router(users.router, prefix="/users", tags=["Users"])
```

---
### Metadata：詳細說明

- 替 API 加上詳細描述、摘要和外部連結。可以替**整個 app** 或**特定的 tag** 定義 metadata

```python
tags_metadata = [
    {
        "name": "Users",
        "description": "Operations with **Users**. The *login* logic is also handled here.",
    },
    {
        "name": "AI",
        "description": "Powerful AI processing endpoints.",
        "externalDocs": {
            "description": "Learn more about our AI Model",
            "url": "https://openai.com",
        },
    },
]

app = FastAPI(openapi_tags=tags_metadata)
```

**畫面上的差別：**

![Swagger UI 的 AI tag：旁邊有描述 Powerful AI processing endpoints. 和連結 Learn more about our AI Model](images/image32.png)
