# Type (Data Structure)

## MemoryStore

value type: dictionary

```python
store.put(ns, metadata.get("json_doc_id", str(uuid4())), memory.model_dump())  # store as dict
```

## TrustCall

result (dict)

```python
result = trustcall_extractor.invoke({"messages": [SystemMessage(content=system_msg)]+conversation})
```

- `messages`: The list of `AIMessages` that contain the tool calls.
- `responses`: The resulting parsed tool calls that match our schema.
- `response_metadata`: Applicable if updating existing tool calls. It says which of the responses correspond to which of the existing objects.

result["responses"] (Pydantic Model) follow the schema provided

result["response_metadata"] list of dict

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

"existing"

```python
result = trustcall_extractor.invoke({"messages": updated_messages,
                                      "existing": existing_memories})
```

```python
(existing_item.key, tool_name, existing_item.value)
```
