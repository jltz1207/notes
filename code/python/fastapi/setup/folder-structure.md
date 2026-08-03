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
![][image23]

[image23]: ../images/image23.png
