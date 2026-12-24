# FastAPI Notes — Index

> Split from a single [API.md](API.md) export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

---
## Overview

- [overview.md](overview.md) — ASP.NET Core vs FastAPI concept mapping

---
## Setup & Project Structure

- [setup/uv-and-project-init.md](setup/uv-and-project-init.md) — `uv` package manager, project init, folder scaffolding
- [setup/package-dependencies.md](setup/package-dependencies.md) — `pyproject.toml`, `uv.lock`, NuGet/npm comparisons
- [setup/folder-structure.md](setup/folder-structure.md) — Recommended `app/` layout
- [setup/init-py.md](setup/init-py.md) — `__init__.py` as package marker and init script

---
## Configuration

- [configuration/environments.md](configuration/environments.md) — `.env` files, `pydantic-settings`, Dev vs Prod
- [configuration/pydantic-settings-deep-dive.md](configuration/pydantic-settings-deep-dive.md) — `core/config.py`, settings priority（環境變數優先於 `.env` 檔，含 Docker 實測）, `BaseSettings`

---
## Lifespan

- [lifespan/lifespan-basics.md](lifespan/lifespan-basics.md) — Startup/shutdown hooks, `yield`, nested lifespans

---
## Dependency Injection

- [dependency-injection/three-ways-to-use-objects.md](dependency-injection/three-ways-to-use-objects.md) — Import vs `Depends` vs global singletons vs static class
- [dependency-injection/di-concept-and-lifecycle.md](dependency-injection/di-concept-and-lifecycle.md) — `Depends()` pull-model vs IoC container, request-scoped graph
- [dependency-injection/simple-example.md](dependency-injection/simple-example.md) — Minimal `Depends` example
- [dependency-injection/lifetime-scoped-vs-transient.md](dependency-injection/lifetime-scoped-vs-transient.md) — `use_cache=True/False`

---
## Async & Streaming

- [async-streaming/async-and-streaming.md](async-streaming/async-and-streaming.md) — Why `async def`, `asyncio.gather()`, streaming responses

---
## Routing

- [routing/router-structure-and-tags.md](routing/router-structure-and-tags.md) — `include_router()`, API versioning, Tags & Metadata
- [routing/router-assembly-example.md](routing/router-assembly-example.md) — `api.py` assembly, endpoints, query params, status codes

---
## Database

- [database/sqlalchemy-orm-setup.md](database/sqlalchemy-orm-setup.md) — Models, `db/session.py`, `get_db()`, Pydantic enums
- [database/sqlite-notes.md](database/sqlite-notes.md) — `Base.metadata.create_all`, SQLite Viewer

---
## Server (uvicorn)

- [server/01-uvicorn-and-asgi.md](server/01-uvicorn-and-asgi.md) — What uvicorn is, server vs framework, the ASGI interface, WSGI vs ASGI, uvloop/httptools
- [server/02-running-uvicorn.md](server/02-running-uvicorn.md) — `uvicorn` / `fastapi dev|run` / `uvicorn.run()`, `--reload` vs `--workers`, proxy & shutdown options, deployment
- [server/03-process-and-event-loop-model.md](server/03-process-and-event-loop-model.md) — One event loop per worker, AnyIO thread pool (40), "bound to a different event loop" pitfalls

---
## Debugging

- [debugging/run-and-debug.md](debugging/run-and-debug.md) — VS Code `launch.json`, `main:app` pointer

---
## Auth

- [auth/jwt-dependency-approach.md](auth/jwt-dependency-approach.md) — JWT creation, `OAuth2PasswordBearer`, `get_current_user`, login route

---
## Middleware

- [middleware/middleware-basics.md](middleware/middleware-basics.md) — Middleware lifecycle, middleware vs dependencies, CORS

---
## Request Handling

- [request-handling/misc-and-request.md](request-handling/misc-and-request.md) — Dict shorthand, `Request` object, `request.base_url`/`request.client`

---
## File Handling

- [file-handling/file-upload-setup.md](file-handling/file-upload-setup.md) — Static file mounting, form-data + `File`, saving uploads
- [file-handling/uploadfile-vs-bytes.md](file-handling/uploadfile-vs-bytes.md) — `bytes` vs `UploadFile`
- [file-handling/bytes-vs-stream.md](file-handling/bytes-vs-stream.md) — In-memory vs chunked/streamed data
- [file-handling/file-form-dependencies.md](file-handling/file-form-dependencies.md) — `Form(...)`/`File(...)`, content-type routing

---
## Patterns

- [patterns/static-vs-singleton.md](patterns/static-vs-singleton.md) — Static class vs singleton
- [patterns/when-to-use-singleton.md](patterns/when-to-use-singleton.md) — When singletons help vs hurt
- [patterns/singleton-race-conditions.md](patterns/singleton-race-conditions.md) — State vs stateless, race conditions, `lru_cache` singleton, fixes
