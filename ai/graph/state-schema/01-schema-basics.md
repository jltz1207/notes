# State

# Library (Pydantic,etc)

Three primary way to define schema

- TypedDict (standard)  
- dataclass  
- Pydantic (for robust validation)

# TypedDict (standard)

Most LangGraph tutorials use `TypedDict` from the Python `typing` module. It is essentially a dictionary that you promise the Python interpreter will always have a specific structure.

- **Pros:** Extremely lightweight, standard Python syntax, works perfectly with static type checkers (Mypy/Pyright).
- **Cons:** No runtime validation. If a node accidentally pushes a string into a list field, Python won't complain until your code crashes later.

---

# dataclass

- alternatives for schema type (TypeDict, Pydantic)  
- a class instead of a dict

## syntax

```python
from dataclasses import dataclass

@dataclass
class AgentState:
    messages: list
    user_id: str
```

```python
@dataclass
class AgentState:
    messages: Annotated[List, operator.add] = field(default_factory=list)
    generation: str = ""
```

- You access data using dot notation: state.messages.  
- You update data by returning a dictionary: return {"messages": \["new message"\]}

## typedict vs dataclass

| Feature | `TypedDict` (Dict approach) | `@dataclass` (Object approach) |
| :---- | :---- | :---- |
| **Access** | `state["messages"]` | `state.messages` |
| **Methods** | Cannot have logic/methods. | Can have helper methods inside the class. |
| **Initialization** | Just a dict: `{"a": 1}`. | Created as an object: `State(a=1)`. |
| **Validation** | Harder to validate values. | Can use `__post_init__` to validate data. |

---

# Pydantic Approach (The Validation Layer)

Using a Pydantic `BaseModel` allows you to enforce **strict data validation at runtime**. If an LLM or a buggy node attempts to pass data that doesn't match your schema, Pydantic will raise an error immediately.

- **Pros:** Automatic type casting, runtime validation, complex data structures (nested models, constraints).
- **Cons:** Slightly more overhead, more verbose to define.

```python
from pydantic import BaseModel, Field, validator
from typing import Annotated, List
from langgraph.graph.message import add_messages

# --- STEP 1: Define the Pydantic State ---
class AgentState(BaseModel):
    # We still use Annotated and add_messages for the chat history
    messages: Annotated[List, add_messages] = Field(default_factory=list)

    # We can add validation and default values
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    user_id: str = Field(..., description="The unique 8-digit employee ID")

    # Optional: Add a custom validator to prevent bad data
    @validator('user_id')
    def validate_user_id(cls, v):
        if len(v) != 8:
            raise ValueError('user_id must be exactly 8 characters')
        return v
```

```python
from langchain_core.messages import AIMessage

def researcher_node(state: AgentState):
    # ACCESSING: Using attribute syntax
    last_user_message = state.messages[-1].content
    print(f"Processing for User: {state.user_id}")

    # LOGIC:
    new_score = 0.85

    # UPDATING: You return a dictionary just like before.
    # LangGraph will automatically use these to update the Pydantic model.
    return {
        "messages": [AIMessage(content="I found the salary data.")],
        "confidence_score": new_score
    }
```

## Comparison

| Feature | `TypedDict` | `Pydantic` |
| :---- | :---- | :---- |
| **Performance** | Faster | Slightly Slower |
| **Runtime Validation** | None | Strong (Type checking + constraints) |
| **Default Values** | None (manual handling) | Built-in |
| **Typical Use Case** | Simple state, performance-critical loops | Complex agent systems, untrusted LLM outputs |

---

# Pydantic Details

## default vs default\_factory

```python
class AgentState(BaseModel):
    messages: Annotated[list, add_messages]
    user_id: str = Field(default_factory=lambda: str(uuid4()))
    email: Optional[EmailStr] = None
```

**2. `Field(...)`**

This comes from **Pydantic**. It's used to add extra metadata or behavior to a model's field. In this case, it's being used to define how the field should be initialized if no value is provided.

**3. `default_factory`**

This is the most important part.

- A `default` value (like `default="123"`) is "static"—every new user would start with "123" unless you changed it.
- A `default_factory` is "dynamic." It takes a function (a "factory") and runs that function every single time a new object is created. This ensures that no two users accidentally share the same ID.

**4. `lambda: str(uuid4())`**

This is the "factory" function itself:

- `uuid4()`: Generates a **Universally Unique Identifier**. It's a 128-bit number that is globally unique (the odds of generating the same one twice are effectively zero).
- `str(...)`: Converts that UUID object into a readable string (e.g., `"f47ac10b-58cc-4372-a567-0e02b2c3d479"`).
- `lambda:`: This wraps the logic into an anonymous function that Pydantic can call later.

- default: The value is calculated **once** when your code first starts.  
- default\_factory: calculated when object is created

## Access

- dot notation

```python
class User(BaseModel):
    id: int
    username: str

user = User(id=1, username="dev_pro")

# Accessing attributes
print(user.id)        # Output: 1
print(user.username)  # Output: dev_pro
```
