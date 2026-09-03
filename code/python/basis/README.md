# Python Basis Notes — Index

> Split from a single `Basis.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

## OOP Fundamentals

- [oop-fundamentals/special-methods.md](oop-fundamentals/special-methods.md) — `__init__`, `__call__`
- [oop-fundamentals/decorators.md](oop-fundamentals/decorators.md) — `@abstractmethod`, `@classmethod`, `@staticmethod`, `@property`, `@lru_cache` & singleton

## Packages & Imports

- [packages-and-imports/packages-and-init.md](packages-and-imports/packages-and-init.md) — Packages, import flow, pycache, `__init__.py`, `__all__`
- [packages-and-imports/import-styles.md](packages-and-imports/import-styles.md) — Absolute vs relative imports, accessing package objects

## Environments

- [environments/project-environments.md](environments/project-environments.md) — Why every project needs its own dependency list
- [environments/uv-and-pip.md](environments/uv-and-pip.md) — `uv` vs `pip`
- [environments/venv.md](environments/venv.md) — Virtual environments, setup with `uv` and with `pip`

## Language Basics

- [language-basics/name-and-main.md](language-basics/name-and-main.md) — `__name__` and `"__main__"`
- [language-basics/type-hinting.md](language-basics/type-hinting.md) — Type hinting
- [language-basics/pass-by-object-reference.md](language-basics/pass-by-object-reference.md) — Mutable vs immutable argument passing
- [language-basics/collections-and-builtins.md](language-basics/collections-and-builtins.md) — List comprehensions, `in`, `getattr`/`get`, `enumerate`/`zip`, `copy()`
- [language-basics/yield.md](language-basics/yield.md) — `yield`, generators, `return` vs `yield`
- [language-basics/lambda.md](language-basics/lambda.md) — Lambda functions
- [language-basics/unpacking.md](language-basics/unpacking.md) — `*` and `**` unpacking, keyword-only arguments
- [language-basics/with-statement.md](language-basics/with-statement.md) — `with` statement
- [language-basics/f-strings-and-exceptions.md](language-basics/f-strings-and-exceptions.md) — F-strings, `try`/`except`

## OS & Config

- [os-and-config/os-module.md](os-and-config/os-module.md) — `os` module, `os.environ`, `os.getenv`
- [os-and-config/env-variables.md](os-and-config/env-variables.md) — `.env` files, `python-dotenv`

## Concurrency

- [concurrency/async-context-managers.md](concurrency/async-context-managers.md) — `async with`, `@asynccontextmanager`
- [concurrency/event-loop-architecture.md](concurrency/event-loop-architecture.md) — Event loop, hidden thread pools, scaling FastAPI to mass users
- [concurrency/asyncio/asyncio.md](concurrency/asyncio/asyncio.md) — `asyncio`, event loop vs asyncio, `gather`, `to_thread`
- [concurrency/aiohttp.md](concurrency/aiohttp.md) — `aiohttp`

## Design Patterns

- [design-patterns/factory-vs-singleton.md](design-patterns/factory-vs-singleton.md) — Factory pattern vs singleton pattern
