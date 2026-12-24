---
title: HTTP Streaming Response
aliases: [SSE, Server-Sent Events, chunked transfer, EventSource]
tags: [streaming, http, sse, fastapi]
created: 2026-08-17
related: ["[[04-streaming-flow]]", "[[02-astream-events]]"]
updated: 2026-10-30
---
# HTTP Streaming Response

## 1. 標準的 HTTP request / response

傳統 HTTP 的交易是**一次性、不可分割的**：
1. **Request**：client 開一條 TCP 連線，要求一個資源（例如 `GET /index.html`）。
2. **Buffer**：server 產生或讀取整個檔案，放進記憶體 buffer。
3. **Response**：server 算出 payload 的確切大小，設定 `Content-Length: [bytes]` header，一次把整個 payload 送出，然後關閉連線或放回 pool。

這對靜態檔案和小 JSON payload 很好用。

- 但如果是下載 4 GB 的影片，或等 AI model 思考並寫一篇 1,000 字的文章：
  - 把整個 response 放在 server 記憶體裡，或
  - 讓 user 等 30 秒才看到第一個字，
- 都是很糟的使用者體驗。

---
## 2. Streaming Response

HTTP streaming 把這個一次性的流程變成**持續進行的對話**：server 不等完整 payload，資料一產生或一讀到就立刻開始送。

```mermaid
sequenceDiagram
    participant C as Web App（client）
    participant S as Web Server
    participant D as 資料來源（例如 LLM）
    C->>S: GET /resource HTTP/1.1
    S-->>C: HTTP/1.1 200 OK<br>Transfer-Encoding: chunked<br>Content-Type: text/plain<br>（沒有 Content-Length）
    S->>D: request data
    loop 直到資料結束
        D-->>S: fetch data
        S->>S: prepare chunk
        S-->>C: write chunk
        C->>C: decode chunk
    end
    S-->>C: 長度 0 的 chunk（代表結束）
```

- 連線保持開啟：header 先送出、沒有 `Content-Length`，body 之後才一塊一塊來。
- server 進入一個 loop：抓一小塊資料、準備好、直接寫進 socket；client 即時 decode 每一塊。
- 最後一塊是長度 0 的 chunk，client 看到它才知道 body 結束（HTTP/1.1 chunked 規格；原圖沒有畫這一步）。

<br/>

> **Client 怎麼知道不要關閉連線**：
> - 平常 browser 或 API client 會一直讀，直到收到 `Content-Length` 指定的確切 byte 數，碰到上限就停止讀取。
> - streaming response 時，server 完全不送 `Content-Length` header。
> - 改用兩種主要的 header 策略之一，告訴 client body 是一條沒有固定結尾的 stream（見 <u>Section 3</u>）。

---
## 3. Header 策略（用來通知 client）

| Feature | 標準 Response | Chunked Streaming | Server-Sent Events（SSE） |
| :---- | :---- | :---- | :---- |
| **連線存活時間** | 瞬間（很快關閉） | 持續（保持開啟） | 持續（保持開啟） |
| **Content-Length** | 必要 | 省略 | 省略 |
| **資料格式** | 任何（JSON、HTML 等） | 原始 binary 或 text | 嚴格的 UTF-8 text（`data:` 格式） |
| **Client 處理** | 等完整 payload | 手動處理 chunk | browser 的 `EventSource` API 輕鬆處理 |
| **主要用途** | REST API、抓網頁 | 影音串流、檔案下載 | 即時 dashboard、LLM 輸出 |
| **Chatbot 用途** | | **簡單 chatbot**：只需要把原始 LLM token 推到畫面上 | **複雜 Agent UI**：需要結構化、多頻道的 stream（例如 token chunk、tool 開始、error、自訂 log） |

---
### 3.1 原始 Binary / Text Stream（`Transfer-Encoding: chunked`）

這是 HTTP/1.1 原生、較底層的機制：把 response body 切成一連串動態的「chunk」。

```python
import socket
import time

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("localhost", 8000))
server.listen(1)
print("Listening on http://localhost:8000...")

while True:
    conn, addr = server.accept()
    # Read the incoming request headers (ignoring for simplicity)
    conn.recv(1024)

    # 1. Send the Headers (Notice: Transfer-Encoding: chunked)
    headers = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: text/plain\r\n"
        "Transfer-Encoding: chunked\r\n"
        "Connection: keep-alive\r\n"
        "\r\n"
    )
    conn.sendall(headers.encode("utf-8"))

    # 2. Stream Chunks
    chunks = ["Hello, ", "world, ", "this is a stream!"]
    for chunk in chunks:
        time.sleep(1)  # Simulate delay in generating data

        # Calculate hex size of the chunk
        size_hex = f"{len(chunk.encode('utf-8')):x}"

        # Format: [size_hex]\r\n[data]\r\n
        raw_chunk = f"{size_hex}\r\n{chunk}\r\n"
        conn.sendall(raw_chunk.encode("utf-8"))

    # 3. Terminal Chunk (Size 0) to signal the end of the stream
    conn.sendall(b"0\r\n\r\n")
    conn.close()
```

