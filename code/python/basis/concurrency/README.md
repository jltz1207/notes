# Concurrency Notes — Index

> Learning path for asyncio, the event loop, and worker threads. Folders are numbered in dependency order: read 01 → 06. Progress and follow-ups are tracked in [progress.md](progress.md).

- **01–02** are prerequisites: without threads and the GIL, it's hard to explain why `to_thread` helps.
- **03 → 04** go from asyncio concepts to asyncio APIs.
- **05** is where the event loop and worker threads meet — the core goal of this path.
- **06** covers scaling and ecosystem libraries.

---
## 01 Foundations

- [01-foundations/01-concurrency-vs-parallelism.md](01-foundations/01-concurrency-vs-parallelism.md) — Concurrency vs parallelism, timelines, common misconceptions
- [01-foundations/02!-io-bound-vs-cpu-bound.md](01-foundations/02!-io-bound-vs-cpu-bound.md) — Which workloads benefit from threads, asyncio, or processes
- [01-foundations/03!-process-thread-coroutine.md](01-foundations/03!-process-thread-coroutine.md) — Process vs thread vs coroutine, preemptive vs cooperative scheduling
- [01-foundations/03a!-fastapi-multi-process-example.md](01-foundations/03a!-fastapi-multi-process-example.md) — FastAPI process model: how many processes, how requests are split over the shared listening socket
- [01-foundations/04-gil.md](01-foundations/04-gil.md) — The GIL, when it's released, why threads still speed up I/O, free-threaded build
- [01-foundations/05-os-kernel-and-io.md](01-foundations/05-os-kernel-and-io.md) — Syscalls, file descriptors, epoll (a 20-line event loop), timers, why file I/O needs threads, what the kernel does under uvicorn

---
## 02 Threading

- [02-threading/01!-thread-basics.md](02-threading/01!-thread-basics.md) — `threading.Thread`, `start`/`join`, daemon threads
- [02-threading/02!-race-condition-and-lock.md](02-threading/02!-race-condition-and-lock.md) — Race conditions, `Lock` / `RLock`, deadlock, `asyncio.Lock`
- [02-threading/02a!-fastapi-threading-race-condition.md](02-threading/02a!-fastapi-threading-race-condition.md) — When several threads enter the same function in FastAPI, lost updates, whether a lock is needed
- [02-threading/03-thread-pool-executor.md](02-threading/03-thread-pool-executor.md) — `concurrent.futures`, `ThreadPoolExecutor`, `Future`, `max_workers`

---
## 03 asyncio Core

- [03-asyncio-core/01-overview.md](03-asyncio-core/01-overview.md) — What asyncio is, coroutine / `await` / event loop / Task, asyncio vs threading vs multiprocessing
- [03-asyncio-core/02-coroutine-object.md](03-asyncio-core/02-coroutine-object.md) — Coroutine objects: created but not run until driven
- [03-asyncio-core/03-event-loop-vs-asyncio.md](03-asyncio-core/03-event-loop-vs-asyncio.md) — Event loop as the core component inside the asyncio framework
- [03-asyncio-core/04-task-and-future.md](03-asyncio-core/04-task-and-future.md) — `create_task`, Task vs coroutine, `Future`
- [03-asyncio-core/05-async-context-managers.md](03-asyncio-core/05-async-context-managers.md) — `async with`, `@asynccontextmanager`
- [03-asyncio-core/06-async-iterators-and-generators.md](03-asyncio-core/06-async-iterators-and-generators.md) — `async for`, async generators, `aclosing`, FastAPI `StreamingResponse`, LLM streaming

---
## 04 asyncio API

- [04-asyncio-api/01-gather.md](04-asyncio-api/01-gather.md) — `asyncio.gather`, concurrently ≠ in parallel, `return_exceptions`
- [04-asyncio-api/02-taskgroup.md](04-asyncio-api/02-taskgroup.md) — `asyncio.TaskGroup`, cancel-on-first-failure, `ExceptionGroup` / `except*`
- [04-asyncio-api/03-semaphore.md](04-asyncio-api/03-semaphore.md) — Limiting `gather` concurrency with `asyncio.Semaphore`
- [04-asyncio-api/04-timeout-and-cancellation.md](04-asyncio-api/04-timeout-and-cancellation.md) — `asyncio.timeout`, `wait_for`, `CancelledError`
- [04-asyncio-api/05-queue.md](04-asyncio-api/05-queue.md) — `asyncio.Queue`, producer-consumer, backpressure, `shutdown()`
- [04-asyncio-api/06-event.md](04-asyncio-api/06-event.md) — `asyncio.Event`, set / clear / wait, `wait_for(ev.wait(), timeout)`, waking a background worker

---
## 05 Event Loop Meets Threads

- [05-event-loop-meets-threads/01-to-thread.md](05-event-loop-meets-threads/01-to-thread.md) — `asyncio.to_thread`, default thread pool, GIL, cancel/thread-safety caveats
- [05-event-loop-meets-threads/02!-event-loop-architecture.md](05-event-loop-meets-threads/02!-event-loop-architecture.md) — Single event loop thread, hidden thread pools, scaling FastAPI to mass users
- [05-event-loop-meets-threads/03-calling-async-from-sync.md](05-event-loop-meets-threads/03-calling-async-from-sync.md) — `asyncio.run`, `run_coroutine_threadsafe`, "event loop is already running"

---
## 06 Scaling & Ecosystem

- [06-scaling-and-ecosystem/01-aiohttp.md](06-scaling-and-ecosystem/01-aiohttp.md) — `aiohttp`
- [06-scaling-and-ecosystem/02-process-pool-and-workers.md](06-scaling-and-ecosystem/02-process-pool-and-workers.md) — `ProcessPoolExecutor`, `uvicorn --workers`
