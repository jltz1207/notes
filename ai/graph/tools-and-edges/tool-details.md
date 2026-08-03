# Details

## AIMessage

- only AIMessage includes the "tool\_calls" property

```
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

## 

## ---

## 

## Three Ways to Pass Tools

- both python class, function can be passed to .bind\_tools()   
- @tool decorator is not a must

class:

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

function:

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

@tool Decorator:

```python
from langchain_core.tools import tool

@tool
def get_weather(location: str) -> str:
    """Get the current weather for a location."""
    return "Sunny and 72°F"

model.bind_tools([get_weather])
```

#### When to use @tool?

**Using LangGraph's Pre-built `ToolNode`:** If you want to use the automatic `ToolNode([tools])` wrapper to execute your functions in your graph, it **expects** LangChain `BaseTool` objects. While a plain `def` function might work, using `@tool` guarantees it has the right internal execution methods.

**Built-in Validation Errors:** The `@tool` decorator automatically enforces parameter type checking. If an LLM tries to pass a string to an argument you typed as an `int`, a LangChain tool will throw a structured validation error back to the graph so the agent can self-correct.

**Custom Tool Names:** It allows you to override the default function name or pass extra metadata directly via configuration arguments (e.g., `@tool("custom_weather_search_name")`).

---

## Dive into “Passing Class as Tools” 

- Purpose: Get the Parsed variable, base on prompt provided  
- it works similar to **“with\_structured\_output”**

- The result is inside **messages\[“tool\_calls”\]\[0\]\[“args”\]**  
- don't have to run additional function again and return to the previous llm  
- but still have to return **ToolMessage** to the previous llm

---

## “tool\_calls” structure (inside AIMessage)

- "args" \=\> The param llm passed to the tools function  
- provide with a required type dict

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
