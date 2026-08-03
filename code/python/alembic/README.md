# Alembic Notes — Index

> Split from a single `SQLAlchemy & Alembic.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/). SQLAlchemy-specific notes live in [../sqlalchemy/](../sqlalchemy/).

- [alembic-with-fastapi.md](alembic-with-fastapi.md) — What Alembic does, `app/db/session.py`, `app/models/user.py`
- [core-workflow.md](core-workflow.md) — Init, configure `sqlalchemy.url`, `target_metadata`, autogenerate, upgrade/downgrade
- [complicated-cases.md](complicated-cases.md) — Adding non-nullable columns, changing databases, renaming tables with enums, editing `Enum` classes
- [env-py-notes.md](env-py-notes.md) — Notes on `migrations/env.py` and model registration
