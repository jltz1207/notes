# Concurrency Notes — Progress

> 目標：系統性學完 asyncio、event loop、worker thread。
> 本檔記錄架構決策、已完成項目與待辦；note 清單與一行說明見 [README.md](README.md)。

最後更新：2026-12-20

---

## 1. 架構決策

- 資料夾依**學習順序（dependency order）**編號：01 → 06。
- 檔名統一為 `NN-name.md`（與 vault 其他地方一致），取代舊的 `0_basic.md`、`function/`。
- `to_thread` 從「API」分類移到 `05-event-loop-meets-threads/`：它是 event loop 與 worker thread 的交會點，也是本次學習重點。
- note 格式沿用既有的 asyncio notes：frontmatter（`title`／`aliases`／`tags`／`created`／`related`）→ TL;DR → 編號章節 → mermaid 圖 → Self-Test（附 `<details>` 答案）。
- 內文用繁體中文，技術術語、code、comment 用英文。

```mermaid
flowchart LR
    F["01 Foundations<br/>concurrency / GIL"] --> T["02 Threading<br/>Thread / Lock / Pool"]
    F --> C["03 asyncio Core<br/>coroutine / loop / Task"]
    C --> A["04 asyncio API<br/>gather / TaskGroup / timeout / Queue"]
    T --> M["05 Event Loop meets Threads<br/>to_thread / architecture / sync↔async"]
    A --> M
    M --> S["06 Scaling<br/>process pool / workers"]
```

---

## 2. 已完成

### 2.1 重整（2026-09-18）

- [x] 9 個既有 note 搬移並改名（`git mv`，保留歷史）
- [x] `05-async-context-managers.md` 圖片路徑改為 `../../images/`
- [x] 新增 `concurrency/README.md`（學習路徑 + index）
- [x] 更新 `code/python/basis/README.md` 的 Concurrency section，移除壞掉的 `asyncio/asyncio.md` link

---
### 2.2 既有 notes（搬移前已存在）

- [x] `03-asyncio-core/01-overview.md`
- [x] `03-asyncio-core/02-coroutine-object.md`
- [x] `03-asyncio-core/03-event-loop-vs-asyncio.md`
- [x] `03-asyncio-core/05-async-context-managers.md`
- [x] `04-asyncio-api/01-gather.md`
- [x] `04-asyncio-api/03-semaphore.md`
- [x] `05-event-loop-meets-threads/01-to-thread.md`
- [x] `05-event-loop-meets-threads/02-event-loop-architecture.md`
- [x] `06-scaling-and-ecosystem/01-aiohttp.md`

---

## 3. 新寫 notes（2026-09-18，依撰寫順序）

| # | 檔案 | 重點 | 狀態 |
|---|---|---|---|
| 1 | `01-foundations/01-concurrency-vs-parallelism.md` | 交錯推進 vs 同時執行 | ✅ |
| 2 | `01-foundations/02-io-bound-vs-cpu-bound.md` | 判斷 workload、選工具 | ✅ |
| 3 | `01-foundations/03-process-thread-coroutine.md` | preemptive vs cooperative | ✅ |
| 4 | `01-foundations/04-gil.md` | GIL、何時釋放、free-threaded build | ✅ |
| 5 | `02-threading/01-thread-basics.md` | `Thread`、`start`/`join`、daemon | ✅ |
| 6 | `02-threading/02-race-condition-and-lock.md` | race condition、`Lock`/`RLock` | ✅ |
| 7 | `02-threading/03-thread-pool-executor.md` | `ThreadPoolExecutor`、`Future` | ✅ |
| 8 | `03-asyncio-core/04-task-and-future.md` | `create_task`、Task vs coroutine | ✅ |
| 9 | `04-asyncio-api/02-taskgroup.md` | structured concurrency、`except*` | ✅ |
| 10 | `04-asyncio-api/04-timeout-and-cancellation.md` | `asyncio.timeout`、`CancelledError` | ✅ |
| 11 | `04-asyncio-api/05-queue.md` | producer-consumer、backpressure | ✅ |
| 12 | `05-event-loop-meets-threads/03-calling-async-from-sync.md` | `run_coroutine_threadsafe` | ✅ |
| 13 | `06-scaling-and-ecosystem/02-process-pool-and-workers.md` | `ProcessPoolExecutor`、uvicorn workers | ✅ |
| 14 | `01-foundations/05-os-kernel-and-io.md`（追加） | syscall、fd、epoll、kernel 在 uvicorn 底下做什麼 | ✅ |

