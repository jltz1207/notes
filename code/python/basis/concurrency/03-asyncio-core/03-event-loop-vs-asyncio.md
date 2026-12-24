# Event Loop vs asyncio

## TL;DR
- **event loop** 是 **asyncio 內部的核心元件**，asyncio 則是包住它的**整個框架**。
- 兩者不在同一個層級：asyncio ⊃ event loop。

---

## 1. 比較

| | event loop | asyncio |
|---|---|---|
| 是什麼 | 排程機制（概念 + 物件） | Python 標準庫（框架） |
| 職責 | 決定誰下一個跑、監聽 I/O 與 timer | event loop + 高階工具 |
| 包含 | selector、callback queue、timer | coroutine、Task、Future、`gather`、`Queue`、`Lock`、subprocess、streams |
| Python 專屬？ | 否（Node.js、瀏覽器也有） | 是 |
| 可替換？ | 可以（例如 `uvloop`） | 否，它是定義 loop 介面的框架 |

---

## 2. 結構關係

```mermaid
flowchart TB
    subgraph asyncio["asyncio（框架）"]
        direction TB
        API["高階 API<br/>asyncio.run / gather / create_task"]
        Prim["Primitives<br/>Task / Future / Queue / Lock"]
        subgraph EL["Event Loop（核心）"]
            Sched["排程 ready callbacks"]
            IO["監聽 I/O（selector）"]
            Timer["管理 timer"]
        end
        API --> Prim --> EL
    end
    Impl["Loop 實作<br/>預設 SelectorEventLoop / ProactorEventLoop（Windows）<br/>或 uvloop"] -.->|"提供"| EL
```

- Event loop 是 asyncio 裡的核心，不等於 asyncio；上面還有高階 API 和 primitives。
- 換成 `uvloop` 只是換掉 loop 的實作，上層的 code 不用改。

---

## 3. 程式碼中的關係

```python
import asyncio

async def main():
    loop = asyncio.get_running_loop()  # the event loop object inside asyncio
    print(type(loop))  # e.g. <class 'asyncio.unix_events._UnixSelectorEventLoop'>

asyncio.run(main())  # asyncio creates, runs, and closes the loop for you
```

- `asyncio.run()` 會自動**建立 → 執行 → 關閉** event loop。
- 日常開發幾乎不必直接操作 loop。
- 需要直接操作 loop 的低階情境：
  - `loop.run_in_executor()`（自訂 executor）
  - 自訂 loop policy（如改用 `uvloop`）
  - 寫 library 或與 callback-based 程式整合

> Windows 預設使用 `ProactorEventLoop`，Linux / macOS 預設使用 `SelectorEventLoop`。

---

## 4. 比喻：餐廳

| 角色 | 對應 |
|---|---|
| 餐廳 | asyncio |
| 唯一的服務生 | event loop |
| 客人 | coroutine |
| 客人說「等一下」 | `await` |

服務生不會站在一桌旁邊乾等（blocking），而是客人一說「等一下」，就轉去服務下一桌。
若有客人拉住服務生不放（在 coroutine 裡呼叫 blocking function），整間餐廳就停擺。

---

## 5. 實務：FastAPI

- FastAPI 由 [[Uvicorn]] 啟動，**Uvicorn 負責建立並管理 event loop**。
- 若環境有安裝 `uvloop`，Uvicorn 會優先使用它（Windows 不支援 `uvloop`）。
- `async def` endpoint 跑在這個 loop 上 → **不需要自己呼叫 `asyncio.run()`**。
- 在已有 running loop 的環境再呼叫 `asyncio.run()` 會報錯：
  `RuntimeError: asyncio.run() cannot be called from a running event loop`

---

## Self-Test
1. event loop 和 asyncio 是什麼關係？
2. 除了 asyncio，還有哪些環境使用 event loop？
3. `asyncio.run()` 對 event loop 做了哪三件事？
4. 什麼時候需要用 `asyncio.get_running_loop()` 直接拿到 loop？
5. `uvloop` 取代的是 asyncio 還是 event loop？
6. 為什麼在 FastAPI endpoint 裡不該呼叫 `asyncio.run()`？

<details>
<summary>答案</summary>

1. event loop 是 asyncio 內部的核心排程元件；asyncio 是包含它與其他高階工具的框架。
2. JavaScript（Node.js、瀏覽器）等。
3. 建立 loop、執行 coroutine 直到完成、關閉 loop。
4. 低階操作時，例如 `run_in_executor()`、整合 callback-based 程式、寫 library。
5. event loop；asyncio 的 API 不變，只是底層 loop 實作換成更快的版本。
6. Uvicorn 已經在跑 event loop，再呼叫會觸發 `RuntimeError`；直接 `await` 即可。

</details>