# Router(API)

## Folder Structure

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

## Key Concept to Master

**1. Routing: The "Navigation" Layer**

In FastAPI, routing is more than just URL paths; it's about how you organize your "AI Skills" into logical groups.

**Key Concepts to Master:**

- **Path & Query Parameters:** *Path:* `/users/{user_id}` (Specific resource).
  - *Query:* `/users?limit=10` (Filtering/Pagination).
- **APIRouter (The "Controller" Split):** How to use `app.include_router()` to prevent a 2,000-line `main.py`.
- **Tags & Metadata:** How to use the `tags=["AI"]` parameter so your Swagger UI (OpenAPI) stays organized for your frontend teammates.
- **Status Codes:** Learning when to return a `201 Created` vs. a `200 OK` using the `status_code` parameter in your decorator.

---

## include\_router()

### app.include\_router()

-  break routes into smaller files and "plug" them into the main application using `app.include_router()`.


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

-  import the routers and register them. This is the **Routing Assembly** phase.

(api.py)

```python
api_router = APIRouter()
api_router.include_router(users.router, prefix="/users", tags=["Users"])
```

- allows you to take a group of routes defined in a separate file (a sub-router) and plug them into a larger router or the main application.

---

### v1

- **The `v1` Solution:** You keep the old logic at `/v1/users` and put the new, improved logic at `/v2/users`. This gives your users time to migrate without their apps breaking.

---

## Tags and Metadata

They are the tools you use to transform a functional API into a professional, well-documented product. They primarily control how your API is presented in the auto-generated **Swagger UI**

Think of Tags as your "Folder Dividers" and Metadata as the "Labels and Descriptions" that tell users what the folders contain.

---
### Tags: The Organizer

- group related endpoints together  
- visual difference  
  ![Swagger UI 的 Users 區塊：GET /api/v1/users/（Get Users）和 GET /api/v1/users/info（Getinfo）](../images/image28.png)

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
### Metadata: The Detailed Context

- allows adding rich descriptions, summaries, and external links to your API. You can define metadata for the **entire app** or for **specific tags**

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

**Visual Difference:**  
**![Swagger UI 的 AI tag：旁邊有描述 Powerful AI processing endpoints. 和連結 Learn more about our AI Model](../images/image32.png)**  

---
