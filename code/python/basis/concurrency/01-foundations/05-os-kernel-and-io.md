---
title: OS Kernel and I/O
aliases: [kernel, syscall, epoll, file descriptor, selectors, I/O multiplexing]
tags: [python, concurrency, foundations, os, asyncio]
created: 2026-09-18
related: ["[[Process vs Thread vs Coroutine]]", "[[IO-bound vs CPU-bound]]", "[[Event Loop vs asyncio]]", "[[Uvicorn Process and Event Loop Model]]"]
---

# OS Kernel and I/O

> 查證日期：2026-09-18（Linux／WSL2、Python 3.14.4、uvicorn 0.53.0 + uvloop 0.22.1；下文 demo 與輸出皆實測）

---
## TL;DR
- Python 程式不能直接碰硬體。網路、檔案、計時、建立 thread，都要透過 **syscall** 請 **kernel** 代勞。
- 所有 I/O 對象（socket、檔案、pipe）在 kernel 眼中都是一個 **file descriptor（fd）**，也就是一個整數。
- **epoll**（Linux）讓一條 thread 登記上千個 fd，然後**睡在 kernel 裡**，等 kernel 通知「哪些 fd 可以讀寫了」。**asyncio 的 event loop 就是建立在這個機制上。**
- epoll **不支援一般檔案**（登記時直接回 `EPERM`），所以 async 讀檔的底層其實是 thread pool。
- kernel **只看得到 process 和 thread**，看不到 coroutine。coroutine 的切換完全發生在 user space。

---

## 1. user space 與 kernel space

```mermaid
flowchart TB
    subgraph User["User space（受限：不能直接碰硬體）"]
        APP["你的程式 / FastAPI"]
        LOOP["event loop（asyncio / uvloop）"]
        PY["Python interpreter + libc"]
    end
    subgraph Kernel["Kernel space（完整權限）"]
        NET["TCP/IP stack"]
        EP["epoll"]
        SCH["CPU scheduler"]
        VM["virtual memory"]
        FS["file system"]
    end
    HW["硬體：網卡、磁碟、CPU、RAM"]
    APP --> LOOP --> PY
    PY -->|"syscall：socket / accept / recv / send / epoll_wait / clone …"| Kernel
    Kernel --> HW
```

- 上層的程式碰不到硬體，一定要經過 syscall 請 kernel 代勞。
- Event loop 在 user space，它依賴的 `epoll` 在 kernel space。

| | user space | kernel space |
|---|---|---|
| 誰在跑 | 你的程式、Python interpreter、libc | OS kernel |
| 權限 | 受限，只能透過 syscall 請求服務 | 完整，可直接操作硬體 |
| 切換成本 | — | 每次 syscall 都要切換一次（微秒級） |

`socket.recv()`、`time.sleep()`、`threading.Thread.start()`，最後都會變成一個或多個 syscall。

---

## 2. file descriptor：kernel 給你的「號碼牌」

打開檔案、建立 socket、建立 pipe 時，kernel 會回傳一個整數 **fd**，之後都用這個號碼操作它。

```python
import socket
s = socket.socket()
print(s.fileno())   # e.g. 3 — just an index into the process's fd table
```

| fd 背後的東西 | 例子 |
|---|---|
| 一般檔案 | `open("data.txt")` |
| socket | 每一條 TCP 連線、listening socket |
| pipe | process / thread 之間的通道 |
| epoll 物件 | event loop 用來等待事件的物件本身 |
| eventfd | 用來「叫醒」event loop（例如 `call_soon_threadsafe`） |

---
### fd 有上限

```python
import resource
resource.getrlimit(resource.RLIMIT_NOFILE)   # (1048576, 1048576) on this machine
```

每條連線都占用一個 fd。上限太低（有些系統預設只有 1024）時，連線一多就會出現：

```
OSError: [Errno 24] Too many open files
```

→ 用 `ulimit -n` 查詢與調整；container 則在 runtime 設定。

---

## 3. blocking vs non-blocking socket

| 模式 | `recv()` 沒資料時 |
|---|---|
| blocking（預設） | thread **睡在 kernel 裡**，直到資料來。這段時間這條 thread 什麼都不能做 |
| non-blocking | **立刻返回**，拋出 `BlockingIOError`（EAGAIN），表示「現在沒有，晚點再來」 |

non-blocking 只解決了一半的問題：不會被卡住，但**什麼時候該再試？** 一直重試就是 busy-waiting，會浪費 CPU。

