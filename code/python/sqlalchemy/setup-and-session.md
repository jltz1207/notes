# Setup

## Initialize DBSession

- set up orm object (table)  
- create connectioon pool  
- create DBSession **callable object** (object being accessed by function)

![][image8]

| init table with Base ![][image9] |
| :---- |

---

## Open session \=\> Run transaction \=\> Close session

![][image10]

---

## Create all Table in DB (in code)

app/main.py

from app.models import Base  \# Import to register models

\# Create tables on startup (development only; use Alembic for production)  
Base.metadata.create\_all(bind\=engine)

- **Table Creation:** Base.metadata.create\_all() creates all tables defined in your models  
- **Model Registration**: Importing Base ensures all models are registered

[image8]: images/image8.png
[image9]: images/image9.png
[image10]: images/image10.png
