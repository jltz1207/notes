---
title: Calling Async SQL Drivers
aliases: [async driver, await, asyncio.run, coroutine never awaited]
tags: [database, postgresql, python, asyncio, driver]
created: 2026-11-26
related: ["[[asyncpg vs psycopg]]", "[[Async Engine and Pool]]"]
---

# Calling Async SQL Drivers

> 查證日期：2026-11-26 ｜ 實測（離線，沒有連線到 PostgreSQL）：Python 3.14.4、psycopg 3.3.9。DB 呼叫用 `asyncio.sleep(0)` 代替，路徑以 `<scratch>` 代表。

---

## TL;DR

- async driver 的函式（例如 `await conn.execute(...)`）回傳的是 **coroutine**，要被 `await` 才會執行。
- `await` 只能寫在 `async def` 裡。
- sync function 也能呼叫，但要用 `asyncio.run()` 自己開 event loop；已經有 event loop 在跑時會 `RuntimeError`。
- 忘了 `await` 不會報錯，只有一個 `RuntimeWarning`，SQL 根本沒執行。

---

## 1. 為什麼要注意

async driver 的函式被呼叫時，不會馬上執行，只會回傳一個 coroutine 物件。要交給 event loop 跑，才會真的送 SQL。

- 在 `async def` 裡：用 `await` 交給目前的 event loop。
- 在 sync function 裡：沒有 event loop，要用 `asyncio.run()` 開一個。

---

## 2. 實測：五種呼叫方式

`fetch_email()` 代替真正的 async DB 呼叫：

```python
import asyncio

import psycopg


async def fetch_email() -> str:
    # stand-in for: await conn.execute(...) on an async driver
    await asyncio.sleep(0)
    return "alice@example.com"


def case1_no_await():
    r = fetch_email()
    print("1. no await ->", type(r).__name__)


def case2_asyncio_run():
    print("2. asyncio.run in sync function ->", asyncio.run(fetch_email()))


async def case3_route():
    try:
        asyncio.run(fetch_email())
    except RuntimeError as e:
        print("3. asyncio.run inside running loop -> RuntimeError:", e)


async def case4_await():
    print("4. await in async def ->", await fetch_email())


case1_no_await()
case2_asyncio_run()
asyncio.run(case3_route())
asyncio.run(case4_await())

c = psycopg.AsyncConnection.connect("host=localhost dbname=loginapi_db")
print("5. psycopg.AsyncConnection.connect(...) without await ->", type(c).__name__)
c.close()
```

用 `python -W always` 執行的輸出（warning 走 stderr，所以印在最前面）：

```text
<scratch>/async_call_check.py:32: RuntimeWarning: coroutine 'fetch_email' was never awaited
  case1_no_await()
RuntimeWarning: Enable tracemalloc to get the object allocation traceback
<scratch>/async_call_check.py:25: RuntimeWarning: coroutine 'fetch_email' was never awaited
  print("3. asyncio.run inside running loop -> RuntimeError:", e)
RuntimeWarning: Enable tracemalloc to get the object allocation traceback
1. no await -> coroutine
2. asyncio.run in sync function -> alice@example.com
3. asyncio.run inside running loop -> RuntimeError: asyncio.run() cannot be called from a running event loop
4. await in async def -> alice@example.com
5. psycopg.AsyncConnection.connect(...) without await -> coroutine
```

- **1**：只拿到 coroutine，`fetch_email()` 裡的程式沒有跑。只有 warning，沒有 exception。
- **2**：sync function 用 `asyncio.run()` 可以，適合腳本、CLI。
- **3**：已經在 event loop 裡（例如 FastAPI 的 async route 呼叫一個 sync helper，helper 裡寫了 `asyncio.run()`）就會報錯。
- **4**：正常寫法。
- **5**：真的 driver 也一樣，`AsyncConnection.connect()` 不 `await` 就不會連線。

---

## 3. 判斷流程：要呼叫 async driver 時

```mermaid
flowchart TD
    Q["要呼叫 fetch_email()"] -->|"直接呼叫，沒有 await"| C["⚠️ 只拿到 coroutine，SQL 沒執行（實測 1）"]
    Q --> W{"現在在 async def 裡嗎？"}
    W -->|"是：FastAPI async route"| A["✅ await fetch_email()（實測 4）"]
    W -->|"否：sync function"| R{"這個 thread 已經有 event loop 在跑嗎？"}
    R -->|"沒有：腳本、CLI"| B["✅ asyncio.run(fetch_email())（實測 2）"]
    R -->|"有：async route 呼叫的 sync helper"| E["❌ RuntimeError（實測 3）"]
```

- 走到 ❌ 那條時，修法是把 helper 改成 `async def`，一路 `await` 上去。
- ⚠️ 那條最難發現：程式不會停，只會少做一件事。

---

## 4. 反過來：async 程式裡用 sync 的東西

- **`async def` 裡呼叫 sync driver**：可以執行，但等 DB 回應的時候會卡住整個 event loop，其他 request 都要等（推論，未實測）。
- **SQLAlchemy 的 `AsyncSession.run_sync()`**：在 async 程式裡跑 sync 風格的 ORM code。SQLAlchemy 內部靠 `greenlet` 在 sync 寫法底下呼叫 async driver（引自 SQLAlchemy 文件，未實測）。
- 哪些 driver 有 async、怎麼選，見 [03-asyncpg-vs-psycopg.md](03-asyncpg-vs-psycopg.md) <u>Section 2.4</u>。

---

## Self-Test

1. sync function 裡寫 `fetch_email()`，沒有 `await`，會發生什麼？
2. 在 FastAPI 的 async route 裡呼叫 sync helper，helper 裡用 `asyncio.run()`，結果是？
3. 腳本裡沒有 `async def`，要怎麼呼叫 async driver？

<details>
<summary>答案</summary>

1. 只拿到 coroutine 物件，SQL 沒有執行。只會有 `RuntimeWarning: coroutine ... was never awaited`，不會報錯。
2. `RuntimeError: asyncio.run() cannot be called from a running event loop`。要把 helper 改成 `async def` 再 `await`。
3. 用 `asyncio.run(fetch_email())` 開一個 event loop 來跑。

</details>