→ 答案是交給 kernel 通知：**I/O multiplexing（epoll）**。

---

## 4. epoll：event loop 的核心

### 4.1 運作方式

```mermaid
sequenceDiagram
    participant L as Event loop thread
    participant K as Kernel（epoll）
    participant N as 網卡
    L->>K: epoll_ctl：登記 socket #5、#6、#7…（要等「可讀」）
    L->>K: epoll_wait(timeout)
    Note over L: thread 睡著，不佔 CPU
    N->>K: #6 的封包到了
    K->>K: 資料放進 #6 的 receive buffer
    K-->>L: 叫醒：[#6 可讀]
    L->>K: recv(#6)（保證不會 block）
    L->>L: 處理資料，然後再 epoll_wait
```

- 等待期間 thread 睡在 `epoll_wait`，一次等很多條 socket，不佔 CPU。
- 被叫醒時資料已經在 buffer 裡，所以接下來的 `recv` 不會 block。

| 方法 | 做法 | 1 萬個連線時 |
|---|---|---|
| 每條連線一條 thread + blocking I/O | 每條 thread 各自睡在 `recv()` | 1 萬條 thread，memory 與切換成本高 |
| `select` / `poll` | 每次都把全部 fd 交給 kernel 掃一遍 | 每次 O(n) |
| **epoll**（Linux） | 事先登記，kernel 只回傳**有事的** fd | 每次只和「有事的數量」有關 |

其他平台的對應機制：macOS／BSD 是 **kqueue**，Windows 是 **IOCP**。Python 的 `selectors.DefaultSelector` 會自動選擇平台上最好的那個：

```python
import selectors
type(selectors.DefaultSelector()).__name__   # 'EpollSelector' on Linux
```

---
### 4.2 用 20 行寫一個 event loop

asyncio 的 event loop 本質上就是下面這個迴圈，再加上 coroutine、Task、timer 等包裝：

```python
import selectors, socket

sel = selectors.DefaultSelector()          # EpollSelector on Linux

def on_accept(server):
    conn, addr = server.accept()           # kernel already finished the TCP handshake
    conn.setblocking(False)
    sel.register(conn, selectors.EVENT_READ, on_read)

def on_read(conn):
    data = conn.recv(1024)                 # guaranteed not to block: kernel said it's ready
    if data:
        conn.send(b"echo: " + data)
    else:                                  # empty read = client closed
        sel.unregister(conn)
        conn.close()

server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 9000))
server.listen()
server.setblocking(False)
sel.register(server, selectors.EVENT_READ, on_accept)

while True:                                # the "event loop"
    for key, _ in sel.select(timeout=None):   # thread sleeps in the kernel here
        key.data(key.fileobj)              # call the registered callback
```

實測：3 個 client 同時連線，**單一 thread** 全部正確回應：

```
echo: hello 0
echo: hello 1
echo: hello 2
```

| 這個迷你版 | asyncio 的對應 |
|---|---|
| `sel.select()` | event loop 每一輪的等待步驟 |
| callback（`on_read`） | coroutine 在 `await` 處被 resume |
| `sel.register(conn, ...)` | `await reader.read()` 內部幫你登記 |

---

## 5. timer：用 epoll 的 timeout 實現

`await asyncio.sleep(1)` **不會**讓 thread 睡 1 秒，也不會開額外的 thread。event loop 每一輪會算出「最近一個 timer 還有多久到期」，把它當作 `select()` 的 timeout 傳給 kernel：

```python
# CPython 3.14 asyncio/base_events.py, BaseEventLoop._run_once (simplified)
timeout = None
if self._ready:
    timeout = 0                                        # work to do, don't sleep
elif self._scheduled:
    timeout = self._scheduled[0]._when - self.time()   # nearest timer
event_list = self._selector.select(timeout)            # -> epoll_wait(timeout)
```

- 有 I/O 就緒 → 提早醒來處理 I/O。
- 沒有 → 睡到 timeout，醒來處理到期的 timer（例如 resume `sleep` 結束的 coroutine）。

```python
import select, time
ep = select.epoll()
start = time.perf_counter()
ep.poll(0.3)                                  # nothing registered
print(round(time.perf_counter() - start, 2))  # 0.3 — the timeout itself is the timer
```

---

## 6. 一般檔案：epoll 幫不上忙

