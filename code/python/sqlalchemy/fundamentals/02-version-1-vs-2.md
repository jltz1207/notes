---
title: SQLAlchemy 1.0 與 2.0
aliases: [SQLAlchemy 2.0, select()]
tags: [python, sqlalchemy, orm]
created: 2026-08-03
related: ["[[01-orm-vs-core]]"]
---

# Version 1.0 vs 2.0

## Version 1.0 vs 2.0

| 操作 | 舊的 1.0 寫法（`db.query`） | 新的 2.0 寫法（`db.execute`） |
| :---- | :---- | :---- |
| 取全部 | `db.query(User).all()` | `db.execute(select(User)).scalars().all()` |
| 取一筆 | `db.query(User).filter_by(id=1).first()` | `db.execute(select(User).filter_by(id=1)).scalar_one_or_none()` |
| 過濾 | `db.query(User).filter(User.id > 10).all()` | `db.execute(select(User).where(User.id > 10)).scalars().all()` |

在 2.0，`Session` 比較像執行者：你用 `select`、`update`、`delete` 建立 statement object，由它執行。

**3. 為什麼要改？**

*既然 `db.query(User).all()` 比較短，為什麼要換成 2.0 的寫法？*

1. **一致**：2.0 不管用 ORM（object）還是 Core（raw SQL），語法都一樣：`db.execute(statement)`。
2. **支援 async**：1.0 的 `Query` object 是 lazy 的，會做 implicit loading，在非同步程式（`async`/`await`）很難處理。現代的 async FastAPI 應用一定要用 2.0 的 statement 寫法。
3. **清楚**：1.0 有時看不出什麼時候真的查了 database；2.0 *只有*呼叫 `db.execute()` 時才會。

| 項目 | SQLAlchemy 1.0（舊） | SQLAlchemy 2.0（新） |
| :---- | :---- | :---- |
| 主要工具 | `Query` object | `Select`/`Update`/`Delete` statement |
| 耦合 | 高：query 一開始就綁在 session 上 | 低：可以在任何地方建立 `select` statement，不需要 database 連線 |
| 執行 | `Query` object 自己執行（例如 `.all()`） | 由 Session 執行 statement（`db.execute(stmt)`） |
| 結果型別 | 直接回傳 model object | 回傳 `Result` row object（要用 `.scalars()`） |
