---
title: Multiple heads 怎麼處理
aliases: [multiple heads, alembic merge, merge heads, branchpoint, mergepoint]
tags: [python, alembic, database]
created: 2026-12-20
related: ["[[檢查 model 和 DB schema 是否一致]]", "[[Workflow]]"]
---

# Multiple heads 怎麼處理

> [!note] 查證
> 查證日期：2026-12-20。Python 3.12.13、alembic 1.18.5，在暫存資料夾用 SQLite 實測。本篇輸出都是實際執行的結果（已刪掉 `INFO` 雜訊行）。

---

## TL;DR
- 兩個 migration 的 `down_revision` 指向同一個 revision → migration 鏈分叉 → 有兩個 head。
- 症狀：`alembic upgrade head` 和 `alembic revision` 都會 `FAILED`。
- 解法：`alembic merge heads -m "..."`，建一個空的 merge migration，`down_revision` 同時指向兩個 head。
- merge 後只剩一個 head，`upgrade head` 會把兩條分支和 merge migration 一起跑完。

---

## 1. 怎麼會有兩個 head

最常見：兩個 git branch 各自從同一個版本 `alembic revision`，merge 回 main 之後，兩個檔的 `down_revision` 都是同一個。

本篇的例子：
- `aaa111`：create users
- `bbb222`：add users.token_version（`down_revision = 'aaa111'`）
- `ccc333`：add messages unique（`down_revision = 'aaa111'`）

```mermaid
flowchart LR
    A["aaa111 create users（branchpoint）"] --> B["bbb222 token_version（head）"]
    A --> C["ccc333 messages unique（head）"]
    B --> D["ddd444 merge（mergepoint）"]
    C --> D
```

- 左半是問題（兩個 head），右邊的 `ddd444` 是 `merge heads` 產生的解法。

---

## 2. 症狀

DB 停在 `aaa111` 時：

```text
$ alembic heads
bbb222 (head)
ccc333 (head)
$ alembic current
aaa111 (branchpoint)
$ alembic upgrade head
FAILED: Multiple head revisions are present for given argument 'head'; please specify a specific target revision, '<branchname>@head' to narrow to a specific head, or 'heads' for all heads
$ alembic revision -m next
FAILED: Multiple heads are present; please specify the head revision on which the new revision should be based, or perform a merge.
```

- `heads` 列出兩行就是分叉了。
- `branchpoint`：從這個 revision 分出兩條。

> `alembic upgrade heads`（複數）可以照跑兩條分支，但不會合併，之後的 `revision` 還是會失敗。所以要用 `merge`。

---

## 3. 解法：`alembic merge heads`

```text
$ alembic merge heads -m "merge token_version and messages unique"
  versions/ddd444_merge_token_version_and_messages_unique.py ...  done
```

產生的檔案只有 revision 資訊，沒有 schema 變更：

```python
down_revision = ('bbb222', 'ccc333')

def upgrade() -> None:
    pass

def downgrade() -> None:
    pass
```

驗證：

```text
$ alembic heads
ddd444 (head)
$ alembic upgrade head
Running upgrade aaa111 -> ccc333, add messages unique
Running upgrade aaa111 -> bbb222, add users.token_version
Running upgrade bbb222, ccc333 -> ddd444, merge token_version and messages unique
$ alembic current
ddd444 (head) (mergepoint)
```

- 只剩一個 head，`upgrade head` 恢復正常。
- `mergepoint`：兩條分支在這裡合併。

---

## 4. 注意

- merge 前先看兩條分支改的是不是**不同的 table / 欄位**。改同一個欄位時，`merge` 不會檢查衝突，套用順序也不保證（實測先跑了 `ccc333`），要自己在 merge migration 裡處理。（推論：`upgrade()` 是空的 `pass`）
- merge migration 檔要 commit，所有環境才會看到同一個 head。
- 合併後可以用 [schema-check.md](schema-check.md) 的 `alembic check` 確認 model 和 DB 一致。