```python
import select, tempfile
f = tempfile.TemporaryFile()

select.epoll().register(f.fileno(), select.EPOLLIN)
# PermissionError: [Errno 1] Operation not permitted

select.select([f], [], [], 0)   # always reports "ready"
```

在 asyncio 裡也一樣：

```python
loop.add_reader(f.fileno(), callback)
# PermissionError: [Errno 1] Operation not permitted
```

| 機制 | 對一般檔案的行為 |
|---|---|
| `epoll` | 拒絕登記（`EPERM`） |
| `select` / `poll` | 永遠回報「可讀」，但真正讀的時候仍可能等磁碟 |

原因：對一般檔案來說，「就緒」沒有意義，資料一直都在，只是可能要等磁碟讀進來。這種等待沒辦法用「就緒通知」表達。

→ 所以 **async 讀檔（`aiofiles`、`anyio.Path`、`asyncio.to_thread(open(...).read)`）的底層都是 thread pool**：把 blocking 的讀檔丟給 worker thread，event loop 不被卡住。

> [!note] io_uring
> Linux 5.1+ 的 **io_uring** 是真正的非同步 I/O 介面，可以處理檔案。uvloop 底層的 libuv 在 Linux 上會用它處理部分檔案操作。下面 <u>Section 9</u> 的實測中也看得到 `io_uring` 的 fd。標準的 asyncio loop 沒有使用它。

---

## 7. TCP：在 `accept()` 之前 kernel 已經做了很多事

```mermaid
sequenceDiagram
    participant C as Client
    participant K as Server kernel
    participant A as accept queue
    participant U as uvicorn / event loop
    C->>K: SYN
    K->>C: SYN-ACK
    C->>K: ACK
    K->>A: 連線建立完成，放進 accept queue
    K-->>U: epoll：listening socket 可讀
    U->>K: accept() → 取得新連線的 fd
    C->>K: HTTP request bytes
    K-->>U: epoll：連線 fd 可讀
    U->>K: recv() → 讀到 bytes，開始解析 HTTP
```

- 三方交握由 kernel 完成，uvicorn 到 `accept()` 才第一次碰到這條連線。
- 每一步都是 kernel 先通知「可讀」，uvicorn 才去讀。

| kernel 負責 | 對應用程式的意義 |
|---|---|
| 三方交握 | `accept()` 拿到的已經是建立好的連線 |
| **accept queue**（backlog） | 已建立、還沒被 `accept()` 的連線在這裡排隊。uvicorn 預設 `--backlog 2048`，實際上限還受 `/proc/sys/net/core/somaxconn` 限制（這台是 4096）。queue 滿了新連線就會失敗或逾時 |
| receive / send buffer | `recv()` 讀的是 kernel buffer，`send()` 寫進 kernel buffer 就返回 |
| 重傳、流量控制、壅塞控制 | 應用程式完全不用處理 |
| 把連線交給哪個 process | 多個 worker 共用 listening socket 時，由 kernel 決定誰的 `accept()` 成功 |

TLS 加解密**不在** kernel，是由 user space 的 `ssl` module（或前面的 Nginx）處理。

---

## 8. kernel 管理的其他資源

### 8.1 CPU 排程：只看得到 thread

| 誰 | 排程對象 | 方式 |
|---|---|---|
| kernel | process、thread | **preemptive**：時間到就強制切換 |
| event loop | coroutine / Task | **cooperative**：只在 `await` 切換 |

kernel 不知道 coroutine 的存在。在 kernel 眼中，一個跑著 1 萬個 coroutine 的 event loop，就只是**一條 thread**。見 [03!-process-thread-coroutine.md](03!-process-thread-coroutine.md)。

---
### 8.2 memory

- 每個 process 有獨立的**虛擬 memory 空間**，這是 worker 之間不共享 cache 的根本原因。
- 同一個 process 的 thread 共享這個空間，所以需要 lock。
- memory 不足時，kernel 的 **OOM killer** 會直接終止 process（在 container 裡常見的 exit code 137）。

---
### 8.3 signal

| 事件 | signal | 結果 |
|---|---|---|
| `Ctrl+C` | `SIGINT` | Python 可以捕捉 → graceful shutdown |
| `docker stop` / `kill` | `SIGTERM` | 可以捕捉 → graceful shutdown |
| `kill -9` / OOM | `SIGKILL` | **無法捕捉**，立刻終止，`finally` 不會執行 |
| child process 結束 | `SIGCHLD` | parent 得知 worker 死掉，可以重新啟動 |

