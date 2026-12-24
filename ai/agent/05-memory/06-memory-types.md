---
title: Memory 的資料結構
aliases: [profile, collection, memory types]
tags: [langgraph, agent, python, memory, trustcall]
created: 2026-08-17
related: ["[[05-trustcall]]", "[[07-debugging-with-listeners]]"]
updated: 2026-10-28
---
# Memory 的資料結構

## 1. MemoryStore

value 的型別是 dict：

```python
store.put(ns, metadata.get("json_doc_id", str(uuid4())), memory.model_dump())  # store as dict
```

- ns= namespace
- Pydantic model 要先 `model_dump()` 轉成 dict 再存。

---
## 2. TrustCall

`result` 是一個 dict：

```python
result = trustcall_extractor.invoke({"messages": [SystemMessage(content=system_msg)]+conversation})
```

- **`messages`**：包含 tool call 的 `AIMessage` list。
- **`responses`**：解析好、符合 schema 的 tool call 結果。
  - `result["responses"]` 是 Pydantic Model，遵照你提供的 schema。
- **`response_metadata`**：更新既有 tool call 時才用得到。
  - 說明哪個 response 對應到哪個既有 object。
  - `result["response_metadata"]` 是一個 dict list：

```python
result["response_metadata"] = [
    {
        "id": "call_bF0w0hE4YZmGyDbuJVe1mh5H",
        "json_doc_id": "0"
    },
    {
        "id": "call_fQAxxRypV914Xev6nJ9VKw3X"
    }
]
```

> 有 `json_doc_id` 的是更新既有 object（`"0"`），沒有的是新建。

---
### 2.1 傳入 `existing`

```python
result = trustcall_extractor.invoke({"messages": updated_messages,
                                      "existing": existing_memories})
```

`existing_memories` 裡每一筆是這樣的 tuple：

```python
(existing_item.key, tool_name, existing_item.value)
```

- tool_name = key
- 完整用法見 [05-trustcall.md](05-trustcall.md)。
