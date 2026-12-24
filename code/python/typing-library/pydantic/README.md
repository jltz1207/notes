# Pydantic Notes — Index

> Split from a single `Pydantic.md` export into per-topic files.

- [01-overview.md](01-overview.md) — What Pydantic is, comparison to .NET validation, basic usage, three-model CRUD pattern
- [02-basemodel.md](02-basemodel.md) — `BaseModel`, why it's powerful, validation life cycle
- [03-field.md](03-field.md) — `Field`, numeric/string constraints, metadata, default values/`default_factory`, controlling serialization
- [04-model-dump.md](04-model-dump.md) — `model_dump()`, `exclude_unset`/`exclude`/`include`, nested filtering (including the `__all__` keyword)
- [05-other-model-methods.md](05-other-model-methods.md) — `model_dump_json()`, `model_validate()`, `model_validate_json()`, `model_copy()`, `model_json_schema()`
- [06-pydantic-library-types.md](06-pydantic-library-types.md) — `SecretStr`, `EmailStr`, `PositiveInt`, Union types
- [../typing/typing-library.md](../typing/typing-library.md) — `Literal`, `Annotated`, `Any`, `Optional`, `Final`
- [../typing/protocol.md](../typing/protocol.md) — `Protocol`, structural subtyping
