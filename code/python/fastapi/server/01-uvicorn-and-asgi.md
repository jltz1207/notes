---
title: Uvicorn and ASGI
aliases: [uvicorn, ASGI, WSGI, ASGI server]
tags: [python, fastapi, uvicorn, asgi]
created: 2026-09-18
related: ["[[Running Uvicorn]]", "[[Uvicorn Process and Event Loop Model]]", "[[Event Loop vs asyncio]]"]
---

# Uvicorn and ASGI

> 查證日期：2026-09-18（uvicorn 0.53.0、FastAPI 0.141.1、Starlette 1.6.0、Python 3.14.4，下文 demo 皆實測）

---
## TL;DR
- **uvicorn 是 ASGI web server**：負責監聽 port、接收 TCP 連線、解析 HTTP，再把 request 交給 app。
- **FastAPI 是 framework**：負責 routing、驗證、DI、產生 OpenAPI 文件，**本身不會監聽 port**。
- **ASGI** 是兩者之間的標準介面：`async def app(scope, receive, send)`。
- **event loop 是 uvicorn 建立的**，FastAPI 的所有 `async def` 都跑在它上面。
- 對照 ASP.NET Core：**uvicorn ≈ Kestrel**，FastAPI ≈ routing / DI / middleware 那一層（見 [overview.md](../overview.md)）。

---

## 1. Server 與 Framework 的分工

```mermaid
flowchart LR
    C["Client"] -->|"HTTP bytes"| U
    subgraph U["uvicorn（server）"]
        direction TB
        S["socket / TCP 連線"] --> P["HTTP parser<br/>（httptools 或 h11）"]
        P --> L["event loop<br/>（uvloop 或 asyncio）"]
    end
    U -->|"ASGI：await app(scope, receive, send)"| F
    subgraph F["FastAPI（framework）"]
        direction TB
        M["middleware"] --> R["routing"] --> D["DI / 驗證"] --> E["你的 endpoint"]
    end
```

- 左邊處理 bytes 和連線，右邊處理 routing 和驗證，中間只靠 ASGI 這個介面相接。
- Event loop 屬於 uvicorn，不屬於 FastAPI。

| 職責 | uvicorn | FastAPI |
|---|---|---|
| 監聽 port、接收連線 | ✅ | ❌ |
| 解析 HTTP bytes | ✅ | ❌ |
| 建立並執行 event loop | ✅ | ❌ |
| 開多個 worker process、`--reload` | ✅ | ❌ |
| routing、request 驗證、DI、OpenAPI 文件 | ❌ | ✅ |
| lifespan（startup / shutdown） | ✅ 發出事件 | ✅ 執行你寫的 lifespan |

---

## 2. ASGI 介面

ASGI（Asynchronous Server Gateway Interface）規定 server 怎麼呼叫 app。一個 ASGI app 就是一個 async callable：

```python
# raw.py — a complete ASGI app, no framework at all
async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    await send({
        "type": "http.response.start",
        "status": 200,
        "headers": [(b"content-type", b"text/plain")],
    })
    await send({
        "type": "http.response.body",
        "body": f"hello {scope['path']}".encode(),
    })
```

```bash
uvicorn raw:app --lifespan off
curl localhost:8000/abc      # hello /abc
```

| 參數 | 內容 |
|---|---|
| `scope` | 這次連線的資訊：`type`（`http` / `websocket` / `lifespan`）、`path`、`headers`、`client`… |
| `receive` | `await receive()` 讀取事件，例如 request body、client 斷線 |
| `send` | `await send({...})` 送出事件，例如 response 的開頭和 body |

`app = FastAPI()` 建立的物件也是 ASGI app。uvicorn **每收到一個 request，就在 event loop 上 `await app(scope, receive, send)` 一次**。FastAPI 把 `scope` 包成 `Request`，把你回傳的值轉成 `send` 事件。

