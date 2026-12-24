---
title: Tools
aliases: [LangGraph tools, "@tool", ToolMessage]
tags: [langgraph, agent, python, tools, tool-calling]
created: 2026-08-17
related: ["[[03-toolnode]]", "[[01-conditional-edges]]"]
updated: 2026-10-28
---
# Tools

## 1. Binding tools

`bind_tools` 把 tool 的「使用說明書」附加到 LLM 上：

- LLM 用 docstring（`""" """` 裡的文字）決定要不要呼叫這個 tool。
- 它會把 Python function 轉成 LLM 看得懂的 **JSON schema**。

```python
@tool
def get_staff_info(name: str):
    """Consult the database for staff roles and department."""
    # In your real app, this would query your Postgres/SQL Server
    return f"Staff {name} is a Senior Developer in the 'Graph-Test' team."

@tool
def calculate_timeline(tasks: list[str], hours_per_task: int):
    """Calculates total project time based on a list of tasks."""
    total = len(tasks) * hours_per_task
    return f"Total estimated time for {len(tasks)} tasks: {total} hours."

# Store them in a list
tools = [get_staff_info, calculate_timeline]

# --- 2. Bind and Initialize ---

llm = ChatOpenAI(model="gpt-4o")
# The LLM now "knows" about both functions
llm_with_tools = llm.bind_tools(tools)
```

- LLM 本身不能執行 Python code，只能「請求」呼叫 function。
  - 真正執行的是 `ToolNode` 或你自己寫的 tools node，見 [03-toolnode.md](03-toolnode.md)。

---
## 2. 三種傳 tool 的方式

Python class 和 function 都可以直接傳給 `.bind_tools()`。

- `@tool` decorator 不是必要的。

---
### 2.1 A) Class

```python
from pydantic import BaseModel, Field
from typing import Literal

# 1. Define the structural schema using a Class
class UpdateMemory(BaseModel):
    """Call this tool to flag that a long-term memory needs to be updated."""
    update_type: Literal["user", "todo", "instructions"] = Field(
        description="The type of memory that needs to be updated."
    )

# 2. Bind the class directly
model_with_tools = model.bind_tools([UpdateMemory])
```

---
### 2.2 B) Function

```python
# 1. Define the tool using a standard Python function
def calculate_delivery_fee(distance_miles: int, express: bool = False) -> float:
    """
    Calculates the shipping cost for a package based on distance.

    Args:
        distance_miles: The distance from the warehouse in miles.
        express: Set to True if the user wants rush overnight delivery.
    """
    base_fee = distance_miles * 0.5
    if express:
        base_fee += 15.00
    return base_fee

# 2. Bind the function directly
model_with_tools = model.bind_tools([calculate_delivery_fee])
```

---
### 2.3 C) @tool Decorator

```python
from langchain_core.tools import tool

@tool
def get_weather(location: str) -> str:
    """Get the current weather for a location."""
    return "Sunny and 72°F"

model.bind_tools([get_weather])
```

什麼時候該用 `@tool`：

- **用 LangGraph 預建的 `ToolNode` 時**：自動的 `ToolNode([tools])` wrapper **預期**收到 LangChain `BaseTool` object。
  - 純 `def` function 也許能用，但用 `@tool` 能保證它有正確的內部執行 method。
- **內建 validation error**：`@tool` 會自動檢查參數型別。
  - LLM 把 string 傳給你標成 `int` 的參數時，LangChain tool 會丟一個結構化的 validation error 回 graph，讓 agent 可以自我修正。
- **自訂 tool 名稱**：可以覆寫預設的 function 名稱，或透過 configuration argument 傳額外 metadata（例如 `@tool("custom_weather_search_name")`）。

---
## 3. 把 class 當 tool 傳

目的：依照提供的 prompt 取得**解析好的變數**，作用類似 `with_structured_output`。

- 結果在 `messages["tool_calls"][0]["args"]` 裡。
- 不需要再額外執行 function 然後回傳給前一個 LLM。
- 但**還是要**回傳 `ToolMessage` 給前一個 LLM（見 <u>Section 5</u>）。

---
## 4. AIMessage 與 tool_calls

### 4.1 只有 AIMessage 有 tool_calls

```text
1. HumanMessage  --> "Add 'Buy milk' to my list."
        |
        ▼
2. AIMessage     --> tool_calls=[{name: 'ToDo',...}]   <-- ONLY here!
        |
        ▼
3. ToolMessage   --> "Task successfully saved to DB."
        |
        ▼
4. AIMessage     --> "I've added 'Buy milk' for you!"
```

---
### 4.2 tool_calls 的結構

- `"args"`：LLM 傳給 tool function 的參數。
- 格式是一個有型別要求的 dict。

```json
{
  "content": "",
  "additional_kwargs": {
    "tool_calls": [
      {
        "id": "call_bF0w0hE4YZmGyDbuJVe1mh5H",
        "function": {
          "arguments": "{\"update_type\":\"todo\"}",
          "name": "UpdateMemory"
        },
        "type": "function"
      }
    ]
  },
  "response_metadata": {
    "token_usage": {
      "completion_tokens": 12,
      "prompt_tokens": 435,
      "total_tokens": 447
    },
    "model_name": "gpt-4o-2024-05-13",
    "finish_reason": "tool_calls"
  },
  "type": "ai",
  "name": null,
  "id": "run-f13d8bc6-f94b-4a57-bda8-0f53dfb3a985",
  "example": false,
  "tool_calls": [
    {
      "name": "UpdateMemory",
      "args": {"update_type": "todo"},
      "id": "call_bF0w0hE4YZmGyDbuJVe1mh5H",
      "type": "tool_call"
    }
  ],
  "invalid_tool_calls": []
}
```

---
## 5. ToolMessage

`ToolMessage` 是 backend Python code 執行完 LLM 要求的 tool 之後，回傳的**執行收據或答案**。

- 帶 `tool_calls` 的 `AIMessage` 是 LLM 在提問；`ToolMessage` 是你的本地 code 給出正式答案。
- `content` 屬性放的就是「答案」。
- 用 `ToolNode` 的話，它會自動產生 `ToolMessage`。

---
### 5.1 手動回傳的寫法

Memory Agent 的例子（傳 class 當 tool）：

- 用 `"role": "tool"` 的 dict 是 OpenAI 的格式，等同於 `ToolMessage` 寫法。

```python
tool_calls = state['messages'][-1].tool_calls
return {"messages": [{"role": "tool", "content": "updated profile", "tool_call_id": tool_calls[0]['id']}]}
```

不用 `ToolNode` 時，要自己把算出的結果放進 `content`，完整範例見 [03-toolnode.md](03-toolnode.md) <u>Section 3</u>。

---
### 5.2 ToolMessage 回到 LLM node 之後

LLM node 會**從頭到尾**再執行一次整個 node 的 code，不是只回傳 `ToolMessage`。

- 所以要確認沒有在 function 開頭重設或清空 state 變數。

為什麼它好像「知道」接下來要做什麼：
- `ToolMessage` 現在位在 `messages` array 的最尾端。
- LLM 讀到它，認出自己前一個 tool call 成功了，然後判斷下一步（例如回答 user，或呼叫另一個 tool）。

> code 是**完整**跑一遍的，只是 state *裡面*的 context 變了，讓 LLM 或 conditional routing 走了跟第一次不同的路。
