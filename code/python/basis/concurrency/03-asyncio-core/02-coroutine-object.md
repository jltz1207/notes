---
title: Coroutine Object
aliases: [coroutine object, coroutine]
tags: [python, asyncio, concurrency]
created: 2026-09-02
related: ["[[code/python/basis/concurrency/03-asyncio-core/01-overview]]", "[[03-event-loop-vs-asyncio]]"]
---

## Coroutine Object 
- 是「一個已經準備好、但還沒開始執行的函式呼叫」——參數已綁定，body 一行都還沒跑。

```python
async def foo(x):
    print("running")
    return x * 2

c = foo(10)      # 什麼都不會印
print(c)         # <coroutine object foo at 0x7f...>
print(type(c))   # <class 'coroutine'>

result = await c   # 這時才印 "running"，才拿到 20
```

注意 `foo(10)` 那行沒有印出 `running`。一般 function 呼叫下去就跑完了；`async def` 的呼叫只是把「待執行的計算」打包成一個 object 交給你。

---
### 為什麼要這樣設計

因為 coroutine 是**可暫停的**。它內部保存了一個 frame（區域變數、執行到第幾行），所以遇到 `await` 可以停在原地把控制權交還給 event loop，之後再從斷點繼續。這正是 async I/O 的基礎：等 network response 的那段時間，event loop 可以去跑別的 coroutine。

一般 function 的 frame 一旦開始執行就必須跑到 return 為止，中間無法交出控制權。

---
### 誰來驅動它

coroutine object 本身是**被動**的，需要有人推它才會前進。三種方式：

```python
await c                    # 在另一個 coroutine 裡面
asyncio.run(c)             # 從 sync 世界啟動 event loop
task = asyncio.create_task(c)   # 交給 event loop 排程，立刻開始跑
```

`asyncio.gather(*coros)` 屬於第三種——它內部把每個 coroutine 包成 Task 丟進 loop，這就是為什麼它們能**併發**。

---
### 兩個常踩的坑

**忘記 await**，coroutine 永遠不會執行：

```python
async def main():
    foo(10)   # RuntimeWarning: coroutine 'foo' was never awaited
```

不會報錯，只會有 warning，程式靜靜地少做了事。

**重複 await 同一個 object** 會炸：

```python
c = foo(10)
await c   # OK
await c   # RuntimeError: cannot reuse already awaited coroutine
```

coroutine object 是**一次性**的，跑完就耗盡了。要重跑必須重新呼叫 `foo(10)` 產生新的 object。

---
### 名詞區分

| | 是什麼 | 開始執行了嗎 |
|---|---|---|
| coroutine function | `async def` 定義的那個函式 | — |
| coroutine object | 呼叫它得到的東西 | 否，等人 await |
| Task | 用 `create_task` 包起來的 coroutine | 是，已排進 event loop |
| Future | 代表「未來某個結果」的低階容器 | 由別人負責填值 |

三者都是 awaitable，都能放進 `gather`，但只有 Task 是「丟進去就自己跑」。