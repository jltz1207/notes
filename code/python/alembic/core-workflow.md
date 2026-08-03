# Workflow

## Core Workflow

1. Create the migration environment (directories) in your project  
- **\[ACTION\]** alembic init migrations

2. Tells alembic **where** the database lives  
- **\[ACTION\]** open /alembic.ini look for sqlalchemy.url  (change to db link)

3. Tells Alembic to "autogenerate" a script, it compares your actual database to your SQLAlchemy models  
- **\[ACTION\]** open `migrations/env.py` and look for the line `target_metadata = None`  
- **\[ACTION\]** change to target\_metadata \= Base.metadata  
  ![][image42]  
    
4. compares SLAlchemy models with the current database state (create a new migration file)  
- **\[ACTION\]** alembic revision \--autogenerate \-m "message"


  

5. Applying the change (Upgrade)  
- **\[ACTION\]** alembic upgrade head

6. Reverse the change to db  
- alembic downgrade \-1

[image42]: images/image42.png
