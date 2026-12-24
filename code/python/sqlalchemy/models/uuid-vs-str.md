---
title: UUID 與 String 欄位
aliases: [UUID(as_uuid=True), uuid column]
tags: [python, sqlalchemy, model, uuid]
created: 2026-08-03
related: ["[[enum]]"]
---

# syntax basis

---
# uuid vs str

- Database 欄位用真正的 UUID type，不要用 String

為什麼：

- UUID 用字串表示要 36 bytes，PostgreSQL 原生的 UUID type 只要 16 bytes。
- Primary key 大量用在 index 裡，所以用原生 UUID 可以大幅減少 index 佔用的記憶體，database 查詢也更快。

---
## UUID(as_uuid=True)

控制資料在 Python code 和 PostgreSQL database 之間來回時怎麼轉換：

- 在 code 裡：SQLAlchemy 把 UUID 當成 Python 的 uuid.UUID object 處理。
- 在 PostgreSQL 裡：存成最佳化的 16-byte 二進位 UUID type。