- 每一塊資料的格式：16 進位長度 → `\r\n` → 資料 → 再一個 `\r\n`。
- 最後送一個長度 0 的 chunk（`0\r\n\r\n`）表示 stream 結束。

**為什麼需要它**

一般 response 靠 `Content-Length` 讓 client 知道 body 在哪裡結束（<u>Section 1</u>）。但 stream 開始時，server 還不知道總共會送多少：
- **沒有 `Content-Length`、也沒有 chunked**：client 只能等 server 關閉連線，才知道 body 結束；這條連線也不能再給下一個 request 用。
- **用 chunked**：每一塊自己帶長度，最後用長度 0 收尾。client 不必等連線關閉就知道 body 結束，連線可以保持開啟（`Connection: keep-alive`）重複使用。

**實測：線上實際傳了什麼**

用 `curl --raw`（不拆 chunk 包裝）接上面的 server，再用 `od -c` 印出每個 byte：

```text
0000000   7  \r  \n   H   e   l   l   o   ,      \r  \n   7  \r  \n   w
0000020   o   r   l   d   ,      \r  \n   1   1  \r  \n   t   h   i   s
0000040       i   s       a       s   t   r   e   a   m   !  \r  \n   0
0000060  \r  \n  \r  \n
```

| chunk 內容 | bytes | 長度欄（16 進位） |
| :---- | :---- | :---- |
| `"Hello, "` | 7 | `7` |
| `"world, "` | 7 | `7` |
| `"this is a stream!"` | 17 | `11`（16 進位的 11 = 10 進位的 17） |
| 結尾 | 0 | `0` |

- 第三塊的長度欄是 `11` 不是 `17`：長度一律用 16 進位寫。
- 長度算的是 **bytes** 不是字元，所以 code 用 `len(chunk.encode('utf-8'))`；中文一個字在 UTF-8 是 3 bytes。
- 不加 `--raw` 時，curl 會自動拆掉這些包裝，只印出 `Hello, world, this is a stream!`。

> 實測：2026-10-30，Python 3.14.4、curl 8.18.0；port 改成 `8765`，其餘 code 同上。

**限制**

- 只用在 HTTP/1.1；HTTP/2、HTTP/3 有自己的 frame 機制，不使用 `Transfer-Encoding: chunked`（引自 RFC 9113，未實測）。
- 不能和 `Content-Length` 同時送（引自 RFC 9112，未實測）。

---
### 3.2 Server-Sent Events（`Content-Type: text/event-stream`）

SSE 是建在 HTTP streaming 之上、輕量且標準化的 browser API 包裝。

- 它是**單向**的（Server → Client）。
- 很適合推送即時通知或 LLM token。

![HTTP 與 SSE 的對比圖：上半是一般 HTTP，一個 Request 對一個 Response；下半是 HTTP With Server-Sent Events，一個 Request 對應一條持續送出的 Response Stream（多個箭頭）](images/http-vs-sse.png)

chunked transfer encoding 處理的是原始 bytes；SSE 則要求特定的文字格式：
- **Headers**：需要 `Content-Type: text/event-stream` 和 `Cache-Control: no-cache`。

```python
import socket
import time

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("localhost", 8000))
server.listen(1)
print("Listening on http://localhost:8000...")

while True:
    conn, addr = server.accept()
    conn.recv(1024)

    # 1. Send SSE Headers
    headers = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: text/event-stream\r\n"
        "Cache-Control: no-cache\r\n"
        "Connection: keep-alive\r\n"
        "Access-Control-Allow-Origin: *\r\n"  # Allow browser EventSource to connect
        "\r\n"
    )
    conn.sendall(headers.encode("utf-8"))

    # 2. Stream SSE-formatted packets
    tokens = ["Hello", " world", ", ", "this", " is", " a", " token"]
    for token in tokens:
        time.sleep(1)

        # SSE FORMAT: "data: [payload]\n\n"
        raw_event = f"data: {token}\n\n"
        conn.sendall(raw_event.encode("utf-8"))

    # 3. Cleanly close connection when done
    conn.close()
```

- SSE 不需要 16 進位的 chunk 大小。
- 而是告訴 browser 我們在送 event stream、保持連線開啟，並在每則 message 前加 `data:`，以兩個換行結尾（`\n\n`）。

**為什麼需要它**

