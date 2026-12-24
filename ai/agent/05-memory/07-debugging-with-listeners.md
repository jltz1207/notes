---
title: Debugging 與 Auditing（with_listeners）
aliases: [with_listeners, spy, trustcall debugging]
tags: [langgraph, agent, python, debugging, trustcall, listeners]
created: 2026-08-17
related: ["[[06-memory-types]]", "[[05-trustcall]]", "[[memory-agent]]"]
updated: 2026-10-28
---
# Debugging 與 Auditing（with_listeners）

用 LangChain 內建的 lifecycle listener 系統，看 TrustCall 在幕後到底呼叫了哪些 tool。

---
## 1. `with_listeners(on_end=spy)`

- **不會**改變 extractor 處理資料的方式。
- 只是替它裝上一個追蹤感應器。
- 用來取出 TrustCall 呼叫了哪些 tool 的資訊。

Extractor 完成操作時，LangChain 會自動觸發一個 event，裡面帶著一個詳細的執行樹 object（叫做 **`Run` object**）。

---
### 1.1 Run object 是誰傳進來的

`Run` object 是 LangChain 內部的 tracing 和 callback 系統自動建立、自動傳入的。

- 呼叫 `trustcall_extractor.invoke()` 時，LangChain 在幕後啟動一個看不見的管理者來追蹤執行。
- 因為你掛了 `.with_listeners(on_end=spy)`，那個管理者會自動收集執行細節，包成 LangChain `Run` object，直接當 argument 注入你的 spy。

---
### 1.2 Listener 流程

1. **Invoke**：`trustcall_extractor_see_all_tool_calls.invoke({"messages": ...})`
2. **Extractor 執行**：
   - LLM 產生 tool argument
   - TrustCall 處理 JSON patch
3. **產生 log**：LangChain 把執行 log 樹編譯成 `Run` object。
4. **Event**：
   - LangChain 偵測到註冊好的 `spy` listener
   - 執行 `spy(compiled run object)`

---
## 2. 裝上追蹤感應器（spy）

```python
# Inspect the tool calls made by Trustcall
class Spy:
    def __init__(self):
        self.called_tools = []

    def __call__(self, run):
        # Collect information about the tool calls made by the extractor.
        q = [run]
        while q:
            r = q.pop()
            if r.child_runs:
                q.extend(r.child_runs)
            if r.run_type == "chat_model":
                self.called_tools.append(
                    r.outputs["generations"][0][0]["message"]["kwargs"]["tool_calls"]
                )

# Initialize the spy
spy = Spy()

# Initialize the model
model = ChatOpenAI(model="gpt-4o", temperature=0)

# Create the extractor
trustcall_extractor = create_extractor(
    model,
    tools=[Memory],
    tool_choice="Memory",
    enable_inserts=True,
)

# Add the spy as a listener
trustcall_extractor_see_all_tool_calls = trustcall_extractor.with_listeners(on_end=spy)
```

---
## 3. 注意 Call ID

- 由 LLM 產生。
- 每當 model 決定要用 tool 時就會產生一個。

```python
result = trustcall_extractor.invoke({"messages": [SystemMessage(content=instruction)] + conversation})

# Messages contain the tool calls
for m in result["messages"]:
    m.pretty_print()
```

```text
============================== Ai Message ==============================
Tool Calls:
  Memory (call_NkjwwJGjrgxHzTb7KwD8lTaH)
 Call ID: call_NkjwwJGjrgxHzTb7KwD8lTaH
  Args:
    content: Lance had a nice bike ride in San Francisco this morning.
```

---
## 4. 用 listener 版本執行

所有 dict 結果都跟一般版本一樣。

```python
# Update the conversation
updated_conversation = [AIMessage(content="That's great, did you do after?"),
                         HumanMessage(content="I went to Tartine and ate a croissant."),
                         AIMessage(content="What else is on your mind?"),
                         HumanMessage(content="I was thinking about my Japan, and going back this winter!"),]

# Update the instruction
system_msg = """Update existing memories and create new ones based on the following conversation:"""

# We'll save existing memories, giving them an ID, key (tool name), and value
tool_name = "Memory"
existing_memories = [(str(i), tool_name, memory.model_dump()) for i, memory in enumerate(result["responses"])] if result["responses"] else None
existing_memories

# Invoke the extractor with our updated conversation and existing memories
result = trustcall_extractor_see_all_tool_calls.invoke({"messages": updated_conversation,
                                                         "existing": existing_memories})

# Metadata contains the tool call
for m in result["response_metadata"]:
    print(m)
```

```text
{'id': 'call_bF0w0hE4YZmGyDbuJVe1mh5H', 'json_doc_id': '0'}
{'id': 'call_fQAxxRypV914Xev6nJ9VKw3X'}
```