```mermaid
sequenceDiagram
    participant C as Client
    participant U as uvicorn
    participant A as FastAPI app
    C->>U: GET /items/1
    U->>U: 解析 HTTP → 建立 scope
    U->>A: await app(scope, receive, send)
    A->>U: await receive()（讀 body）
    A->>U: await send(http.response.start)
    A->>U: await send(http.response.body)
    U->>C: HTTP response
```

- 一個 request 只呼叫 app 一次，之後都透過 `receive` 和 `send` 溝通。
- Response 分兩次送：先是開頭（status、headers），再是 body，所以可以 streaming。

---

## 3. WSGI vs ASGI

| | WSGI（舊） | ASGI（新） |
|---|---|---|
| app 型態 | sync function：`app(environ, start_response)` | async function：`await app(scope, receive, send)` |
| 一個 request 佔用 | 一條 thread（或一個 process） | 一個 event loop 上的 coroutine |
| WebSocket、streaming、SSE | ❌ | ✅ |
| lifespan 事件 | ❌ | ✅ |
| 代表 server | gunicorn、uWSGI | uvicorn、Hypercorn、Granian、Daphne |
| 代表 framework | Flask、Django（傳統） | FastAPI、Starlette、Django（async） |

FastAPI 建立在 **Starlette**（ASGI toolkit）之上，所以一定要用 ASGI server。

---

## 4. uvicorn 的可替換元件

uvicorn 本身也是組裝出來的：event loop 和 HTTP parser 都可以替換。

| 元件 | 預設（`auto`） | 純 Python fallback |
|---|---|---|
| event loop | `uvloop`（C 實作，較快） | 內建 `asyncio` loop |
| HTTP parser | `httptools`（C 實作） | `h11` |
| WebSocket | `websockets` | `wsproto` |

`auto` 的意思是：有安裝就用快的版本，沒有就退回純 Python 版本。

```bash
pip install uvicorn               # minimal: asyncio loop + h11
pip install "uvicorn[standard]"   # adds uvloop, httptools, websockets, watchfiles (for --reload)
pip install "fastapi[standard]"   # FastAPI + fastapi-cli + uvicorn[standard]
```

實測（裝了 `fastapi[standard]`）：在 endpoint 內用 `asyncio.get_running_loop()` 看到的 loop 型別是 **`uvloop.Loop`**，不是 asyncio 的預設 loop。

> [!note] uvloop 與 Windows
> uvloop 不支援 Windows，在 Windows 上會自動退回 asyncio loop。

---

## 5. 其他 ASGI server

| server | 特點 |
|---|---|
| **uvicorn** | 最常見，FastAPI CLI 的底層 |
| Hypercorn | 支援 HTTP/2、HTTP/3、trio |
| Granian | Rust 實作的 server |
| Daphne | Django Channels 的官方 server |

因為介面是 ASGI 標準，同一個 FastAPI app 可以換任何 ASGI server 來跑，程式碼不用改。

---

## Self-Test
1. FastAPI 為什麼不能自己跑起來，一定要搭配 uvicorn？
2. ASGI app 的三個參數各是什麼？
3. FastAPI 的 event loop 是誰建立的？
4. Flask 能直接用 uvicorn 跑嗎？FastAPI 能用 gunicorn 的預設 sync worker 跑嗎？
5. `pip install uvicorn` 和 `pip install "uvicorn[standard]"` 有什麼差別？

<details>
<summary>答案</summary>

1. FastAPI 只是 framework，只負責處理 request；監聽 port、解析 HTTP、建立 event loop 是 server 的工作。
2. `scope`（連線資訊）、`receive`（讀取事件）、`send`（送出事件）。
3. uvicorn（或其他 ASGI server）。
4. Flask 是 WSGI app，要用 `--interface wsgi` 或 WSGI server；FastAPI 是 ASGI app，不能用 gunicorn 的 sync worker，要用 uvicorn worker。
5. `[standard]` 額外安裝 `uvloop`、`httptools` 等 C 實作的元件（效能較好），以及 `--reload` 需要的 `watchfiles`。

</details>
