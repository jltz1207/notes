---
title: aiohttp
aliases: [aiohttp, ClientSession]
tags: [python, asyncio, http]
created: 2026-08-03
related: ["[[02-process-pool-and-workers]]"]
---

# aiohttp

`aiohttp` 是專門為 Python 的 `asyncio` 寫的非同步 HTTP client 和 server framework。

- `asyncio`：讓 Python 可以暫停和恢復 task 的基礎設施。
- `aiohttp`：用這套基礎設施和網路溝通的工具。

**它是 Python 內建的嗎？**

- 不是，是第三方 library（`pip install aiohttp`）。

**沒有 `asyncio` 可以執行嗎？**

- 不行，它完全依賴 `asyncio` 管理底層的 network socket 和 event 執行。

**主要用途是什麼？**

- 處理 non-blocking 的網路流量（HTTP、API、WebSocket），讓 single-thread 的 event loop 在等網路時不會卡住。
