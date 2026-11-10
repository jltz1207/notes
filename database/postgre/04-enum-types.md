---
title: PostgreSQL Enum Types
aliases: [enum, CREATE TYPE AS ENUM, ALTER TYPE ADD VALUE, pg_enum, enum migration]
tags: [database, postgresql, enum, sql, alembic, migration]
created: 2026-11-06
related: ["[[psql and pgAdmin]]", "[[Transactions and Autocommit]]"]
---

# PostgreSQL Enum Types

> 查證日期：2026-11-06 ｜ 除 <u>Section 2</u> 外**未實測**：撰寫時沒有可用的 PostgreSQL。SQL 依 PostgreSQL 官方文件（`CREATE TYPE`、`ALTER TYPE`、`pg_enum`）整理。錯誤訊息是依文件和原始碼的寫法整理，未實際觸發，均標「未實測」。
>
> <u>Section 2</u> 於 2026-11-10 離線實測，沒有連線到 PostgreSQL：Python 3.14.4、SQLAlchemy 2.1.8、psycopg 3.3.8。

---

## TL;DR

- PostgreSQL 的 enum 是一個**自訂型別**（`CREATE TYPE ... AS ENUM`），值存在系統表 `pg_enum` 裡。
- SQLAlchemy 的 `Enum(StatusEnum)` 預設存 **name**（`ACTIVE`），要存 value（`active`）得加 `values_callable`（實測，離線）。
- 查值：`SELECT enum_range(NULL::status_enum);`，或在 psql 裡用 `\dT+ status_enum`。
- **加值**容易：`ALTER TYPE status_enum ADD VALUE 'archived';`。
    - PG 12 以前不能在 transaction 裡執行。
    - PG 12 起可以，但新值在 commit 之前不能使用。
- **改名**：`ALTER TYPE ... RENAME VALUE`（PG 10+）。
- **刪值沒有指令**，只能「建新型別 → 轉換欄位 → 刪舊型別 → 改名」。刪之前，要先處理還在用舊值的資料和欄位 default。
- Alembic 的 autogenerate **不會偵測 enum 值的增減**（未實測），要自己寫 `op.execute()`。

---

## 1. 本篇的例子

`orders.status` 用的是 `status_enum`，目前有 4 個值：

```sql
CREATE TYPE status_enum AS ENUM ('pending', 'active', 'completed', 'cancelled');

CREATE TABLE orders (
    id     serial PRIMARY KEY,
    status status_enum NOT NULL DEFAULT 'pending'
);
```

後面的章節依序做三件事：
- 加上 `archived`
- 把 `completed` 改名
- 刪掉 `cancelled`

---

## 2. SQLAlchemy 建出來的 enum 存的是 name 

### 2.1 為什麼要注意

Python 的 enum member 有兩個字串，`StatusEnum.ACTIVE` 的：
- name 是 `ACTIVE`
- value 是 `active`

用 `Enum(StatusEnum)` 定義欄位時，SQLAlchemy 預設把 **name** 當成 PostgreSQL enum 的值，不是 `.value`。

- 所以在 psql 裡看到的值可能是大寫。
- <u>Section 1</u> 的 `status_enum` 是小寫，用預設寫法的 model 會和它對不上。

---

### 2.2 Python 範例

預設寫法，`存的是 name`：

```python
import enum

from sqlalchemy import Enum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class StatusEnum(enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[StatusEnum] = mapped_column(Enum(StatusEnum, name="status_enum"))
```

<br/>

📌要存 value，就把 `status` 欄位改成加上 `values_callable`：

```python
status: Mapped[StatusEnum] = mapped_column(
    Enum(
        StatusEnum,
        name="status_enum",
        values_callable=lambda e: [m.value for m in e],  # 回傳要存進 DB 的字串
    )
)
```

- `name="status_enum"`：PostgreSQL 型別的名稱。不寫的話是類別名稱轉小寫 `statusenum`（實測）。
- 兩種寫法在 Python 裡都是用 `Order(status=StatusEnum.ACTIVE)`，差別只在 DB 裡的字串。

---

### 2.3 實測

離線實測，沒有連線到 PostgreSQL：用 `create_mock_engine("postgresql+psycopg://", ...)` 印出 DDL，再用欄位型別的 `bind_processor` / `result_processor` 看寫入和讀取時的轉換。輸出省略了 `CREATE TABLE` 和列出 `enums` 的那一行。