- [x] `README.md` 的 13 個 *(todo)* 已全部改成 link。

---
### 3.1 驗證方式

所有 code demo 都在 **Python 3.14.4**（Linux、16 核心）上實際跑過，note 裡的輸出和數字都來自實測。有幾個結果和常見教材不同，已經寫進 note：

| 發現 | 寫在哪 |
|---|---|
| tight loop 的 `counter += 1`（4 threads × 100 萬次）結果仍正確，race 要靠 read-sleep-write 才能穩定重現 | `02-race-condition-and-lock.md` <u>Section 1</u> |
| CPU-bound：4 threads ≈ 1.9s、4 processes ≈ 0.75s、單一任務 ≈ 0.5s | `04-gil.md` <u>Section 3</u>、`02-process-pool-and-workers.md` <u>Section 1</u> |
| pickle lambda 在 3.14 拋出的是 `PicklingError`（舊版為 `AttributeError`） | `02-process-pool-and-workers.md` <u>Section 2</u> |
| 3.14 在 Linux 上預設的 start method 是 `forkserver` | `02-process-pool-and-workers.md` <u>Section 2</u> |
| TaskGroup 中 B 失敗後，D 在自己失敗前就被 cancel，所以 `ExceptionGroup` 只有 B | `02-taskgroup.md` <u>Section 2</u> |
| epoll 對一般檔案直接拒絕登記（`EPERM`）；`select`/`poll` 才是永遠回報可讀 | `05-os-kernel-and-io.md` <u>Section 6</u> |
| uvicorn worker 閒置時，event loop thread 停在 kernel 的 `do_epoll_wait` | `05-os-kernel-and-io.md` <u>Section 9</u> |
| async generator 提早 `break` 時，`finally` 延後到之後某個時間點才執行；用 `aclosing` 才會立即執行 | `06-async-iterators-and-generators.md` <u>Section 4</u> |
| `StreamingResponse`：async generator 跑在 `MainThread`；sync generator 經 `iterate_in_threadpool` 跑在 AnyIO worker thread；client 斷線時 generator 收到 `CancelledError` | `06-async-iterators-and-generators.md` <u>Section 6</u> |
| 一個 worker 內有兩個獨立的 thread pool（asyncio default executor／AnyIO 40），`to_thread` 不會跨 worker 借 thread（100 次中 0 次跨 pid） | `02-event-loop-architecture.md`「其實有兩個 thread pool」 |

依版本而定的說法（free-threaded build 的狀態、`get_event_loop` 的 deprecation、uvicorn / AnyIO 的預設值）沒有逐一查官方文件，之後如果依賴這些細節，要再查證。

---

### 3.2 相關：FastAPI server notes（2026-09-18）

uvicorn 相關內容放在 `code/python/fastapi/server/`（01 uvicorn 與 ASGI、02 啟動與選項、03 process 與 event loop 模型），不放進 concurrency。理由：concurrency 保持與 framework 無關；這邊只用 link 連過去。

---
### 3.3 第二輪：缺口盤點（2026-09-18）

盤點方式：23 篇 notes 逐一檢查 frontmatter／Self-Test，並用關鍵字搜尋各主題是否有被寫到。

#### 優先補（依撰寫順序）

