# Folder Structure

hk-ai-backend/  
├── .env                  \# Secrets (git-ignored)  
├── .gitignore  
├── pyproject.toml        \# The "package.json" / ".csproj"  
├── uv.lock               \# The "package-lock.json"  
├── README.md  
├── alembic/              \# Entity Framework Migrations equivalent  
├── app/                  \# Main Source Code (The "src" folder)  
│   ├── \_\_init\_\_.py  
│   ├── main.py           \# Entry point (Program.cs)  
│   ├── api/              \# Controllers / Routing Layer  
│   │   ├── \_\_init\_\_.py  
│   │   ├── v1/           \# Versioning  
│   │   │   ├── api.py    \# Main router assembly  
│   │   │   └── endpoints/\# Individual Route files  
│   │   │       ├── users.py  
│   │   │       └── ai\_tasks.py  
│   ├── core/             \# Global Config & Security  
│   │   ├── config.py     \# Pydantic Settings  
│   │   └── security.py   \# JWT & Hashing logic  
│   ├── db/               \# Data Access Layer  
│   │   ├── session.py    \# DB Connection / Engine  
│   │   └── base.py       \# Base class for Models  
│   ├── schemas/           \#  Pydantic Models (DTOs)  
│   │   ├── user.py  
│   │   └── document.py  
│   ├── models/          \# Database Entities (EF Entities)  
│   │   ├── user.py  
│   │   └── token.py  
│   ├── services/         \# Business Logic Layer  
│   │   ├── ai\_service.py \# LLM / Vector DB logic  
│   │   └── user\_service.py  
│   └── tests/            \# Unit & Integration Tests  
└── scripts/              \# Helper scripts (data seeding, etc.)  

---
### Key Component Breakdown

1. `app/api/` (The Controllers)

In C#, you use `[Route("api/[controller]")]`. In FastAPI, we use **APIRouter**. Each file in `endpoints/` acts as a Controller. You import them into `v1/api.py` to create a clean versioned tree.

2. `app/schemas/` **vs** `app/models/`

This is the most important distinction for a C# dev:

- **Models:** These are your **Database Entities** (e.g., SQLAlchemy or SQLModel). They represent how data looks in Postgres.
- **Schemas:** These are your **DTOs** (Pydantic). They represent how data looks in the JSON request/response. This prevents over-posting attacks and hides sensitive DB fields.

3. `app/services/` (The Business Logic)

Don't put AI logic (like calling OpenAI or RAG) inside the route functions. Put them in **Services**. This makes your code testable and keeps your "Controllers" thin.

4. `app/core/config.py`

This is where your `BaseSettings` (Topic 3) live. It reads your `.env` and provides a single source of truth for your OpenAI keys and DB URLs.