```text
=== default ===
CREATE TYPE status_enum AS ENUM ('PENDING', 'ACTIVE', 'COMPLETED', 'CANCELLED')
write ACTIVE sends   : 'ACTIVE'
read 'ACTIVE'        : <StatusEnum.ACTIVE: 'active'>
read 'active': LookupError: 'active' is not among the defined enum values. Enum name: status_enum. Possible values: PENDING, ACTIVE, COMPLETED, CANCELLED
=== values_callable ===
CREATE TYPE status_enum AS ENUM ('pending', 'active', 'completed', 'cancelled')
write ACTIVE sends   : 'active'
read 'active'        : <StatusEnum.ACTIVE: 'active'>
read 'ACTIVE': LookupError: 'ACTIVE' is not among the defined enum values. Enum name: status_enum. Possible values: pending, active, completed, cancelled
```

```mermaid
flowchart TD
    M["StatusEnum.ACTIVE<br>name：ACTIVE，value：active"]
    M -->|"預設寫法"| N["寫入時送 'ACTIVE'（實測）"]
    M ==>|"加 values_callable"| V["寫入時送 'active'（實測）"]
    N -->|"連到 Section 1 的小寫 status_enum"| E["❌ 'ACTIVE' 不是這個型別的值（推論，未連 DB）"]
    V -->|"連到 Section 1 的小寫 status_enum"| OK["✅ 和 CREATE TYPE 的值一致"]
```

- 只有 `values_callable` 版建出來的型別，值才和 <u>Section 1</u> 的 `CREATE TYPE` 相同。
- 對不上時，寫入會被 PostgreSQL 以 `invalid input value for enum` 拒絕（推論，錯誤訊息未實測）。
- 讀取時，DB 回傳不在清單裡的字串，SQLAlchemy 會丟 `LookupError`（實測）。

更多細節見 [../../code/python/sqlalchemy/models/enum.md](../../code/python/sqlalchemy/models/enum.md)。

---

## 3. 查詢 enum

### 3.1 SELECT 所有 enum 型別

- 列出目前連線的這個 database 裡所有 enum 型別，範圍涵蓋裡面的每個 schema。

```sql
SELECT n.nspname AS schema_name,
       t.typname AS enum_name
FROM pg_type t
JOIN pg_catalog.pg_namespace n ON n.oid = t.typnamespace
WHERE t.typtype = 'e';
```

- `pg_type` 存所有型別，`typtype = 'e'` 篩出 enum。
- `JOIN pg_namespace` 是為了拿到 schema 名稱。不同 schema 可以各有一個同名的 `status_enum`。

---

### 3.2 看某個 enum 的 value

```sql
-- 寫法 1：查系統表，依定義的順序排列
SELECT enumlabel
FROM pg_enum
WHERE enumtypid = 'status_enum'::regtype
ORDER BY enumsortorder;

-- 寫法 2：一行拿到陣列
SELECT enum_range(NULL::status_enum);
```

寫法 1 的結果（示意，未實測）：

```text
 enumlabel
-----------
 pending
 active
 completed
 cancelled
(4 rows)
```

寫法 2 的結果（示意，未實測）：

```text
              enum_range
--------------------------------------
 {pending,active,completed,cancelled}
(1 row)
```

- `'status_enum'::regtype` 把型別名稱轉成 OID，對應 `pg_enum.enumtypid`。
- `enumsortorder` 決定 enum 的比較順序：`'pending' < 'active'` 是依照定義順序，不是字母順序。
- psql 裡更快的方式是 `\dT+ status_enum`，值會列在 `Elements` 欄，見 [02-psql-and-pgadmin.md](02-psql-and-pgadmin.md) <u>Section 2.3</u>。

---

## 4. 加值與改名

### 4.1 加值

```sql
ALTER TYPE status_enum ADD VALUE IF NOT EXISTS 'archived' AFTER 'completed';
```

- `IF NOT EXISTS`：值已經存在時不報錯。migration 重跑時很有用。
- `AFTER` / `BEFORE`：決定新值在排序中的位置。不寫的話，加在最後。

---

### 4.2 ⚠️ 加值和 transaction

`ADD VALUE` 在 transaction 裡的限制，依 PostgreSQL 版本不同（引自官方文件，未實測）：

