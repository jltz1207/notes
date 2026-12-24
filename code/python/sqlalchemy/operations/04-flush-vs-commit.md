---
title: flush 與 commit
aliases: [flush, commit]
tags: [python, sqlalchemy, transaction]
created: 2026-08-03
related: ["[[01-crud-operations]]", "[[02-joins-and-grouping]]"]
---

# flush vs commit

**`flush()`**：把你在 Python 的變更（insert、update、delete）送到 database。
- Database 把它們放在**未完成的 transaction** 裡。
- 其他 database 使用者還看不到，也還不是永久的。

**`commit()`**：告訴 database *「沒問題，永久保存。」*
- 它會先自動執行 `flush()`，再永久保存 transaction，並結束 transaction block。

```text
[ Python Objects ]  --( session.add / modify )-->  Items are sitting in your shopping cart.
       |
  await session.flush()
       |
       v
[ DB Transaction ]  --------------------------->  You entered your address and credit card.
       |                                          The store holds the items for you (IDs are generated),
       |                                          but you haven't been charged yet. You can still cancel.
       v
  await session.commit()
       |
       v
[ Permanent Disk ]  --------------------------->  You hit "Place Order". Money is exchanged,
                                                    and the transaction is permanently closed.
```
