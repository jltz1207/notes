# Pydantic Notes — Index

> Split from a single `Pydantic.md` export into per-topic files.

- [overview.md](overview.md) — What Pydantic is, comparison to .NET validation, basic usage, three-model CRUD pattern
- [basemodel.md](basemodel.md) — `BaseModel`, why it's powerful, validation life cycle
- [field.md](field.md) — `Field`, numeric/string constraints, metadata, default values/`default_factory`, controlling serialization
- [model-dump.md](model-dump.md) — `model_dump()`, `exclude_unset`/`exclude`/`include`, nested filtering (including the `__all__` keyword)
- [other-model-methods.md](other-model-methods.md) — `model_dump_json()`, `model_validate()`, `model_validate_json()`, `model_copy()`, `model_json_schema()`
- [pydantic-library-types.md](pydantic-library-types.md) — `SecretStr`, `EmailStr`, `PositiveInt`, Union types
- [../typing/typing-library.md](../typing/typing-library.md) — `Literal`, `Annotated`, `Any`, `Optional`, `Final`
- [../typing/protocol.md](../typing/protocol.md) — `Protocol`, structural subtyping