---

## 9. 實測：從 `/proc` 看一個 uvicorn worker

啟動一個 uvicorn worker，打過一次 `def` endpoint 和一次 `async def` endpoint 之後，讀取 `/proc/<pid>/fd` 和 `/proc/<pid>/task/*/wchan`（每條 thread 目前停在 kernel 的哪個函式）：

```
fds: socket ×3, eventpoll ×1, io_uring ×2, eventfd ×1, pipe ×4, file/device ×4

thread python3           state=S (sleeping)  kernel-wait=do_epoll_wait   ← event loop thread
thread iou-sqp-7813      state=S (sleeping)  kernel-wait=io_sq_thread    ← io_uring kernel thread
thread python3 ×4        state=S (sleeping)  kernel-wait=futex_do_wait   ← likely libuv's thread pool
thread AnyIO worker th…  state=S (sleeping)  kernel-wait=futex_do_wait   ← runs `def` endpoints
```

| 看到的 | 意義 |
|---|---|
| `anon_inode:[eventpoll]` | event loop 的 epoll 物件 |
| event loop thread 停在 `do_epoll_wait` | 閒置時**睡在 kernel 裡**，不是空轉 |
| `anon_inode:[eventfd]` | 其他 thread 用來叫醒 event loop 的通道（`call_soon_threadsafe`） |
| `socket` | listening socket 與連線 |
| worker thread 停在 `futex_do_wait` | 在等 lock / condition，也就是等 thread pool 派新工作 |

「4 條 `futex` thread 是 libuv 的 thread pool」是推論（libuv 預設 thread pool 大小為 4），沒有另外驗證。

這台環境沒有 `strace`。有的話可以用 `strace -f -e trace=epoll_wait,accept4,recvfrom,sendto -p <pid>`，直接看到每個 request 觸發的 syscall。

---

## 10. 全貌：各層分工

```
你的 endpoint     → 商業邏輯
FastAPI           → routing、驗證、DI
uvicorn           → HTTP 解析、建立 event loop、管理 worker
event loop        → user space 排程 coroutine；透過 epoll 等待 I/O 與 timer
─────────────────── syscall 邊界 ───────────────────
OS kernel         → TCP/IP、epoll 就緒通知、thread 排程、memory 隔離、fd、signal
```

uvicorn 的 process 與 event loop 模型見 `code/python/fastapi/server/03-process-and-event-loop-model.md`。

---

## Self-Test
1. 什麼是 file descriptor？為什麼連線太多會出現 `Too many open files`？
2. non-blocking socket 解決了什麼問題？還缺什麼？
3. 為什麼一條 thread 可以同時處理上千個連線？kernel 在其中扮演什麼角色？
4. `await asyncio.sleep(1)` 期間，event loop thread 在做什麼？
5. 為什麼 async 讀檔的底層通常是 thread pool？
6. uvicorn 呼叫 `accept()` 之前，TCP 連線處於什麼狀態？存在哪裡？
7. kernel 知道 coroutine 的存在嗎？
8. 為什麼 `kill -9` 時 lifespan 的 shutdown 不會執行？

<details>
<summary>答案</summary>

1. kernel 用來代表已開啟 I/O 對象（檔案、socket、pipe…）的整數編號。每條連線占一個 fd，數量超過 process 的上限（`ulimit -n`）就無法再開。
2. 讓 I/O 呼叫不會卡住 thread；但沒有告訴你「什麼時候該再試」，一直重試會浪費 CPU。缺的是就緒通知（epoll）。
3. thread 透過 epoll 把「盯著所有 socket」的工作交給 kernel，自己睡在 `epoll_wait`，只有在某些 socket 就緒時才被叫醒處理。
4. 如果沒有其他工作，它睡在 `epoll_wait` 裡，timeout 設成最近一個 timer 的剩餘時間。時間到或有 I/O 就緒時就被叫醒。
5. epoll 不支援一般檔案（登記會得到 `EPERM`），沒有辦法做就緒通知，只能把 blocking 的讀檔丟到 worker thread。
6. 三方交握已經完成，連線在 kernel 的 accept queue 裡排隊等待被 `accept()`。
7. 不知道；kernel 只排程 process 和 thread。coroutine 的切換由 event loop 在 user space 完成。
8. `SIGKILL` 無法被捕捉，kernel 直接終止 process，Python 沒有機會執行任何清理程式碼。

</details>
