# Alembic

## Alembic

- similar to Entity framework  
- is the "migration tool" that bridges the gap between your **Python models** and your **actual database schema**.  
- **Without Alembic**, if you add a `phone_number` column to your `User` model, your app will crash because the database table doesn't have that column.

# With FastAPI

## app/db/session.py

![][image40]

---

## app/models/user.py

![][image41]

[image40]: images/image40.png
[image41]: images/image41.png
