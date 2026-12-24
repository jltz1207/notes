---
title: FastAPI 專案的資料夾結構
aliases: [folder structure, app layout]
tags: [python, fastapi, setup]
created: 2026-08-03
related: ["[[04-init-py]]"]
---

# Folder Structure

```text
hk-ai-backend/
├── .env                  # Secrets (git-ignored)
├── .gitignore
├── pyproject.toml        # The "package.json" / ".csproj"
├── uv.lock               # The "package-lock.json"
├── README.md
├── alembic/              # Entity Framework Migrations equivalent
├── app/                  # Main Source Code (The "src" folder)
│   ├── __init__.py
│   ├── main.py           # Entry point (Program.cs)
│   ├── api/              # Controllers / Routing Layer
│   │   ├── __init__.py
│   │   ├── v1/           # Versioning
│   │   │   ├── api.py    # Main router assembly
│   │   │   └── endpoints/# Individual Route files
│   │   │       ├── users.py
│   │   │       └── ai_tasks.py
│   ├── core/             # Global Config & Security
│   │   ├── config.py     # Pydantic Settings
│   │   └── security.py   # JWT & Hashing logic
│   ├── db/               # Data Access Layer
│   │   ├── session.py    # DB Connection / Engine
│   │   └── base.py       # Base class for Models
│   ├── schemas/           #  Pydantic Models (DTOs)
│   │   ├── user.py
│   │   └── document.py
│   ├── models/          # Database Entities (EF Entities)
│   │   ├── user.py
│   │   └── token.py
│   ├── services/         # Business Logic Layer
│   │   ├── ai_service.py # LLM / Vector DB logic
│   │   └── user_service.py
│   └── tests/            # Unit & Integration Tests
└── scripts/              # Helper scripts (data seeding, etc.)
```

---
### 主要部分的說明

1. `app/api/`（controller）

C# 用 `[Route("api/[controller]")]`，FastAPI 用 **APIRouter**。`endpoints/` 裡的每個檔案相當於一個 controller，在 `v1/api.py` import 它們，組成清楚的版本結構。

2. `app/schemas/` **vs** `app/models/`

對 C# 開發者來說，這是最重要的區別：

- **Models**：**database entity**（例如 SQLAlchemy 或 SQLModel）。代表資料在 Postgres 裡的樣子。
- **Schemas**：**DTO**（Pydantic）。代表資料在 JSON request / response 裡的樣子。可以防止 over-posting 攻擊，並隱藏敏感的 DB 欄位。

3. `app/services/`（業務邏輯）

不要把 AI 邏輯（例如呼叫 OpenAI 或 RAG）放在 route function 裡，要放在 **services**。這樣 code 容易測試，controller 也保持精簡。

4. `app/core/config.py`

`BaseSettings`（Topic 3）放在這裡。它讀取 `.env`，是 OpenAI key 和 DB URL 的單一 source of truth。
