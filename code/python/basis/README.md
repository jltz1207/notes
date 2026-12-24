# Python Basis Notes — Index

> Split from a single `Basis.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

---
## OOP Fundamentals

- [oop-fundamentals/init&call.md](oop-fundamentals/init&call.md) — `__init__`, `__call__`
- [oop-fundamentals/inherit.md](oop-fundamentals/inherit.md) — Inheritance and multiple inheritance
- [oop-fundamentals/decorators.md](oop-fundamentals/decorators.md) — `@abstractmethod`, `@classmethod`, `@staticmethod`, `@property`, `@lru_cache` & singleton

---
## Packages & Imports

- [packages-and-imports/packages-and-init.md](packages-and-imports/packages-and-init.md) — Packages, import flow, pycache, `__init__.py`, `__all__`
- [packages-and-imports/import-styles.md](packages-and-imports/import-styles.md) — Absolute vs relative imports, accessing package objects
- [syspath.md](syspath.md) — `python -m` vs running a file directly, `sys.path[0]`

---
## Environments

- [environments/project-environments.md](environments/project-environments.md) — Why every project needs its own dependency list
- [environments/uv-and-pip.md](environments/uv-and-pip.md) — `uv` vs `pip`
- [environments/venv.md](environments/venv.md) — Virtual environments, setup with `uv` and with `pip`

---
## Language Basics

- [language-basics/name-and-main.md](language-basics/name-and-main.md) — `__name__` and `"__main__"`
- [language-basics/type-hinting.md](language-basics/type-hinting.md) — Type hinting
- [language-basics/pass-by-object-reference.md](language-basics/pass-by-object-reference.md) — Mutable vs immutable argument passing
- [language-basics/collections-and-builtins.md](language-basics/collections-and-builtins.md) — List comprehensions, `in`, `getattr`/`get`, `enumerate`/`zip`, `copy()`
- [language-basics/yield.md](language-basics/yield.md) — `yield`, generators, `return` vs `yield`
- [language-basics/lambda.md](language-basics/lambda.md) — Lambda functions
- [language-basics/unpacking.md](language-basics/unpacking.md) — `*` and `**` unpacking, keyword-only arguments
- [language-basics/with-statement.md](language-basics/with-statement.md) — `with` statement
- [language-basics/exceptions.md](language-basics/exceptions.md) — `try`/`except`
- [language-basics/get-getattr.md](language-basics/get-getattr.md) — Safe access with `dict.get()` and `getattr()`
- [language-basics/none-null.md](language-basics/none-null.md) — What `None` is, and why Python has no `null`
- [language-basics/string/f-string.md](language-basics/string/f-string.md) — F-strings
- [language-basics/string/string-concatenation.md](language-basics/string/string-concatenation.md) — Implicit string literal concatenation

---
## Arguments

- [arguments/args-kwargs.md](arguments/args-kwargs.md) — `*args` and `**kwargs`
- [arguments/arguments-maker/keyword-only&positional-only.md](arguments/arguments-maker/keyword-only&positional-only.md) — Keyword-only (`*`) and positional-only (`/`) markers

---
## Enum

- [enum/str-enum.md](enum/str-enum.md) — `(str, Enum)` vs plain `Enum`

---
## OS & Config

- [os-and-config/os-module.md](os-and-config/os-module.md) — `os` module, `os.environ`, `os.getenv`
- [os-and-config/env-variables.md](os-and-config/env-variables.md) — `.env` files, `python-dotenv`
- [path/pathlib.md](path/pathlib.md) — `pathlib`: paths as objects, the `/` operator, `.resolve()`

---
## Concurrency

- [concurrency/README.md](concurrency/README.md) — Learning path and full index (asyncio, event loop, worker threads)
- [concurrency/03-asyncio-core/](concurrency/03-asyncio-core/) — asyncio overview, coroutine objects, event loop vs asyncio, `async with`
- [concurrency/04-asyncio-api/](concurrency/04-asyncio-api/) — `gather`, `Semaphore`
- [concurrency/05-event-loop-meets-threads/](concurrency/05-event-loop-meets-threads/) — `to_thread`, event loop architecture and hidden thread pools
- [concurrency/06-scaling-and-ecosystem/](concurrency/06-scaling-and-ecosystem/) — `aiohttp`

---
## Design Patterns

- [design-patterns/factory-vs-singleton.md](design-patterns/factory-vs-singleton.md) — Factory pattern vs singleton pattern
