# Alembic Notes — Index

> Split from a single `SQLAlchemy & Alembic.md` export into per-topic files. SQLAlchemy-specific notes live in [../sqlalchemy/](../sqlalchemy/).

- [01-alembic-with-fastapi.md](01-alembic-with-fastapi.md) — What Alembic does, `app/db/session.py`, `app/models/user.py`
- [02-core-workflow.md](02-core-workflow.md) — Init, configure `sqlalchemy.url`, `target_metadata`, autogenerate, upgrade/downgrade
- [03-env-py-notes.md](03-env-py-notes.md) — Notes on `migrations/env.py` and model registration
- [04-complicated-cases.md](04-complicated-cases.md) — Adding non-nullable columns, changing databases, renaming tables with enums, editing `Enum` classes
- [05-schema-check.md](05-schema-check.md) — 檢查 model 和 DB schema 是否一致：`alembic heads` / `current` / `history` / `check`
- [06-multiple-heads.md](06-multiple-heads.md) — 兩個 migration 分叉成兩個 head：症狀、`alembic merge heads`、驗證
- [07-include-object.md](07-include-object.md) — `include_object`：讓 autogenerate / `check` 忽略 LangGraph checkpoint 這類不歸 Alembic 管的 table
