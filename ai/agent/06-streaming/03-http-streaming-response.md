---
tags: [streaming, http, sse, fastapi]
created: 2026-08-17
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

```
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

![HTTP 與 SSE 的對比圖：上半是一般 HTTP，一個 Request 對一個 Response；下半是 HTTP With Server-Sent Events，一個 Request 對應一條持續送出的 Response Stream（多個箭頭）](data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAT0AAAE7CAIAAAAgoMHXAAAuYUlEQVR4Xu19T4gcR5Z+3fe6IISv0qWZY1+kg6HxgEbeZa1lx2awxfTPPw1mfwjvzw1jC8amWWuw8UEHDcNatjXLLGrWnkODVmMhYY9BBxsdRKPVoRkWvD3Q0N3WwbODy4jp8SX36/hUr19HZFZXV1VWZWR/H48iK/Jl/H1fvIjIzMhOIQhCbujEAYIgNB7irSDkB/FWEPKDeJsBtv/y3c0e7ty5g78Wjr92Cn+73z6yv1VYW1u7f/9+HJqgT2xIdPOrP+7NozBRiLcZAEzr9HD06FHjDHhl4QDUwCgfUoorV67Mz8/HoQkQeZ/YkI3FxcW92RQmB/E2A3jezszMeN6CP0akwXm7sLAQhyboz1tC1J0WxNsMMF7eLi0tDeFvEf9CwMmTJ53WjpPfm1lhEhBvM0DEWzCK4SlvGUiBX7WrQFQLt2spiNDUMHf1ap63p0+f5rwav9Elj3MpTBDibQaI5rdweosBOEh5a4BftavAW3/Kw5MQRPWnPG/hZsXb5kC8zQCet1Wom7dQQ0+Rrmndv3/fXyJMBuJtBmgCb0uBwbPXFyYG8TYDNJO3IK3NloUJQ7zNANG6FP5y6QgHE5vf8oYth8qIWcPj6UK8zQAHWk82jJe3Pl1h6hBvM0DE2z73b/1VY+etnm1sDsTbDCDeChHE2wwAwsz04FeDcIC/DD958mTE25s3b4LMPLuwsOBPeVgMUI5mrfhrMWgVqlEQb/OAPcYUkacqvAgPSIDwCOdvdNZgCqXulKdK4xemCPFWEPKDeCsI+UG8FYT8IN4KQn4QbwUhP4i3gpAfxFtByA/irSDkB/FWEPKDeCsI+UG8FYT8IN4KQn4QbwUhP4i3gpAfxFtByA/irSDkB/FWEPKDeCsI+UG8FYT8IN4KQn4QbwUhP4i3DUX320eLb/3a5N1f/Xb193+IlSaF27+7d+aFn5du+ChMBeJtQwHeHvneS2DLq298ADn13JszJ15e+c//ivUmAvAWqYu3zYF421CQt3Cz/AvO4C8cr/29/vHnSx994p0wLgHBEI6zCOcpHIPttvsxAo3823/5DvqIBCH8JjUD8ZeBvAqXXPrFb048/TPEPK2OQ4gg3jYU5C34YyH4C8dbBCrOfv+ncMVnf/IOAsE96vPvk09fgHOee+Z1/CIcZOs8MU8Og5PQAQN5jNjgRc9feB+/jBnAASJnIJQRLY4Rggjxi6iM4cIUId42FCAM6US/6ikKIj374ttUg0OGGj0nFKBcBGKDnNRBCBSMt7jW+Ax9Dn1xlpHvfNDkxMvsLKAMHbpcHIC0UGvmVwuQVdQDqqjdAmOw4dUOb/EHzYl+uq0CX4ERZl7TM/IWOYdfBQlBG3IS4QgEJzF2haDh4ANRNBKYZSQ/+/MWFYI48Xvx8jJ+oYPYGE5PC/ZajYHSUG5sBaKkz7/y3rUbd9str731IXtPFLmDxoBlo/GWP3vQYoG9ggDNdBelsPktJ5zmBslb8goCWtIrprxFeYv9eMtIGI/NXXGAsxxs80L622byFjncKeDmNw+/K7b+3GZBAdF87F47aDP8aXeZUbqNRwW8FseZWSCa39INkjlcXmY415CK4BJNH6YMmtHfQsGHo482PiPc1q6WwhLXZljuYu/GC+nkuZ7s17eaA+QKhVr70/Z6t2i3wIwvXb3FlYgO+mk4WwSlem0SFBD2mhdvO50f+fVk/PXrUhwtY5DMDpi+FEw7PneBq1bkrQ+H4Cq/LoXws2HmDOVu+Ogebzjh1JNhfYs9BcM7x84hD03zuuAtSgR/mzZ6ywQ2DKru4S2cUqrXJsmOtxwee5Kshls7XM7tuls+/hIEcnnJxskEoqIj3Qy3iHw4Pa2FMN2lcB/IAhm+Gu4hMQNDA3lATnyKI4K8nYq/TUd2Y5Q0uRLejsXfYiyaBlYJcgYLGLugSFVlzou3o2A73O+xsXSjgB4B7t1mzqOjj7+FQcIYcAqC4/72CU2QH5r4LTWhSGhs9SHN7aC8Re7tYn+cCnsI1l1/TcpGzbOkNAOHjbd8OjI+0QCAZhjGYxAOso1lyN2Ht2AgbBv9FwQDkC9Wt0oJSWvB1BEWAs3nX3lv+bMHpYzwgqhqRakNx7xNy4MQ5B79InrHI+GOPzut0gJcu3EXLQG1mXAfH/VVqukldZXjkrQs64eMtw3HSlge5y260b1u1TiZLc6FAAjSwjGom1omQl5760PedaMmjmH8pYY0RSnhbdS7kLTsF1kYHGPolZaZmlbmPprTFfG2UQDZjs89vrU+InVL/S3MDxT1ZknLTE0dmitrX3s1Uhfup4E2HPM26lqogeqICpN2V9BEX2X0tgpCXTSq2OJt08BnOUanbqm/JRtT3mIwnPIWnOfNahNECKvO0t+ihDbGMEmHyowr0mT/J94K/cHHOUjdoee6pf6WLX4+PFnNATnvjZWaJUJgwzZ05zg5dVGpbIR1r42w4jVGqVohKuFt1LVshE6IXZSVJO2rSjUxy8V0d9++aque9WRIVZnF2waCT3TQcoajbhVv18O6FEzx2RffRtPDyKFTZZac7mF+B2V4Wvjq1NTTS2pFasYlvE1zictQbJxFMSCf3vuyqsxMAKw2zTS29JJakaZYB2+3w61OiB/mbYb35nivNbrh2f32UXTKLHU73B31p3ycFnKgOHnhgHGu9u4MF/vFGZ0aPc4RB8wrZeNkky13RzRlwnCapl8fSt3PQLy1zA1YEl/s9Gwq1qJjB2JOk6uDt3wUETa3M58PTymshgcMTWBPcCZ85mk73FP1Z2fDo4h8cpBPF/tTx+cu9InTPyPFQFM403sMe+mjT6I4Z/vms744u+EdwyhOsJQ2gDj598nwhBYTGhzkbam/rVv84Ha8kqa1XsrbAcmWr9TK25neThSr4Rl3b76eD7wt4cX4AJ30wj5x8t4s4gTzozjN9NO+wMcZXWVxGse8gFSDxJme6hMnOibyFnEyCY6WD9qh9/e3bZIS3lb529ZIHbwtgtH4IV9RNk62U+lY0fsWCzexU2OJs38+fXL944xOjR5nrePkNol4KzQFti41HGmLnp/nw4npgLNN8jDcc+UQ5vF7fFvhZTc/R22TsFdCr+w9lTB1XP/4czTKKKQlZsMDFV+sbrVbrt24ix6Kvufxe/Ogbvp+fZsE80BbBBKagJXeg8qzvT0chgYu5zyfM2RKNJ3OVHxxToSt+VjknX1qQF3ueGKCISXJnKNwCQRF8IGYDoi0zcFKeCmfFjkiaQ3d8P4wBSZ9fO7Cf7//w//597/NVP75pX8EK32hfGHL94Xj4DkOzQfIvKayjcXoc9p9ASsHbzf/9Zli+QdZysdPgbe8g1iK1vLWRhRCo8Dl3/F62hTZ83b5B+Kt0CDwyY2dJyVqI23RAt7K3wqNwnbYlnm4R5H7A3GaoFMAb+//8jlQN0ex+a0vlC+seCtkD06YvXAxllvhZSp8JtQXqnPsHPflLMRbIXd0wwbx127cXVn7ut3y6b0vZ3pPlYq3Qt6AHZ967s1D97xUXA0B4q2QC26Hb/MeuueT42oIEG+FXCDe7kK8FXKBeLsL8VbIBeLtLsRbIReMi7dbbsOzrUZuIyHeCu3BWHi7kbxyUrrb0XRFvBXag7HwtnRznFRtuiLeCu2BeLsL8VbIBWPh7VayqarGyVNAC3i73fuYLWVl5A/PthVj4e16mOLaulT320epwtRFvM0AMJ3OsXOzvQ+4zJx4GdZZx2s0uWNcvG2+iLcZoBs2Z+b2Ot3wdXn85VbMBN/tipwwt2jxgTxOwy3Qb4BCb1OEyKONURBeFTjd3kS83YV4O3WQt/beFgD3y0bphm3EO3/9484T83DIpA0CcXYn8Ng52/XP2N75qxdwyjw2+LYT+MQ8An0quBAx70Te+RHisfe2UZl8jwz69jns1bB5+k4kT8zjkmkN48XbXYi3UwdfT0M7caNwUMgIBuaAMOQJjjGKLgK1oEBa4pie+XZ4MRUtvR0+ZXTi6Z+x1fnZAb4RhjhxIY+5gSA5D03orIZv/JirR/wIp+OdcZ8RwVV+LDBJHCreXrp6S7xtNEgMv58oKMolkzNhq8qV8KmEHbd57Nxm+FAAKQo7toEreWu7RsMrnnruTR48++LbNiRG5HStOLB2Z4TkMFJE74AqJY2L4Gw5jGc2GPNUXO5K+AT26uY3MOvWy/OvvMf+UbxtKDhO5k4ldImkEJ0bSMIB7fmwyyyJCi6dD5/kMk9I3tpOTmA1ri0CD21kuxk20KY+rmV3XvR4y2pEoqAoEkU2uA01z+KY2cBV7FZ47YTBbgi+qN2CxrUPBZfzFo2EuohD8wEy72eGOcLPb7fD97s4HuYx+l1Ts/mtLRqBhBwzk7ckfBHoCikCge1TXavhOx3kZ8pbXmsOHMqc9+JaTGutc9yc6uoUMoOKQs7Zi/EAZfl/z7+crzx1+p/QWFYoCDtxFrmStzCOODQT0LJb4G9BDFsZAos6f/1j/t05PnYO/o2TXvawMNxO50doWhQcnCQ/b4dPZnGMjToxp02uwn9yomtfcoCCHycjFcS2k5Nj56CMaxEPjjnwZu+AdHcCOz9qVEfZDfs5fnv174ql05nKMPs5irdDA6nDjtFNmvcbDlzytalpEZgJ4VgU4UgF4ovpA5m6zW8RFcLN8RbBQ6KVkU86Twbi2LtQXMUxtilbCAFlRHvx8rLPZxNA3n71L39f/NvfZClD8zbfcfIUeUvSwr/BEdW6P/CAiOa3hweHlLcw+tzXpbxvmRjgkTgutVnidHE73L891LxNxp+5yEC83QxbRZtgOAR/60PyEmQeZfYhI45aBwHXQppDWmJaa7wTBgbqcDZewNtfv/LSf1z4v5nK//nh/6f7sRJ5V7TDWwzteGuhxQI61TdyBjfM0y72HicSJga4mRNP/4x3pCjPv/IejB6/+QrXkH2J5p55HQf0QJ3rYfnxi9Wt1c1vWizLnz2YHfk7q6WwOS097SHxb83BangCBAacfq+8TfLwuwJmDA/EdfsOxpMXLy8/DF9k97LxKA7JSLhPtP+LAp4KdzLiZh8ZIu10cfswPee4+3xyFW9bJiggWnfsvOWc1p77FSYP8bbNMnbe2pyWDzlw1oFADGMw3fJig3OkHp2y/PBmqRe7rdo/Tt6bHW+cdeQzjTO6UcyoGHIgiLcTlXQEPy4pHeGPnbcgDKZVfKkd7GXMDOSwmcJn/Ytg1j7chE+uYbA90/uKHMWebSqNk3fpQBimXhonmDCuOHGW5Bw6n1wa9NI5di6Kc7hHfabIWxhbNzxeOnapsuGBeLsVZsOIwg5SnVLNVCGSdNvL8SLN6th52w3P90Ng5TBKe0gYxodhs8nxucevxRXhaZbZMKim4PhS7923lfCSnZczvXdlu+FtW39qttdNVMVpz1T5U/3jhFiciCGKc7H3zsBKePnGX4XyVpV93zh5yso+3KM+fXjLdQ0es09PdUy85iA2XPdaRqkN789bhHx670u0BPvC1976cHXzmzSu9VBOaKLuqInYSisxkvqwXbaj19h5WwRLRZy0ueHGeMLoqOItzHJl7Wv0BTBLjoyWP3tQSl1YNWwbFk5N9MXXbtxNGZFetd3bj6oOSVPcn7fIE6g4G96itqEgxjxpsUnaQTSnK3XwtghzMzouNHmjHqw/PKjiLcQGRBC+yQxbLbVMkHa2t5XXXNjNq4rkU5T9eUsNXxKWHB1Y5HKhiQEPDNdr4sJUc7pSE2+LQF2OD2frfLRDqEIpb2F7X6xugX6RWaamDk3YqlejqcP3NMqA14fmLSRlY6km6qtqUD0tqY+3RaAuG1ted/Ko4i1s1RYOKbDSS1dvpQNgPs/gNdELwwPn52854mdROdiYCXsdpWVmBXEQYpqonX3LvJF8Tntckqa1XjNvi94yLIuvue4kUcpbtjgsFs0BErJdMCwqdSewVUxoZ8KuQLTkAQeMG2Ehtg4pTXp/3jJPKCRO8TlJDPdL46ImCuk1twYgba1IU6ybt4UbMM/0to8QJoAq3tLMYI3wnK+G14xLSUvZCss0i+HFaXgdaO5rw9s1ryenGRiIt+u9ZfStsCyexlKqSUkVUqkPVWtxdfO2cNQ9nG/PTQV9eLveu6lDqSLtQTVNvz7AhtM8DMrbumUjGeKORdKE1ifF2yJQly6XdzWFutGft3VLan5jkTSh9ebwdpIyMd4SdQ+iBMN0eTtJEW+F9uCw8ZbPme28f3vquTdX1r5GyVssn977csbtAC60BpiPHPneS2hfDC/Tdm+NbIR14t33b7fDey2dY+fs2dH2yWz4jI1uz7QVaFnuFHsmbBDdVjkSdsnlFGx3f6mV8MGItkq3/v2lhCliM2zy3m7xdyjK93MUBKHJEG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5Afxdhdra2vz8/MLCwv4vX//voVvfvXH7reP8Lv9l++ceoFACk758AFhl8cn2gJUF6suqrexwxIariGmCOZ5CDM4MG9RR/MOPj0LPH36NMJJg/5YWlq6efNmHJoAUSFCRBufCDRDDGmxI/3obBEKQooyEujfuXOn0wMyRjUkjb8zMzNHjx61QAIXzvTged4fSOjKlSt2LTKJ1JF0rJczUGmLi4soGgp48uRJHODv4FV0UKA+0TpICy2FpOPTAftaY33Z6wNUC3MOpDbcBwfmLWI34wZ8Yj58LcCHlAImi0qPQxOgTvvHhsKn9e4V0krxEcK2EAL+W4hRFNFaIGrZx4Cr7NSAxOtTClRF3X5pMvDVGCHq+MYFtIsl0Ye3LiMlGLAFxws0umUgNdE+GIa3IElpYj58wrztBOpGJfe8SpvTRwiHUISi3enBovJqyKqPYQjemn4pon4hR+zbTANW1IEwFt6iu4mvqR9N5C1O2SDEmzjULPxmgP31MeASC097ATQ/yIz+2wdGVe+bk6fmQ07mw7DZuwUSJuIt//okcKFntS8UexYog9s4LvWc3nV3ekXwLdfZW5+IEJlEhIjWEiUQv88q/kKZEfKAMH3AAs2yeRXzjN9owBLFg2kYFJCfKmIQvhfG2O9OyBK6RQtk5Rt8GaHpy4gULQPIKk5R00+LmEnEafGzrniJRUVN00HDLSXohpmdT9GutUCrov5V53POv8z5nb3+AH99zUDHLvHxXAm44xquGJ23XK1hISPe+qs8SejcSuEbICKhr3fAwn3JI3/obYiVa38RW3S22JtJ0s/+RmBCnrc+5/zrTZC44+bPHVdF9x1M2WeP8LNonzfO0k1nyXU0ZgRen50UGi7KcydEZdn2HQoyw9kjj6lQCt9Xon4YG36tgL7XSDOA1jQFXwOI1jLQCV0/1aJezyOyQG8/Ud9h8FVn5ucvRHJFRdX5FveVwBms/UWdcPEsjcHASJABfyGBOiHXRuXtUQcXf1xrEW9L3VFxcN4iM745ST+D5wk7Lf/XVy754DMZ8TxCytsU6aA3KkInVMWVvQ6ESElrYFar8obaQCpWJ7SzIhlJov59f+eBJmDrVFGiP299HRKI8EpwF5FmleHCkJiBPpXQ6fX+VZns9CrK4Csf9YMKoUnQEmg53raN2z4bjLOq6sywfW2nYMxVxe8E265q307PrkblbRXq5m1pHqKm8oXn2qb9PRlgf5nbiLfdsPDr24A0W+wtjfoYOPTy+Tdv49HHzszVdN3K38mwYIYe2qsVSW0YUEafytHenD8yx6ikRZmrqcoqe7T5sAhvmA+3BorgRavMuuP8uW+ahdC5RJ1skfA2aotOaDUOI32KRsio8qtqjEC9pZTrhgmItTJrPhqUFWVV5yNBzUc5PxoGC8y5NyHLeRQDuzyOya+EYXmRL29TsPk9BsyqLcGn1lzsTZd1avCVztxC2acYVQKBmKssmznxFgxNNph1OtSJaoOTn7WwplDszTMy5klCI/CcpLfxhsKa9DrzvSUGlih1qtRhAZEHxFY1GKHaFcdJct5nINWxxvVVZ920v7a0zov97Md469WQq6gmi71pIVelOfchtBnUSeoniup1Kd8XIG+sIu+WRuXtaXeP1AI7SfXVx9uj4fbXld64P4L3sUQaMt8bGZby1ht9H96SD9294/YqGypCcZDc4t5pW6e3OOFDUpA/9pd+wMM7PViGmZENAao6DoIRepOK2qI/b4nt3soN4knnUJ6TKZBPXO51rOa9hQzNWw6OPPww3pLwVWedu6+WFKw6nx8a0vbeybzlvIq33bCma6cMNigblbeeLX1czdh5e6e3dlrVTkRU+JmwtONDOq4v95k0Q/H6i/vdv+3PWw6NaCj+lGcRbcj+IomFgMUAHkT+NuVtsbcs1i6l1j/fG/FaEjS1PrwlISOwBqBpIWaIGOf7aln9/R88J0+HJ098BpjP+ngbdTERSnsla3pfLWnOl0LV+fww5KC8JW6GWy2mQMyEqdCovPWJTZK3VTFE8DXYqVgSMJso9bc+XVQZ7TKd3w7C2ygzV8KKVOR5OOK1v2Zh7KeIIpm6+1QI1I8pGOwxQJ8T5nytdxuJGSj68rYPfB80Exa3b4ZhhQV2QrWkXWQ3TBB8BgbnrddcCM/P3UyW+qJ2JNM8LDZUXToos6rzadFIeLfG53xxKN7iKloXc8u2ZoSR8e+0Pq8fHA3hbdo5lcKn2+nZaGlgFG6GUpQ9LLEQXPRBeRsVIUXpOHY+PDfq/xYD8LZI1nWYZ8Jfjgwv7B3KsizD8Taq2xTMRtStINDX20H9rS+OwZqV2Lfyracukqqz3jOKB5UWVR0ranDellYXOgJf+Qt7n006GtYah+GtRdFx/VCRPOfoLtqTP85e/FnD2HkbGSiviopgWa3ibVq5i2HU5E1tEN4yqqqlMlSL6eOgdF0HFGWFD8LbtJP2Z5f2PrJisIIPx9siMXqPeXeT807FNH6h97xnKW99F+ZL5HNLRLwt5baH521kIVFUVVVHqygqeFua84jPxFpAqQF0ehEemLdFyNZCD56BPjwdpdgpT4kIS2EZg4jsDBHaqYVk6bgK3bC2yUt8w1hCOGtF8JmMUl8LSyl2lnbsQ0g5RGXJLYaJqI+EWNu7WjMTVgsRYdSXdXuvH1DtdFhYNh12yUSf+rQcmkl5oIyL4en/Ts91+FIjS5ZEVBv7AvrMPE0NJoiEIusvQlUwAyzjwt73K3BsGbBwbyFRtwgdb4HRWW8JpYjKOGDVHQ2Y3/tags+5hXtr8d5uOzz6Znmb762SIsNL7tYDUoGOFWoY3gqCMF2It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3grCPlBvBWE/CDeCkJ+EG8FIT+It4KQH8RbQcgP4q0g5AfxVhDyg3jbUGz/5bvNr/7YDZ/hLd0XcpJATvwWhMLUId42FNc//nzumddPPfcm5exP3ln5z/+KlSaFZ198GxmIQ4XpQbxtKMDbmRMvL330ye3f3YOceeHnR7730rScHkgr3jYK4m1DAd6CqKu//wP/wtniLwKLsCP2pV/8BkyGGwSl7RKQHIHnL7yPwMW3fk3//O6vfotjKoD2PMu/OEAMcObQsaE4AkFRBCKJbvgA7KtvfEDPj2uhSTVhuhBvGwrPW5AHnOwcO0cqgj/gJwiGQPhk8hDH0AdFcQA20ldT+cTTP2OcO9+/PnaO3KM/xy8uBy2hVoTegRfiAJGAsewjQFqkiAPGKUwd4m1DAUbNfv+nnFji98mnL4BaXKwC98zx2ggWZ0E/XkvnbLy1cFyLcPLWD33Jf5wlmcFkJOTXwzRObhrE24aCFIL/BM3g7sxn0iWCihQc4xQIBm5DqAMGen+b8ha0hP+0SNBBIJzOHCniGCG40Ebp5G30BSNhihBvGwo/ToYDtMktQngMrtqNoiJQC/TmteSn8Ra+2ocbb0lFHwmBQHAYZ9EjcCVM68lNg3jbUJC39IEgElnEhSLeFgKjcBb047gXv/SxIDa4CodJ3iKcHGY4dKiPySqOEQPiwTwWzOQsGjoIREIIRCTkLZQZoV8GE6YI8bahAEPAK7+ebENfcAm8xfgWjhTDWrpK/OKYw2ajmYXjL/TBWPDcL0pDGZGc7d0cJoehCTUufTH1zbAQDU1z6Y0Cssdl83YL1x1Y5B3eos3QhKleawSlo13mhWg+ib8+hONbd343EGIkt3BeG8XJwbYPqQoskgwMBxifnzmPDuSWHcrFy8vtFq53sNQdzp1ee+vDS1dvtVVQZrv/cRgA1nWemG/mPRsQDM7fDyVGBIqJ8cLWn4uH37VcVje/QdWx3joYDl27cTdVapl8eu9LDP9K3Uj7AK+I7riZhcXAh4NzM8ERgcEUvM7Go2K923JB34Sq48ixg+qDTSMo1WuNoFFX1r62VRZhukCfgrbg4HZ06oq3rRXxtmngqhuoCxmRulPkLVjD1YTxShUZG8FbpFiTpGmJtw2EUXfEuW4f3iLQz5VSBS9eszS2SEZfouuPNMWtAXnLQMyGUYxShUhz7U/bdtxfai0zIo+SE2+bCVB39LluFW9hhzDdi5eX+XD1tRt3YZ+pGs2Dmrz7hQPafKrp5WGNJlxiw+uD8xZFff6V9/iKyfJnD1IFr/nsi29DE/rQLI3NCxTqQ5q6eNtYgLocLc898/pw1C3lLanItWve6IZXh1pqiuvB3/BJFWrOhsfCU7VUkEpNkqa1Pghv0ZdcunqLwxgrNpedo7hKNQeh7iRlox7e8r43xD+fwBATf/Np6aNPorNmqYghOtU/TrsZm8ZpZewfJyIZIk4rcmmc0al3e68HlsZpZYcave5wy1SXyngL84NZkor+MewvVrdSTZhrqtk0G14fkLdRSVCt6IRS3rJXizR5Py1NeFpSE2/56P9suBvJmF994wOGmNhzxajuzrFz/hTEHvrt/NUL0SmLczE8BTVgnNDkG3kAXw+IZIh8Wpyg3/G5HXdUGmdpPsnq0jhZdhDbLAdGiSEbMz84+vAWEUZsTE0df+GQZhPeIrBRNrw+IG+jMpONKW8xxkBd09maJpq5UWWuibe3w3vnqBaYDkNWwuP4kTBRGCiqBX/9rzkr+BwqM7wqTjtrcYKBB4qTTtXixCm7NorTX+vjRJHtEhxHcVqEPs7N8PhklBmL81J43JJsYd9xIJTyli1uw0BGjqS5BBNpwvfAho26PEg1U0nHt+OSNK31QXhrnZCNfmcrRg6lmoiwKm1/YU2SprVRD2+3w0uq0RrbdngYkBKdjcLTCy289BTPHjROfzY6ZZeUxlmVGZ+N7t4HLU0/jbMIF6ZFQIvw7eLhSFtU8JYGBjsEV0+FDbr6rDbRPNCzUBOx4W+pIXmJSjdebA+9LrUVxv2oU7ARvWOpTqTJFSxopm45kgmvxdXEW2FEoDlgM7DFmb1PUx8IVbxdD5a5EdwpnCePUx2zkK2w/gzpr2nSUN5Sz+5olSoMoWn69SHNgHjbQKAt5sKcdiZslxOfHhh9eFu32LB27JKmtT44b+uWNLujS5oKExJvGwWSlsPjoT0tMUXeTliawtuJiXjbKNjweHTSFuJtqtcaEW+bAy5EjT48NpC3A05K8xUOJ3d5i+HK8mcPHoZnMtsqKJ142xCAtLPh/u3onpbgc87wPdGdm9XNb1Lrz0ii/KN0vHFDG+6g+vDn0tVbKHlbBR0TOirbK0CYIi65PXTGhXd/9Vv2BV4QcnzuQr6Slggu1m567+xTg+HK2bAboMls7/XIHGUu7E465z6ug9kUDKXWhXthQGyHHSTj0JGBOFd//wcKjtHcT53+p81/fea/3/9hjnL/l88h/7fD5gdWKH+3fHdfOH/HHDTm3MMCMxIUci5sbWEhVkbhkAAWD7svPn6qWP5BjvI///63yH+fp7XL93M8f+H9sawZTAW8x1BHpy7kgnbwlktQpWgnbzHIF28PM9rBW/lboeXY7j3CTYH1ou+G9WcqmJnT3/pC+fK2k7fyt4cKt8O3P/kAFt/p4ZNYMP18ZXbvq4WQV9/4wKxavBXyxkr4+OC1G3fT+38tE77bRMcr3gp549IvfnPx8jJfaPEP20R/s5PS4uw+LxVXQ4B4K+SCne/IXL2176ujLZA9zyfH1RCQO2+1LnV4IN7uInfeyt8eHoi3u8idt/K3hwfi7S7EWyEXjIu3G48ebz2D341GvhLYft5qnHx4MBbebiUbJ6U6U5f281b+9vBgdN5uxF//3sF22c5s05X283aK/rb77SP/Qtm0sjEKYLIwjtu/uxc9H4vAPk/MTgvi7S7E26EBy5458TI3T4LgwD7hkQVQb2d/8g7fO8fvq298wAd0UATuVx5fMG2Mztv1sk1VG7hzk3hbI8DbI997CVyly730i9/Y5zaIhrwSXJUNND2NAxUIG0DmuU8IlM+HbxHEFyQojbY+jIW3EP/gfgNJuy7e1gpwtXPsnNUerMFMvwhGdnxu59NnFgIrB7fp38y5LX30Cbcu4MPl0cfBToRN1dBGHLXikmdffBs6/EIPjm00i/7i1HNvIhC/bO9ir0dNW5nfkrS/uIocRiCfbscBRxBMFIIQpsj9YlBeK0gR8gAFn4du+OQKSo1f1Mb58DkSHp/tfUJlcIyLt5RmriRTxNsaQX/LbXFgoDjg3yJ8TWsufC0SghySurD1zhPznAmj2i2QzEQjkdWMgeFoGnKPxURCHJNDB/pzYYMeJI1T9PzMBgMh7DVwFoxC0n4sUIR+gRxjbHSejIGURuoMt4H0pfDBPn7mx0hOz4xjZp4K6NE2w34r7E2QNPsm6uAvOy+fn30xXt42WcTbGsH5LckzFz4SRecDwTFsl8dk43b4wCSsmTsJmY8iP82dIipOLMEHeDnqoP1o+qSQOXASj6tiRtFu75M8K+HTeCvhxU6EnyjbLg9xng/fg8XlSNEc9fnwSS4eszh+2EwOs3TMP5uACSE/7MLIeZTI+IlIzMMjM6g0i3MQiLe7EG+HBv3tpfBhWJgmjpkT/HLQ+2TvM804RTrByvnNSxvivhs+CUsab4cFIRg6jo3ATIi+Fwo4uHh5meHXw9c92br4pWdDihxs29ib2XgyfDyxdEa6GRwyNYtkXaob/Pal3kcDi/DZTh/tbPiEfDcMiXFMD8yMkbfWX/jugLs9WpyDQLzdhXg7NPz8djOMVGmg5m9NM2LLZm/aWfQmiuZvYfS0bH62k/or4b1T0oB+leGet8Rm+Eo13Sz9rU2AIzAPHJMTiBb6RY+35u1T3vo8FL3SIQRtwQ7IXP14eevf42u3gLot5+0Un7vwvC0CA8muIljYTBjZ4q8NMmmpK+HWKNd+eJWNUWHfR3ofleZQE2fpSDllTXnLFOmQoWy8RQiU0fbgCQeumN96lm6HRWNcjl+E8/PWNqBdDOteIAmSIG89UZk3lu5U2Pu2G6YDx+cuINBWyMhbFNPz1roD6lucg+DxAOfqreXPHrRbUEsQdoglvGXP6pszL2yGaVuVSxkX6ENSkH622NMNm9qaX8IBV3c40aUCA9Eki2EuWgTewrJBDxLAtwUCocn5IZWj9rodvqbN4t8OG7hwjGpZ2gxfkWaKae/cDUtQHJlzxdjGBbgQOXw2fKua5YqMZKm3dmUFgRqOmQGkdSasPCNCZIDj9iLUiXEYMfg584BAX0Dym7CP+Iczr+Qr6M3ZBCaoJbO6dvLWBpk14VK4hxGHDobtshunUSDnt0bLXb0eqnqNUpQqlwZ60JPHofthO/mYNQOjkDrAOmRat7mf49Lp4t/+Jkf56l/+HtTlMK3UYNrJ21r9LYeL9cVfhH7BFrSEIZA7b7+9+ndPHXQf1hbwtj5/C9KaJ6wP3XDvJA4VBkY7eOsXFyOU8LbQulQFuLDEGVrXbWwrqU/SIeIgeMzb5R/sUDdDAW8xTu7jex7zNjJE+tu0ErOQ1fB9oNVw85AyXNtH4Dot76By9UVStzz59IU+tuuBbppL6JR3f/Vb8PbBOy9kKl/8/MfIP0zOSrQSHkSz8nZg07zT4GUmfLcvCsxI0sxjBNFN1ksOhG64j4oeYSXcBZVMRgZpNd678o0+Ex41ST9OmZEg/1GJjrgXVDogLRzIF6tbK2tft1jOh3dZRnS83fDI4dAryUId4M2n1c1vHn6384HyFsue71aDxyDtw1Z/b37rz2P73jyp6993EaaLxcP5nCN5u9Hg15dGF5RuXLwtwlTKP6YnTBfibWtlvLwteqsgcagwDYi3k5Z0QDsWKU1ovLwVmoNp8XYjzL9qklIz3hqQt7x+7U/bzGKqkGryOFWIpNbJ4Xayo5d422L04S1NEWYJqSKDWQgNmNbeR9NkxDXO/khteH1A3kJp+bMH58M7Vvj99N6XVYQ0zedfee+1tz7so2mSO2+vf/y5vSogTBdVvIURwrDtfYOLl5dXN79J7ZzmgVMwXdOEtexrw03kLTSu3bjLm2AUHIOcaWFQX3zpzGsOQl32anVIaVpj5C1I69/UE6aLUt6yxb1Z8sXJ1DYgIO2ZF34OBdPEb6pWKqn5jUXShNYH4S1qYXbv565REnRFaa/GMkeacNH78naSsjE+3pK0WpRqDkp5C/ND4JO9z89TYACpR6GLiqwdfxHYKBteH5q3YGPKW8wH+Dya10TH1qgyj4u3t393b2bvVhLC1NGHtykbwdvI1LfCLC/SrBpdTlf2560Vm4Tk6Le0B0J9QZMDEmriqqaVeSy8XQn7sPHO7atvfCCZgJwPW7TGLbEXpbzdCFPW2bDN5SDjZPgkr4lWTtVSSce345I0rfVBeEslEJVjYPz2oSKuheapsH0hxtLQTN1yJFvJZ5TGiDT1jXHwdjVs+3ImbES69NEnkgkIN9mJW2IvSnlLG0OjL4YNOmCc0KElRGoMBHUvXl7m7iJ9VrC8NHFdyvRYHQ/DplupwhCapl8f0jKPhbeF2xs5PiFMD1W8Zbs/dM/3pgpevGYpHSJpLm9rlY1wT9iPDcYipb3Gxph4W/S8ru2NJEwdfXhbt6TmNy5J01pvCG8nKRvj423Rm+iKug3BFHk7YSnhbambao2Ml7dFoK5Gyw3B4eEtyrjL251tNa/e2kqekGyTPAzvLs4983qtz2kJUwEGPmd/8s7G3qlsKwX+dba3cVpnpfclqLNhN/pWypnwPTjbK0BoEzbDdmLcz6DdMuM+ELGzv9Rm+BIMBn7XP/68rTKuETKBPu+6nnNsDDCMQnO8Gz7q2WLxD/yU7+co9AGXlBf13rwwPYi3BwP8dufYOb0MJEwX4u0BAE87Gz4PHZ8QhMlCvB0UIC2f5bwdvpIumYyMd2GiNRBvBwXoeiTse35+76ffJPUJanvAfc8PG8TbA+B6+GSBLEmYOsTbg+F6+Jq7bgUL04V4e2AsffTJ7Pd/KuoKU4R4OwxA3Vff+CAOFYRJ4X8BYdzRTCqISvoAAAAASUVORK5CYII=)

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

```
0000000   d   a   t   a   :       H   e   l   l   o  \n  \n   d   a   t
0000020   a   :           w   o   r   l   d  \n  \n   d   a   t   a   :
0000040       ,      \n  \n   d   a   t   a   :       t   h   i   s  \n
0000060  \n   d   a   t   a   :           i   s  \n  \n   d   a   t   a
0000100   :           a  \n  \n   d   a   t   a   :           t   o   k
0000120   e   n  \n  \n
```

改用符合規格的 `EventSource` client 接同一個 server（每則間隔改成 0.2 秒），收到的 message：

```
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

```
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

```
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
