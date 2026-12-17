# Enum

## Enum

Because you defined the column using `Enum(StatusEnum)`, SQLAlchemy will create a native **PostgreSQL ENUM type** when you run your database migrations.

Instead of storing the integer values (`1`, `2`, `3`), SQLAlchemy by default uses the **names** of the enum keys as strings for PostgreSQL's custom type.

* In Python: You interact with it as `StatusEnum.ACTIVE`  
* In PostgreSQL: It is stored as a custom enum type containing the labels `'ACTIVE'`, `'ARCHIVED'`, or `'DELETED'`.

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
