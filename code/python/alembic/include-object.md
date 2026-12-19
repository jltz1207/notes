---
title: include_object：讓 Alembic 忽略不歸它管的 table
aliases: [include_object, alembic include_object, ignore table in autogenerate, LangGraph checkpoint tables]
tags: [python, alembic, database, langgraph]
created: 2026-12-20
related: ["[[檢查 model 和 DB schema 是否一致]]", "[[env.py]]", "[[Multiple heads 怎麼處理]]"]
---

# include_object：讓 Alembic 忽略不歸它管的 table

> [!note] 查證
> 查證日期：2026-12-20。Python 3.12.13、alembic 1.18.5、SQLAlchemy 2.0.51，在暫存資料夾用 SQLite 實測；PostgreSQL 的結果來自 AsistAI 專案的本機 DB。本篇輸出都是實際執行的結果（已刪掉 `INFO` 雜訊行、截短過長的行）。

---

## TL;DR
- `include_object` 是寫在 `env.py` 的過濾函式：Alembic 比對每個 table / column / index 前先問它「要不要比？」，回傳 `False` 就跳過。
- 用途：DB 裡有**別人建的 table**（例如 LangGraph 的 checkpoint tables），model 沒有定義它們。
- 不加的話，`alembic check` 會報 `remove_table`，`revision --autogenerate` 會產生 `op.drop_table('checkpoints')`。
- 它只影響**比對**（`check`、autogenerate），不影響 `upgrade` / `downgrade`。

---

## 1. 問題：checkpoint tables 被當成「該刪掉」

LangGraph 的 `AsyncPostgresSaver.setup()` 在 app 啟動時自己建 4 個 table，用來存對話狀態：
- `checkpoints`
- `checkpoint_blobs`
- `checkpoint_writes`
- `checkpoint_migrations`

這些 table 不在 `Base.metadata` 裡。Alembic 比對時看到「DB 有、model 沒有」，就判定為 `remove_table`。

實測（SQLite，模擬 `setup()` 建出 `checkpoints` + 它的 index、`checkpoint_migrations`）：

```text
$ alembic check
Detected removed table 'checkpoint_migrations'
Detected removed index 'checkpoints_thread_id_idx' on 'checkpoints'
Detected removed table 'checkpoints'
FAILED: New upgrade operations detected: [('remove_table', ...checkpoint_migrations...), ('remove_index', ...), ('remove_table', ...checkpoints...)]
```

在 AsistAI 的 PostgreSQL 上，4 個 table 加 3 個 index 共報了 7 個差異。

> [!warning] autogenerate 會產生刪表指令
> 同樣的狀態跑 `alembic revision --autogenerate`，產生的 migration（實測）：
> ```python
> def upgrade() -> None:
>     op.drop_index(op.f('checkpoints_thread_id_idx'), table_name='checkpoints')
>     op.drop_table('checkpoints')
>     op.drop_table('checkpoint_migrations')
> ```
> 沒看就 `upgrade`，所有對話記錄都會被刪掉。

---

## 2. 解法：在 env.py 加 include_object

```python
# Tables created by LangGraph's AsyncPostgresSaver.setup(), not by our models.
LANGGRAPH_TABLES = {"checkpoints", "checkpoint_blobs", "checkpoint_writes", "checkpoint_migrations"}


def include_object(object, name, type_, reflected, compare_to):
    if type_ == "table" and name in LANGGRAPH_TABLES:
        return False   # 跳過，不比
    return True        # 其他照常比
```

offline 和 online 兩個 `context.configure()` 都要傳進去：

```python
context.configure(
    connection=connection,
    target_metadata=target_metadata,
    include_object=include_object,
)
```

加上之後（實測）：

```text
$ alembic check
No new upgrade operations detected.
```

---

## 3. Alembic 實際怎麼呼叫它

在函式裡印出每次呼叫的參數（實測）：

```text
# 沒過濾
include_object(name='checkpoint_migrations', type_='table', reflected=True,  compare_to=None)
include_object(name='checkpoints',           type_='table', reflected=True,  compare_to=None)
include_object(name='checkpoints_thread_id_idx', type_='index', reflected=True, compare_to=None)
include_object(name='versions', type_='table',  reflected=False, compare_to=Table)
include_object(name='id',       type_='column', reflected=False, compare_to=Column)

# 過濾 checkpoint tables 之後
include_object(name='checkpoints',           type_='table', reflected=True,  compare_to=None)
include_object(name='checkpoint_migrations', type_='table', reflected=True,  compare_to=None)
include_object(name='versions', type_='table',  reflected=False, compare_to=Table)
include_object(name='id',       type_='column', reflected=False, compare_to=Column)
```

| 參數 | 意思 | `checkpoints` 的值 |
|---|---|---|
| `object` | 被比對的 SQLAlchemy 物件 | 從 DB 讀出的 `Table` |
| `name` | 名字 | `'checkpoints'` |
| `type_` | 種類：`table`、`column`、`index`、`unique_constraint`、`foreign_key_constraint` | `'table'` |
| `reflected` | `True` = 從 DB 讀出來的；`False` = model 定義的 | `True` |
| `compare_to` | 另一邊對應的物件；沒有就是 `None` | `None`（model 沒有） |

- `reflected=True, compare_to=None` 就是「DB 有、model 沒有」，也就是會被報成 `remove_table` 的情況。
- table 被跳過之後，Alembic 不會再問它的 index：過濾後的輸出裡沒有 `checkpoints_thread_id_idx` 那行，所以只過濾 `type_ == "table"` 就夠了。

---

## 4. 限制

- 只影響比對：`upgrade` / `downgrade` 只是照 migration 檔執行，`include_object` 不會讓任何 table 被建立或刪除。
- 名單要自己維護：LangGraph 之後多建一個 table，`check` 會再報一次 `remove_table`。
- 相關的 `include_name` 只拿名字判斷，在讀 DB 結構**之前**就過濾，比較快；`include_object` 是讀完才過濾，但拿得到完整物件（引自 Alembic 官方文件，未實測）。
