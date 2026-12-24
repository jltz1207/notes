---
title: State Schema
aliases: [LangGraph State, TypedDict state, Pydantic state, state schema]
tags: [langgraph, agent, python, state, pydantic]
created: 2026-08-17
related: ["[[01-node-signatures]]", "[[03-multiple-schema]]"]
updated: 2026-10-28
---
# State Schema

定義 state schema 主要有三種方式：
- `TypedDict`（標準做法）
- `dataclass`
- Pydantic（需要嚴格 validation 時）

---
## 1. TypedDict（標準做法）

大部分 LangGraph 教學都用 Python `typing` module 的 `TypedDict`。

- 本質上就是一個 dict，只是你向 Python interpreter「保證」它永遠有特定結構。
- **優點**：
  - 非常輕量，是標準 Python 語法。
  - 和 static type checker（Mypy / Pyright）完全相容。
- **缺點**：沒有 runtime validation。
  - 如果某個 node 不小心把 string 塞進 list 欄位，Python 不會抱怨，要等到後面的 code crash 才發現。

---
## 2. dataclass

`dataclass` 是 `TypedDict`、Pydantic 以外的另一種 schema 型別：用 class 而不是 dict。

---
### 2.1 語法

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

- 讀資料用 dot notation：`state.messages`。
- 更新資料還是回傳 dict：`return {"messages": ["new message"]}`。

---
### 2.2 TypedDict vs dataclass

| Feature | `TypedDict`（dict 做法） | `@dataclass`（object 做法） |
| :---- | :---- | :---- |
| **存取** | `state["messages"]` | `state.messages` |
| **Methods** | 不能有邏輯或 method | class 裡可以放 helper method |
| **初始化** | 就是 dict：`{"a": 1}` | 建成 object：`State(a=1)` |
| **Validation** | 比較難驗證值 | 可以用 `__post_init__` 驗證資料 |

---
## 3. Pydantic（validation 層）

用 Pydantic `BaseModel` 可以在 **runtime 強制做嚴格的資料驗證**。

- 如果 LLM 或有 bug 的 node 傳進不符 schema 的資料，Pydantic 會立刻 raise error。
- **優點**：自動型別轉換、runtime validation、支援複雜資料結構（nested model、constraint）。
- **缺點**：overhead 稍高，定義起來比較冗長。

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

---
### 3.1 TypedDict vs Pydantic

| Feature | `TypedDict` | `Pydantic` |
| :---- | :---- | :---- |
| **效能** | 較快 | 稍慢 |
| **Runtime validation** | 無 | 強（type checking + constraint） |
| **預設值** | 無（要自己處理） | 內建 |
| **典型用途** | 簡單 state、效能敏感的 loop | 複雜 agent 系統、不可信任的 LLM 輸出 |

---
## 4. Pydantic 細節

### 4.1 default vs default_factory

```python
class AgentState(BaseModel):
    messages: Annotated[list, add_messages]
    user_id: str = Field(default_factory=lambda: str(uuid4()))
    email: Optional[EmailStr] = None
```

逐段拆解 `user_id` 這一行：

- **`Field(...)`**：來自 Pydantic，用來替 model 的欄位加上額外 metadata 或行為。
  - 這裡用來定義「沒有給值時，欄位要怎麼初始化」。
- **`default_factory`**：這是最重要的部分。
  - `default`（例如 `default="123"`）是「靜態」的：每個新 user 都會從 `"123"` 開始，除非你改它。
  - `default_factory` 是「動態」的：它接收一個 function（factory），**每次建立新 object 都會執行一次**，確保兩個 user 不會意外共用同一個 ID。
- **`lambda: str(uuid4())`**：就是那個 factory function。
  - `uuid4()`：產生 UUID（Universally Unique Identifier），128-bit、全域唯一，產生兩次相同的機率實際上是 0。
  - `str(...)`：把 UUID object 轉成可讀字串，例如 `"f47ac10b-58cc-4372-a567-0e02b2c3d479"`。
  - `lambda:`：把邏輯包成匿名 function，讓 Pydantic 之後可以呼叫。

> `default` 在 code 第一次啟動時算**一次**；`default_factory` 在**每次建立 object 時**才算。

---
### 4.2 存取

用 dot notation：

```python
class User(BaseModel):
    id: int
    username: str

user = User(id=1, username="dev_pro")

# Accessing attributes
print(user.id)        # Output: 1
print(user.username)  # Output: dev_pro
```
