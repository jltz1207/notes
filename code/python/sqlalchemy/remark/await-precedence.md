---
title: await 的優先順序
aliases: [await precedence]
tags: [python, sqlalchemy, asyncio]
created: 2026-09-04
related: ["[[03-async-operations]]"]
---

## 問題
`db.execute(stmt)` 在 async session 裡是 **coroutine**（`AsyncSession.execute` 是 `async def`），所以呼叫它拿到的是一個 **coroutine object**，還沒執行、也還沒有結果。

現在看 `await` 打在哪。`await` 的優先序**低於** method call `.`，所以：

![await db.execute(stmt).scalars().all() 實際解析成 await ( db.execute(stmt).scalars().all() )；標黃的 db.execute(stmt) 還沒被 await，只是 coroutine object](images/await-precedence.png)

也就是 Python **先**把 `.scalars().all()` 串在 coroutine object 上跑，**最後**才 `await`。但那個 coroutine object 根本沒有 `.scalars()` 這個 attribute：

```python
db.execute(stmt)            # <coroutine object>，不是 Result
db.execute(stmt).scalars()  # AttributeError: 'coroutine' object has no attribute 'scalars'
```

錯誤在 `.scalars()` 那一刻就爆了，`await` 根本輪不到執行。

---
## 正確寫法：先 await 出 Result，再串鏈

必須用括號**強制先 await**，把 coroutine 變成真正的 `Result` object，才能對它 `.scalars().all()`：

```python
result = await db.execute(stmt)   # 先 await → 拿到 Result
rows = result.scalars().all()     # 再對 Result 串鏈
```

或一行版，用括號改變求值順序：

```python
rows = (await db.execute(stmt)).scalars().all()
#      ^^^^^^^^^^^^^^^^^^^^^^^^^ 括號逼 await 先發生，結果才是 Result
```