```mermaid
flowchart TD
    A["BEGIN; ALTER TYPE status_enum ADD VALUE 'archived';"] --> V{"PostgreSQL 版本"}
    V -->|"11 以前"| E1["❌ ERROR：ALTER TYPE ... ADD cannot run inside a transaction block"]
    V -->|"12 以後"| B["✅ ADD VALUE 成功"]
    B --> C["同一個 transaction 裡 UPDATE orders SET status = 'archived'"]
    C --> E2["❌ ERROR：unsafe use of new value archived"]
    B --> D["COMMIT 之後再用 archived"]
    D --> OK["✅ 成功"]
```

- PG 12 起可以放在 transaction 裡，但新值要 **commit 之後**才能使用。
- 實務上的意思：「加值」和「用新值改資料」要分成兩個 migration，或在兩個 transaction 裡做。

---

### 4.3 改名

```sql
ALTER TYPE status_enum RENAME VALUE 'completed' TO 'done';
```

- PG 10 起支援（引自官方文件，未實測）。
- 既有資料會一起變成 `done`。enum 在磁碟上存的是 OID，不是字串，所以改名不需要改寫 table（推論，依 `pg_enum` 的結構）。

---

## 5. ⚠️ 刪值：建新型別再替換

### 5.1 為什麼要這麼麻煩

PostgreSQL **沒有** `ALTER TYPE ... DROP VALUE`（引自官方文件，未實測）。想刪掉 `cancelled`，只能建一個沒有 `cancelled` 的新型別，再把欄位換過去。

---

### 5.2 圖解：四個步驟

```mermaid
flowchart TD
    S0["起點：orders.status 的型別是 status_enum（pending, active, completed, cancelled）"]
    S0 --> S1["① CREATE TYPE status_enum_new AS ENUM ('pending', 'active', 'completed')"]
    S1 --> S2["② ALTER TABLE orders ALTER COLUMN status TYPE status_enum_new USING status::text::status_enum_new"]
    S2 --> S3["③ DROP TYPE status_enum"]
    S3 --> S4["④ ALTER TYPE status_enum_new RENAME TO status_enum"]
    S4 --> END["終點：orders.status 的型別是 status_enum（pending, active, completed）"]
```

- ② 的 `USING status::text::status_enum_new` 先轉成 text，再轉成新型別。兩個 enum 型別之間不能直接轉換。
- ④ 改回原名，app 和之後的 migration 就不用跟著改。

---

### 5.3 會失敗的三種情況

下面三種情況都會讓上面的流程失敗。錯誤訊息依 PostgreSQL 的寫法整理，未實測。

**① 還有資料是 `cancelled`**

```
ERROR:  invalid input value for enum status_enum_new: "cancelled"
```

- 修法：在 ② 之前，先把舊值改掉。例如 `UPDATE orders SET status = 'pending' WHERE status = 'cancelled';`。要改成哪個值是業務決定。

**② 欄位有 default**

```
ERROR:  default for column "status" cannot be cast automatically to type status_enum_new
```

- 修法：② 之前先 `ALTER COLUMN status DROP DEFAULT`，④ 之後再 `SET DEFAULT 'pending'`。

**③ 還有其他東西在用舊型別**

```
ERROR:  cannot drop type status_enum because other objects depend on it
```

- 其他用到 `status_enum` 的 table 欄位、view、function，都要在 ③ 之前一起轉換。

---

### 5.4 完整的 SQL

```sql
BEGIN;

-- 0. 處理還在用舊值的資料
UPDATE orders SET status = 'pending' WHERE status = 'cancelled';

-- 1. 建新型別
CREATE TYPE status_enum_new AS ENUM ('pending', 'active', 'completed');

-- 2. 先拿掉 default，再轉換欄位
ALTER TABLE orders ALTER COLUMN status DROP DEFAULT;
ALTER TABLE orders
    ALTER COLUMN status TYPE status_enum_new
    USING status::text::status_enum_new;

-- 3. 刪掉舊型別
DROP TYPE status_enum;

-- 4. 改回原名，再把 default 加回來
ALTER TYPE status_enum_new RENAME TO status_enum;
ALTER TABLE orders ALTER COLUMN status SET DEFAULT 'pending';

COMMIT;
```