| # | 檔案 | 重點 | 為什麼 | 狀態 |
|---|---|---|---|---|
| 15 | `03-asyncio-core/06-async-iterators-and-generators.md` | `async for`、async generator、`aclosing`、streaming | LLM streaming、`StreamingResponse`、LangGraph `astream` 的底層；原本搜尋結果為 0 | ✅ |
| 16 | `05-event-loop-meets-threads/04-debugging-blocked-loop.md` | asyncio debug mode、slow callback warning、常見錯誤訊息 | 從「不要 block」進一步到「block 了怎麼查」 | ⬜ |
| 17 | `04-asyncio-api/07-as-completed-and-wait.md` | `asyncio.as_completed`、`asyncio.wait` | `gather`、`TaskGroup` 之外的第三種組合方式 | ⬜ |
| 18 | 擴充 `06-scaling-and-ecosystem/01-aiohttp.md` → async HTTP client 專篇 | `httpx.AsyncClient` vs `aiohttp`、client 重複使用、pool 上限、timeout | 原本只有 19 行 | ⬜ |

#### 可以補

| # | 主題 | 說明 | 狀態 |
|---|---|---|---|
| 19 | AnyIO vs asyncio | FastAPI／Starlette 的底層；thread pool 40、`from_thread.run` 都來自它 | ⬜ |
| 20 | `contextvars` 與 Task | 每個 Task 複製一份 context，request ID 能運作的原因 | ⬜ |
| 21 | `asyncio.Event` / `Condition` | 只缺這兩個同步工具（`Lock`、`Semaphore` 已有）。Event 已完成：`04-asyncio-api/06-event.md`（2026-12-20）；`Condition` 未寫 | ⬜ |
| 22 | 測試 async 程式碼 | `pytest-asyncio` / AnyIO pytest plugin；也可以放在 FastAPI 那邊 | ⬜ |

不打算補：multiprocessing IPC 細節、free-threaded build 深入介紹、subinterpreters（離學習目標較遠）。

#### 格式統一（舊 notes）

| note | frontmatter | Self-Test |
|---|---|---|
| `03-asyncio-core/01-overview.md` | ❌ | ✅ |
| `03-asyncio-core/02-coroutine-object.md` | ❌ | ❌ |
| `03-asyncio-core/03-event-loop-vs-asyncio.md` | ❌ | ✅ |
| `03-asyncio-core/05-async-context-managers.md` | ❌ | ❌ |
| `05-event-loop-meets-threads/02-event-loop-architecture.md` | ❌ | ❌ |
| `06-scaling-and-ecosystem/01-aiohttp.md` | ❌ | ❌（#18 會重寫） |

- [ ] 補 frontmatter（含 `aliases`，順便解決 <u>Section 5</u> 的 wikilink 問題）與 Self-Test
- [ ] `02-event-loop-architecture.md` 第 290 行「約 40 條」統一為「上限 40」

---

## 4. 後續清理（寫完 notes 之後）

- [x] `04-asyncio-api/01-gather.md` <u>Section 2.5</u> → 加上 link 到 `01-concurrency-vs-parallelism.md`（原內容保留，未精簡）
- [x] `05-event-loop-meets-threads/01-to-thread.md` <u>Section 3.3</u> → 加上 link 到 `04-gil.md`
- [x] `03-asyncio-core/01-overview.md` <u>Section 2</u> → 加上 link 到 `03-process-thread-coroutine.md`
- [ ] （待決定）`01-gather.md` <u>Section 2.5</u> 是否真的精簡成只剩 link
- [ ] （待決定）`oop-fundamentals/decorators.md` 的 race condition demo 要不要搬到 `02-race-condition-and-lock.md`；目前只是從新 note 引用它
- [ ] 讀完一輪後，依 Self-Test 答錯的地方補強對應的 note

---

## 5. 已知問題（範圍外，未處理）

- **wikilink 解析**：這個資料夾的 note 用的是 title 形式的 wikilink（`[[asyncio.gather]]`、`[[GIL]]`），新 note 也沿用這個慣例。Obsidian 預設用**檔名**解析，所以大多數 wikilink 不會連到檔案。要修的話有兩個選擇：在 frontmatter 的 `aliases` 補上 title，或改用相對路徑的 markdown link。`02-event-loop-architecture.md`、`01-overview.md` 沒有 frontmatter，要一起處理。

- `code/python/basis/README.md` 有兩個原本就壞掉的 link：
  - `oop-fundamentals/special-methods.md`（實際檔名應為 `init&call.md`）
  - `language-basics/f-strings-and-exceptions.md`（內容應在 `exceptions.md`）
