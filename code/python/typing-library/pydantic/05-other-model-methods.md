---
title: Pydantic 其他 model method
aliases: [model_validate, model_dump_json]
tags: [python, pydantic]
created: 2026-08-03
related: ["[[04-model-dump]]", "[[code/python/typing-library/pydantic/01-overview]]"]
---

# 其他 function

## model_dump_json()

- 把 model 轉成**序列化的 JSON 字串**

```python
json_string = user.model_dump_json()
# Result: '{"id":1,"name":"Alice"}'
```

---
## model_validate()

- 把 dictionary 轉成 Pydantic object
- 依 Pydantic 的驗證邏輯檢查

```python
raw_data = {"id": 1, "name": "Alice"}
user = User.model_validate(raw_data)
```

---
## model_validate_json()

- 把原始的 JSON 字串解析成 Pydantic object

```python
raw_json = '{"id": 1, "name": "Alice"}'
user = User.model_validate_json(raw_json)
```

---
## model_copy()（複製）

- 複製整個 model instance
- 用途：想改一兩個值，但不想動到原本的 object

```python
new_user = user.model_copy(update={"name": "Bob"})
# Original 'user' is still Alice, 'new_user' is Bob.
```

---
## model_json_schema()

- 回傳一個 dictionary，代表這個 model 的 JSON Schema
- 用於產生文件，或告訴 frontend 資料結構長什麼樣子
