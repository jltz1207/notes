# gather

## `asyncio.gather(*tasks, return_exceptions=False)`

- 讓多個 task 同時執行(concurrently):

```
[Event Loop Started]
        |
   -----+-----
   |    |    |
   v    v    v
 Task1 Task2 Task3   <-- 同時被排程!
(DB讀取)(DB讀取)(DB讀取)
   |    |    |
[同時等待 I/O ...]
   |    |    |
   v    v    v
 Result1 Result2 Result3

回傳: [Res1, Res2, Res3](保留原本傳入順序)
```

- 保證回傳的 list 順序與傳入的 task 順序一致,**不管哪個 task 先完成**。
  - `gather` 會等到所有 task 都結束。
  - 輸出:`[Result_Task1, Result_Task2, Result_Task3]`。

- `return_exceptions`:
  - `False`(預設):任一 task 拋出的第一個 exception 會立刻往外傳給呼叫者;其他 task 仍在背景繼續跑,但不會被處理。
  - `True`:exception 會被當成正常結果放進回傳的 list 裡。

---
## Bug :在丟給 `gather` 前先 `await`

不小心在建立 list 時就加了 `await`:

```python
# BUG: 每個 task 會被逐一 await,gather 根本看不到 concurrent 執行的機會!
results = await asyncio.gather(
    await search("Q1"),  # 先在這裡等...
    await search("Q2")   # 再等這裡...
)

# 修法:直接把 coroutine / Task 物件丟進去,不要加 'await'
results = await asyncio.gather(
    search("Q1"),
    search("Q2")
)
```

---
## return_exceptions
| | `False`（預設） | `True` |
|---|---|---|
| 遇到 exception | 立刻往外拋 | 放進回傳的 list |
| 其他 task | 繼續跑，不被 cancel | 全部等完 |
| 成功的結果 | 丟失 | 保留 |
| 適用 | 缺一不可 | 部分結果有價值 |

---
### `return_exceptions=False` 的問題
`asyncio.gather` 預設 `return_exceptions=False`。
- 意思是：**只要有任何一個 coroutine 拋 exception**，`gather` 立刻把那個 exception 往外拋，整句 `_map_reduce` 中斷。


兩個問題：

**1. 一顆老鼠屎壞一鍋**。500 個 batch 裡有 1 個 LLM call 因為暫時性錯誤（timeout、429）失敗，整個 map-reduce 全掛，另外 499 個成功的結果**全部丟掉**。

**2. 孤兒 task 繼續燒錢**。`gather` 往外拋的當下，**不會 cancel** 其他還在跑的 coroutine。它們變成沒人 await 的孤兒 task，在背景繼續打 LLM、繼續計費，結果卻沒人要。


#### [Code Demo] `return_exceptions=False`
```python
async def main():
    try:
        results = await asyncio.gather(
            work("A", 0.1),
            work("B", 0.2, fail=True),   # 這個會炸
            work("C", 0.5),              # 最慢
        )
        print("results:", results)
    except ValueError as e:
        print(f"caught: {e}")

    print("--- main 已經往下走了 ---")
    await asyncio.sleep(1)               # 故意等一下,看 C 會怎樣

asyncio.run(main())
```

輸出:
- even B failed, C still finished running
```
  [A] finished after 0.1s
caught: B failed
--- main 已經往下走了 ---
  [C] finished after 0.5s        ← 注意!C 在 gather 拋錯之後才印出來
```

---
### `return_exceptions=True`
- 可能是解決方法（看情況）

#### [Code Demo] `return_exceptions=True`
```python
async def main():
    results = await asyncio.gather(
        work("A", 0.1),
        work("B", 0.2, fail=True),
        work("C", 0.5),
        return_exceptions=True,
    )
    print("results:", results)

asyncio.run(main())
```

輸出:
```
  [A] finished after 0.1s
caught: B failed
--- main 已經往下走了 ---
  [C] finished after 0.5s        ← 注意!C 在 gather 拋錯之後才印出來
```
