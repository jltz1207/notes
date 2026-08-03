# streaming http response

## 

| standard http request/response ![][image37] |
| :---- |

## 

## ---

# Streaming Response

HTTP Streaming turns this atomic process into an **ongoing conversation**. Instead of waiting for the full payload, the server starts sending data immediately as it is generated or read.

![][image38]

- the connection is kept open. The server enters a loop of fetching a small chunk of data, preparing it, and writing it straight to the socket. The client decodes each chunk in real-time. 

| How the Client Knows Not to Close the Connection Normally, a browser or API client reads data until it has received the exact number of bytes specified in `Content-Length`. Once it hits that limit, it stops reading. With a streaming response, the server omits the `Content-Length` header entirely. Instead, it signals to the client that the body is an open-ended stream using one of two primary header strategies  |
| :---- |

---

# Header Strategy (used to signal the client)

## 1\. Raw Binary/Text Streams (`Transfer-Encoding: chunked`)

This is the native, lower-level mechanism of HTTP/1.1. It splits the response body into a series of dynamic "chunks".

| ![][image39] each piece of data with its hexadecimal length, followed by `\r\n`, the data, and another `\r\n`.   |
| :---- |

\- \- \- \- \- \- \-

## 2\. Server-Sent Events (`Content-Type: text/event-stream`) 

**SSE is a lightweight, standardized browser API wrapper on top of HTTP streaming. It is unidirectional (Server $\\rightarrow$ Client) and ideal for pushing real-time notifications or LLM tokens**   
**![][image40]**

**While chunked transfer encoding deals with raw bytes, SSE requires a specific text-based formatting structure:**

* **Headers: It requires `Content-Type: text/event-stream` and `Cache-Control: no-cache`.**

| ![][image41] For SSE, we don't need hexadecimal chunk sizes. Instead, we instruct the browser that we are sending an event stream, keep the connection alive, and prefix every message with data:  ending in a double newline \\r\\n\\r\\n. |
| :---- |

---

## Comparison

| Feature | Standard Response | Chunked Streaming | Server-Sent Events (SSE) |
| :---- | :---- | :---- | :---- |
| **Connection Lifespan** | Instant (Closed quickly) | Persistent (Kept open) | Persistent (Kept open) |
| Content-Length | Required | Omitted | Omitted |
| **Data Format** | Anything (JSON, HTML, etc.) | Raw binary or text | Strictly UTF-8 text (data: format) |
| **Client Handling** | Waits for full payload | Processes chunks manually | Handled easily by browser's EventSource API |
| **Primary Use Case** | REST APIs, fetching web pages | Video/Audio streaming, file downloads | Real-time dashboards, LLM outputs |
| **Chatbots Usecase** |  | **Simple Chatbots**: You only need to push raw LLM tokens to the screen.  | **Complex Agent UIs**: You need structured, multi-channel streams (e.g., token chunks, tool starts, errors, or custom logs).  |

---

## How does these handle json?

The real issue isn't whether the format *can* support JSON, but how the client knows where one JSON object ends and the next one begins when data is chunked over a network. 

### Raw Stream

Over a raw stream, the network card doesn't care about your JSON syntax. It just flushes bytes. On a fast connection, or if the server sends them rapidly, the chunks will get concatenated together in transit. Your frontend client receives a single, combined buffer:   
![][image42]

### Server-Sent Events (SSE)

It is a lightweight protocol built on top of raw text streams specifically to solve this framing problem. It introduces a strict, line-based format that acts as an envelope.

By protocol rules, every event payload is prefixed with `data:` and terminated by a double newline (`\n\n`).

**![][image43]**

---

## Required MIME Type of each

### 1\. Raw Text/ Binary Sreams

When you are streaming unformatted, sequential text chunks (such as basic LLM output from `astream()`), you use standard text types. 

| Format | Media Type (Content-Type) | Purpose |
| :---- | :---- | :---- |
| **Raw Text** | text/plain | The absolute default. Tells the client to expect a continuous, unformatted stream of standard text. |
| **Raw HTML** | text/html | Tells the client to expect a stream of HTML markup (e.g., rendering a document preview live). |
| **Raw Binary (Octet-Stream)** | application/octet-stream | Used when streaming arbitrary raw binary files (such as a PDF, image generation byte array, or zipped file). |

### 2\. Server-Sent Events (SSE) 

SSE has a **strict, official IANA-registered media type**. If you do not use this exact type, the browser's native `EventSource` API will immediately fail and refuse to parse the stream. 

| Format | Media Type (Content-Type) | Essential Support Headers |
| :---- | :---- | :---- |
| **Server-Sent Events** | text/event-stream | Cache-Control: no-cache  Connection: keep-alive |

[image37]: ../images/image37.png
[image38]: ../images/image38.png
[image39]: ../images/image39.png
[image40]: ../images/image40.png
[image41]: ../images/image41.png
[image42]: ../images/image42.png
[image43]: ../images/image43.png
