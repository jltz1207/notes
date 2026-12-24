---
title: SQLAlchemy Enum
aliases: [SQLAlchemy Enum, PostgreSQL enum]
tags: [python, sqlalchemy, model, enum]
created: 2026-08-03
related: ["[[04-enum-types]]", "[[default-vs-server-default]]", "[[uuid-vs-str]]"]
---

# Enum

## Enum

欄位用 `Enum(StatusEnum)` 定義，所以執行 database migration 時，SQLAlchemy 會建立原生的 **PostgreSQL ENUM type**。

SQLAlchemy 預設不是存整數值（`1`、`2`、`3`），而是把 enum key 的**名稱**當成字串，用在 PostgreSQL 的自訂 type。

* 在 Python：用 `StatusEnum.ACTIVE`
* 在 PostgreSQL：存成自訂的 enum type，包含 `'ACTIVE'`、`'ARCHIVED'`、`'DELETED'` 這些 label

```python
from sqlalchemy import UUID, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.session import Base


class StatusEnum(enum.Enum):
    ACTIVE = 1
    ARCHIVED = 2
    DELETED = 3


class AsistantKnowledgeBase(Base):
    __tablename__ = "AsistantKnowledgeBases"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True, nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String, default="Untitled Knowledge Base")
    status: Mapped[StatusEnum] = mapped_column(Enum(StatusEnum), default=StatusEnum.ACTIVE, nullable=False)
    last_message_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_dt: Mapped[Optional[datetime]] = mapped_column(
```

![資料表查詢結果：status 欄的型別是 statusenum，6 筆資料的值都是 ACTIVE](images/image28.png)
