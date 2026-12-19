# Alembic Notes — Index

> Split from a single `SQLAlchemy & Alembic.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/). SQLAlchemy-specific notes live in [../sqlalchemy/](../sqlalchemy/).

- [alembic-with-fastapi.md](alembic-with-fastapi.md) — What Alembic does, `app/db/session.py`, `app/models/user.py`
- [core-workflow.md](core-workflow.md) — Init, configure `sqlalchemy.url`, `target_metadata`, autogenerate, upgrade/downgrade
- [complicated-cases.md](complicated-cases.md) — Adding non-nullable columns, changing databases, renaming tables with enums, editing `Enum` classes
- [env-py-notes.md](env-py-notes.md) — Notes on `migrations/env.py` and model registration
- [schema-check.md](schema-check.md) — 檢查 model 和 DB schema 是否一致：`alembic heads` / `current` / `history` / `check`
- [multiple-heads.md](multiple-heads.md) — 兩個 migration 分叉成兩個 head：症狀、`alembic merge heads`、驗證
- [include-object.md](include-object.md) — `include_object`：讓 autogenerate / `check` 忽略 LangGraph checkpoint 這類不歸 Alembic 管的 table