chunked 只解決「body 什麼時候結束」，沒有定義「一則訊息」在哪裡結束；chunk 的邊界在傳輸途中可能被合併或切開（見 <u>Section 5.1</u>）。SSE 在這之上補了三件事：
- **訊息邊界**：每則 message 以 `\n\n` 結尾，client 依它切，不靠 chunk 邊界。
- **browser 內建解析**：前端用 `EventSource` 就能一則一則收到 message，不用自己拆字串。
- **斷線自動重連**：連線斷了，`EventSource` 會自己重新連上（見下面的實測和 warning）。

**實測：線上傳了什麼、`EventSource` 收到什麼**

用 `curl` 接上面的 server，再用 `od -c` 印出每個 byte（沒有長度欄，只有 `data:` 和 `\n\n`）：

```text
0000000   d   a   t   a   :       H   e   l   l   o  \n  \n   d   a   t
0000020   a   :           w   o   r   l   d  \n  \n   d   a   t   a   :
0000040       ,      \n  \n   d   a   t   a   :       t   h   i   s  \n
0000060  \n   d   a   t   a   :           i   s  \n  \n   d   a   t   a
0000100   :           a  \n  \n   d   a   t   a   :           t   o   k
0000120   e   n  \n  \n
```

改用符合規格的 `EventSource` client 接同一個 server（每則間隔改成 0.2 秒），收到的 message：

```text
[48ms] open #1
[249ms] message data="Hello"
[446ms] message data=" world"
[646ms] message data=", "
...
[1448ms] message data=" token"
[1455ms] error (readyState=0)
[4463ms] open #2
[4663ms] message data="Hello"
...
[5866ms] message data=" token"
total opens=2 messages=14
```

- `data:` 後面的**第一個**空白會被拿掉：線上是 `data:  world`（兩個空白），收到的是 `" world"`，token 本身的空白保留。
- server `conn.close()` 後，`EventSource` 觸發 `error`，`readyState=0`（CONNECTING），約 3 秒後（1455ms → 4463ms）自動重連，整段 stream 又收了一次：7 個 token 收到 2 次，共 14 則。

> 實測：2026-10-30，Python 3.14.4、Node v24.20.0（`node --experimental-eventsource` 的內建 `EventSource`）、curl 8.18.0；port 改成 `8766`，`time.sleep(1)` 改成 `0.2`，其餘 code 同上。

> [!warning] server 關閉連線不等於「stream 結束」
> 對 `EventSource` 來說，連線被關是斷線，會自動重連再要一次；上面的範例 server 每次都從頭送，client 就會重複收到同樣的 token。
> 要讓 client 停下來，server 要送一個明確的結束 event（例如 [04-streaming-flow.md](04-streaming-flow.md) <u>Section 3</u> 的 `{"type": "done"}`），client 收到後呼叫 `es.close()`（推論，未實測）。

**其他欄位**（引自 WHATWG HTML 規格，未實測）

| 欄位 | 範例 | 作用 |
| :---- | :---- | :---- |
| `data:` | `data: Hello` | message 內容；同一則可以有多行 `data:`，client 會用 `\n` 接起來 |
| `event:` | `event: token` | event 類型；前端用 `es.addEventListener("token", ...)` 分開處理（<u>Section 5.2</u> 的範例） |
| `id:` | `id: 42` | 重連時 browser 會帶 `Last-Event-ID: 42` header，server 可以從斷點續送 |
| `retry:` | `retry: 10000` | 改變自動重連的等待時間（毫秒） |
| `:` 開頭 | `: keep-alive` | 註解，client 忽略；常用來定期送出，避免 proxy 因為閒置切斷連線 |

**限制**

- `EventSource` 只能發 `GET`，不能帶 request body，也不能自訂 header（例如 `Authorization`）（引自 MDN，未實測）。
  - 像 [04-streaming-flow.md](04-streaming-flow.md) <u>Section 3</u> 的 `POST /chat`，前端要改用 `fetch()` 讀 response 的 `ReadableStream`，自己依 `\n\n` 切 message。

---
## 4. Chunked 和 SSE 在同一個 response 裡一起用

<u>Section 3.1</u> 和 <u>Section 3.2</u> 看起來像二選一，其實它們在不同層：
- **chunked**（`Transfer-Encoding`）：HTTP 傳輸層，管 body **怎麼切塊送**。
- **SSE**（`Content-Type`）：內容層，管 body 裡的**文字長什麼樣子**。

> 一句話：chunked 是 HTTP 切 body 的方式，SSE 是 body 裡的文字格式。

---
### 4.1 只送一個 request，response 的 header 兩個都有

client 只送**一個 request**、收到**一個 response**；「一起用」是指這個 response 的 header 同時帶兩個，各管一件事：