- PostgreSQL 的 DDL 可以在 transaction 裡執行。任何一步失敗，整組都會 rollback，不會停在只做了一半的狀態（引自官方文件，未實測）。
- ⚠️ `ALTER COLUMN ... TYPE` 會改寫整張 table，執行期間拿著 `ACCESS EXCLUSIVE` lock，這段時間 `orders` 不能讀也不能寫。大表要排在維護時段（推論，依 `ALTER TABLE` 文件的 lock 說明）。

---

## 6. 在 Alembic migration 裡

### 6.1 為什麼要注意

改 Python 的 `StatusEnum` 之後跑 `alembic revision --autogenerate`，產生的 migration **不會**包含 enum 值的變化（未實測，依 Alembic autogenerate 文件中「不偵測」的項目整理）。不手動補上的話，DB 裡的 enum 不會改變。直到 app 寫入新值，才會出現 `invalid input value for enum` 的錯誤。

---

### 6.2 怎麼寫

```python
# versions/xxxx_add_archived_status.py
from alembic import op


def upgrade() -> None:
    # PG 12+ 可以在 Alembic 的 transaction 裡執行
    # 但同一個 migration 不要接著用 'archived' 改資料（見 Section 4.2）
    op.execute("ALTER TYPE status_enum ADD VALUE IF NOT EXISTS 'archived' AFTER 'completed'")


def downgrade() -> None:
    # 刪值沒有對應的指令，只能走 Section 5.4 的四個步驟
    op.execute("UPDATE orders SET status = 'completed' WHERE status = 'archived'")
    op.execute("CREATE TYPE status_enum_new AS ENUM ('pending', 'active', 'completed', 'cancelled')")
    op.execute("ALTER TABLE orders ALTER COLUMN status DROP DEFAULT")
    op.execute(
        "ALTER TABLE orders ALTER COLUMN status TYPE status_enum_new "
        "USING status::text::status_enum_new"
    )
    op.execute("DROP TYPE status_enum")
    op.execute("ALTER TYPE status_enum_new RENAME TO status_enum")
    op.execute("ALTER TABLE orders ALTER COLUMN status SET DEFAULT 'pending'")
```

- PG 11 以前，`ADD VALUE` 要包在 `with op.get_context().autocommit_block():` 裡，讓它在 transaction 外執行（引自 Alembic 文件，未實測）。
- 程式裡的註解寫 `Section 4.2`、`Section 5.4`，指的是本篇的章節。

---

### 6.3 ⚠️ `drop_table` 不會刪掉 enum 型別

- 用 `op.create_table(..., sa.Column("status", sa.Enum(..., name="status_enum")))` 建表時，SQLAlchemy 會自動 `CREATE TYPE`。
- 但 `downgrade()` 裡的 `op.drop_table("orders")` **不會**跟著 `DROP TYPE`。下次再 upgrade 時會出現 `type "status_enum" already exists`（未實測，屬於常見回報）。
- 修法：`drop_table` 之後加上 `op.execute("DROP TYPE IF EXISTS status_enum")`。

---

## Self-Test

1. 用一行 SQL 查出 `status_enum` 的所有值，該怎麼寫？
2. PG 16 上，在同一個 transaction 裡 `ADD VALUE 'archived'` 然後 `UPDATE ... SET status = 'archived'`，會發生什麼？
3. 為什麼 <u>Section 5.2</u> 的 ② 要寫成 `status::text::status_enum_new`？
4. 刪掉 `cancelled` 之前，要先處理哪兩件事？
5. 改了 Python 的 `StatusEnum` 後跑 autogenerate，migration 裡會有 enum 的變化嗎？

<details>
<summary>答案</summary>

1. `SELECT enum_range(NULL::status_enum);`，或查 `pg_enum WHERE enumtypid = 'status_enum'::regtype ORDER BY enumsortorder`。
2. `ADD VALUE` 成功，但 `UPDATE` 會失敗（`unsafe use of new value`）。新值要 commit 後才能用。
3. 兩個 enum 型別之間不能直接轉換，要先轉成 text 再轉成新型別。
4. 還在用 `cancelled` 的資料要先 `UPDATE` 成其他值；欄位的 default 要先 `DROP DEFAULT`，換完型別後再加回來。另外，其他用到舊型別的欄位、view、function 也要一起轉換。
5. 不會（未實測，依 Alembic 文件）。要手動寫 `op.execute("ALTER TYPE ...")`。

</details>
