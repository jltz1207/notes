---
title: Alembic 核心流程
aliases: [Workflow, autogenerate, upgrade, downgrade]
tags: [python, alembic, migration]
created: 2026-08-03
related: ["[[04-complicated-cases]]", "[[03-env-py-notes]]"]
---

# Workflow

## 核心流程

1. 在專案裡建立 migration 環境（目錄）
- **[動作]** alembic init migrations

2. 告訴 alembic database **在哪裡**
- **[動作]** 打開 /alembic.ini，找到 sqlalchemy.url，改成 db 連結

3. 讓 Alembic 可以「autogenerate」script：它會比較實際的 database 和 SQLAlchemy model
- **[動作]** 打開 `migrations/env.py`，找到 `target_metadata = None`
- **[動作]** 改成 target_metadata = Base.metadata

```python
# 1. Import your models' Base
# (Adjust the import path to match your project structure)
from app.models import Base

# 2. Point to the metadata
target_metadata = Base.metadata
```

4. 比較 SQLAlchemy model 和 database 目前的狀態（產生新的 migration 檔）
- **[動作]** alembic revision --autogenerate -m "message"

5. 套用變更（upgrade）
- **[動作]** alembic upgrade head

6. 還原 db 的變更
- alembic downgrade -1