- 有 `'json_doc_id': '0'`：key 為 `'0'` 的 memory 被更新了。
- 沒有 `json_doc_id`：這筆 memory 是新增的。

```python
# Messages contain the tool calls
for m in result["messages"]:
    m.pretty_print()
```

```text
================================== Ai Message ==================================
Tool Calls:
  Memory (call_bF0w0hE4YZmGyDbuJVe1mh5H)
 Call ID: call_bF0w0hE4YZmGyDbuJVe1mh5H
  Args:
    content: Lance had a nice bike ride in San Francisco this morning. Afterward, he went
    to Tartine and ate a croissant. He was also thinking about his trip to Japan and going back
    this winter.

  Memory (call_fQAxxRypV914Xev6nJ9VKw3X)
 Call ID: call_fQAxxRypV914Xev6nJ9VKw3X
  Args:
    content: Lance went to Tartine and ate a croissant. He was also thinking about his trip
    to Japan and going back this winter.
```

```python
# Parsed responses
for m in result["responses"]:
    print(m)
```

```text
content='Lance had a nice bike rice in San Francisco this morning. Afterward, he went to Tartine and ate a croissant. He was also thinking about his trip to Japan and going back this winter.'
content='Lance went to Tartine and ate a croissant. He was also thinking about his trip to Japan and going back this winter.'
```

---
## 5. `spy.called_tools`

- 顯示被呼叫 tool 的細節。
- 存在 spy 的 `called_tools` 屬性裡（spy 雖然 callable，本身還是一個 object）。
- 判讀：
  - `name` 是 `PatchDoc`：要修改的既有 memory（舊）。
  - 其他 `name`：直接 append 的（新）。

```python
# Inspect the tool calls made by Trustcall
spy.called_tools
```

```json
[
  [
    {
      "name": "PatchDoc",
      "args": {
        "json_doc_id": "0",
        "planned_edits": "1. Replace the existing content with the updated memory that includes the new activities: going to Tartine for a croissant and thinking about going back to Japan this winter.",
        "patches": [
          {
            "op": "replace",
            "path": "/content",
            "value": "Lance had a nice bike ride in San Francisco this morning. Afterward, he went to Tartine and ate a croissant. He was also thinking about his trip to Japan and going back this winter."
          }
        ]
      },
      "id": "call_bF0w0hE4YZmGyDbuJVe1mh5H",
      "type": "tool_call"
    },
    {
      "name": "Memory",
      "args": {
        "content": "Lance went to Tartine and ate a croissant. He was also thinking about his trip to Japan and going back this winter."
      },
      "id": "call_fQAxxRypV914Xev6nJ9VKw3X",
      "type": "tool_call"
    }
  ]
]
```

---
## 6. 解析（Extraction）與格式化（Printing）

```python
def extract_tool_info(tool_calls, schema_name="Memory"):
    """Extract information from tool calls for both patches and new memories.

    Args:
        tool_calls: List of tool calls from the model
        schema_name: Name of the schema tool (e.g., "Memory", "ToDo", "Profile")
    """

    # Initialize list of changes
    changes = []

    for call_group in tool_calls:
        for call in call_group:
            if call['name'] == 'PatchDoc':
                changes.append({
                    'type': 'update',
                    'doc_id': call['args']['json_doc_id'],
                    'planned_edits': call['args']['planned_edits'],
                    'value': call['args']['patches'][0]['value']
                })
            elif call['name'] == schema_name:
                changes.append({
                    'type': 'new',
                    'value': call['args']
                })

    # Format results as a single string
    result_parts = []
    for change in changes:
        if change['type'] == 'update':
            result_parts.append(
                f"Document {change['doc_id']} updated:\n"
                f"Plan: {change['planned_edits']}\n"
                f"Added content: {change['value']}"
            )
        else:
            result_parts.append(
                f"New {schema_name} created:\n"
                f"Content: {change['value']}"
            )

    return "\n\n".join(result_parts)

# Inspect spy.called_tools to see exactly what happened during the extraction
schema_name = "Memory"
changes = extract_tool_info(spy.called_tools, schema_name)
print(changes)
```

```text
Document 0 updated:
Plan: 1. Replace the existing content with the updated memory that includes the new activities: going to Tartine for a croissant and thinking about going back to Japan this winter.
Added content: Lance had a nice bike ride in San Francisco this morning. Afterward, he went to Tartine and ate a croissant. He was also thinking about his trip to Japan and going back this winter.

New Memory created:
Content: {'content': 'Lance went to Tartine and ate a croissant. He was also thinking about his trip to Japan and going back this winter.'}
```
