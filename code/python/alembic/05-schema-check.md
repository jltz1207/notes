---
title: 檢查 model 和 DB schema 是否一致
aliases: [alembic check, alembic current, alembic heads, schema drift]
tags: [python, alembic, sqlalchemy, database]
created: 2026-12-20
related: ["[[02-core-workflow]]", "[[03-env-py-notes]]"]
---

# 檢查 model 和 DB schema 是否一致

> [!note] 查證
> 查證日期：2026-12-20。Python 3.12.13、alembic 1.18.5、SQLAlchemy 2.0.51，在暫存資料夾用 SQLite 實測。本篇輸出都是實際執行的結果（已刪掉 `INFO` 雜訊行）。

---
## TL;DR
- 「repo 的 schema」= `env.py` 的 `target_metadata`（通常是 `Base.metadata`）；「DB 的 schema」= 實際的 table。
- 先比**版本**：`alembic heads`（repo 最新）vs `alembic current`（DB 停在哪）。
- 再比**結構**：`alembic check`。唯讀，不改 DB，也不建檔。
- `check` 要求 DB 已經在最新版本，否則直接 `FAILED: Target database is not up to date.`

---
## 1. 兩種「不一致」

這兩種情況要分開檢查：
- **DB 落後**：repo 有 migration，DB 還沒 `upgrade` → 用 `heads` / `current` 看出來。
- **model 改了，沒寫 migration**：改了 `models.py`，忘了 `revision --autogenerate` → 用 `check` 看出來。

本篇的例子：`versions` table，兩個 migration。
- `aaa111`：建立 `versions`（`id`、`version`）
- `bbb222`：加 `versions.created_by`

---
## 2. 指令

| 指令 | 看什麼 |
|---|---|
| `alembic heads` | repo 裡最新的 migration（可能不只一個） |
| `alembic current` | DB 的 `alembic_version` table 記錄的版本 |
| `alembic history` | 整條 migration 鏈 (repo 裡的 migration 檔) |
| `alembic check` | model 和 DB 的 table 結構有沒有差異 |

> `current` 後面有 `(head)` 就代表 DB 已經是最新版本。

---
## 3. 實測：三種狀況

```mermaid
flowchart TD
    A["alembic current"] -->|"aaa111（沒有 head）"| B["DB 落後"]
    B -->|"alembic check"| B2["FAILED: Target database is not up to date."]
    A -->|"bbb222 (head)"| C["alembic check"]
    C -->|"model 沒改"| D["No new upgrade operations detected."]
    C -->|"model 多了 note 欄位"| E["FAILED: New upgrade operations detected: add_column note"]
```

- `check` 只有在 DB 是最新版本時才會比對結構，所以順序是先 `current`、再 `check`。

---
### 3.1 DB 落後

DB 只升到 `aaa111`：

```text
$ alembic heads
bbb222 (head)
$ alembic current
aaa111
$ alembic history
aaa111 -> bbb222 (head), add versions.created_by
<base> -> aaa111, create versions
$ alembic check
ERROR [alembic.util.messaging] Target database is not up to date.
FAILED: Target database is not up to date.
```

- `current`（`aaa111`）≠ `heads`（`bbb222`），而且沒有 `(head)` 標記。
- 修法：`alembic upgrade head`。

---
### 3.2 一致

```text
$ alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade aaa111 -> bbb222, add versions.created_by
$ alembic current
bbb222 (head)
$ alembic check
No new upgrade operations detected.
```

---
### 3.3 model 改了，沒寫 migration

在 `Version` model 加一行，不建 migration：

```python
note: Mapped[str | None] = mapped_column(String(100))
```

```text
$ alembic check
FAILED: New upgrade operations detected: [('add_column', None, 'versions', Column('note', String(length=100), table=<versions>))]
```

- 列出來的 `add_column` 就是差異：model 有 `note`，DB 沒有。
- 修法：`alembic revision --autogenerate -m "add versions.note"`，再 `upgrade head`。
- 有差異時 exit code 不是 0，沒差異時是 0（實測），所以可以放進 CI 擋住「忘了寫 migration」。

---
## 4. 限制

- `check` 唯讀，但會**連線到 DB**：先確認 `env.py` 讀到的是哪個 DB（例如 `.env.dev` 還是 `.env.prod`）。
- `check` 用的是 autogenerate 的比對：不在 `target_metadata` 的 table 也會被當成差異（實測與解法見 [07-include-object.md](07-include-object.md)），table / column 改名會被看成「刪掉再新增」（推論自 autogenerate 的運作方式，本篇未實測）。