```text
HTTP/1.1 200 OK
Content-Type: text/event-stream     ← SSE：body 裡的文字是 event 格式
Transfer-Encoding: chunked          ← chunked：body 用 chunk 一塊一塊送

d\r\n                               ← chunk 1 的長度（16 進位，13 bytes）
data: Hello\n\n                     ← chunk 1 的內容：一則 SSE event
\r\n
e\r\n                               ← chunk 2 的長度（14 bytes）
data:  world\n\n                    ← chunk 2 的內容：下一則 SSE event
\r\n
0\r\n\r\n                           ← 長度 0：body 結束
```

- 示意，未實測；`tokens` 取自 <u>Section 3.2</u> 的範例：`"data: Hello\n\n"` 是 13 bytes（`d`），`"data:  world\n\n"` 是 14 bytes（`e`）。

---
### 4.2 Client 分兩層拆

1. **HTTP 層（chunked）**：依每塊前面的長度拆掉 `d`、`e` 這些包裝，看到 `0` 就知道 body 結束。
2. **SSE 層（event-stream）**：拆出來的文字是 `data: Hello\n\n`、`data:  world\n\n`，`EventSource` 再依 `\n\n` 切成一則一則 event。

所以 <u>Section 3</u> 的兩個範例各只示範了一層：
- <u>Section 3.1</u>：只有 chunked，內容是純文字。
- <u>Section 3.2</u>：只有 SSE 格式，沒有 chunked，靠 `conn.close()` 結束 body。

> 實務上，FastAPI 的 `StreamingResponse` 送 SSE 時，因為不知道總長度，HTTP/1.1 底層通常會自動用 chunked 傳輸（推論，未實測）。

---
## 5. 這兩種怎麼處理 JSON

真正的問題不是格式*能不能*支援 JSON，而是資料在網路上被切成 chunk 時，client 怎麼知道一個 JSON object 在哪裡結束、下一個從哪裡開始。

---
### 5.1 Raw stream

在 raw stream 上，網卡不在乎你的 JSON 語法，只是把 bytes 送出去。

- 連線很快、或 server 送得很密集時，chunk 會在傳輸途中黏在一起，frontend client 收到一個合併的 buffer。
- 依網路壅塞、CPU 排程或封包大小不同，client 的網路 buffer 醒來時可能這樣讀到：
  - **合併（Coalescing）**：`{"a": 1}{"b": 2}{"c": 3}`（一次讀完）
  - **切斷（Fragmentation）**：第一次讀到 `{"a": 1}{"b": `，第二次讀到 `2}{"c": 3}`

> 因為 TCP 是連續的 **byte stream**，不是 packet stream，client 天生無法判斷邏輯上的 JSON object 從哪裡開始、到哪裡結束。

---
### 5.2 Server-Sent Events（SSE）

SSE 是建在 raw text stream 上的輕量 protocol，就是專門為了解決這個切分（framing）問題。

- 它引入一個嚴格、以行為單位的格式，扮演「信封」的角色。
- 依 protocol 規定，每個 event payload 都以 `data:` 開頭、以兩個換行（`\n\n`）結尾。

```text
// The browser's SSE parser sees this:
event: token
data: {"type": "token", "val": "Hello"}

event: status
data: {"type": "status", "val": "thinking"}

// It automatically extracts ONLY the string inside "data: " and hands it to you:
// Message 1 payload: '{"type": "token", "val": "Hello"}' -> JSON.parse() works perfectly!
// Message 2 payload: '{"type": "status", "val": "thinking"}' -> JSON.parse() works perfectly!
```

---
## 6. 各自需要的 MIME type

### 6.1 原始 Text / Binary Stream

串流沒有格式的連續文字 chunk 時（例如 `astream()` 的基本 LLM 輸出），用標準的 text type。

| 格式 | Media Type（Content-Type） | 用途 |
| :---- | :---- | :---- |
| **Raw Text** | `text/plain` | 最預設的選擇。告訴 client 會收到連續、沒格式的標準文字 stream |
| **Raw HTML** | `text/html` | 告訴 client 會收到 HTML markup 的 stream（例如即時渲染文件預覽） |
| **Raw Binary（Octet-Stream）** | `application/octet-stream` | 串流任意原始 binary 檔案時用（例如 PDF、圖片生成的 byte array、壓縮檔） |

---
### 6.2 Server-Sent Events（SSE）

SSE 有一個**嚴格、正式向 IANA 註冊的 media type**。

- 不用這個確切的 type，browser 原生的 `EventSource` API 會立刻失敗，拒絕解析 stream。

| 格式 | Media Type（Content-Type） | 必要的輔助 header |
| :---- | :---- | :---- |
| **Server-Sent Events** | `text/event-stream` | `Cache-Control: no-cache`、`Connection: keep-alive` |
