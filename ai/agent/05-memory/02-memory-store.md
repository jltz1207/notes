---
title: MemoryStore（long-term memory）
aliases: [MemoryStore, InMemoryStore, BaseStore, long-term memory]
tags: [langgraph, agent, python, memory, store, long-term-memory]
created: 2026-08-17
related: ["[[03-postgres-store]]", "[[01-config-basics]]", "[[01-checkpointer-and-thread-id]]", "[[01-message-pruning]]"]
updated: 2026-10-30
---
# MemoryStore（long-term memory）

## 1. Namespace

把 object（例如 memory）存進 Store 時，要提供三樣東西：
- **namespace**：一個 tuple（類似目錄）
- **key**：object 的 key（類似檔名）
- **value**：object 的值（類似檔案內容）

![MemoryStore 結構圖：Store 裡有 namespace (User, Profile)，key "profile" 存 {"name":"Lance"}；另一個 namespace (User, Memories)，key "memory_1" 存 {"dinner":"pizza"}、"memory_2" 存 {"dinner":"pasta"}](images/memory-store-namespace-structure.png)

實作流程：
1. **Retrieval**（`store.search()`）：拉出相關的 memory，注入 system prompt。
2. **Conversation**：agent 可以使用那些 memory。
3. **Extraction**（`store.put()`）：memory node 分析對話紀錄，找出新的事實並存起來。

---
## 2. 最常用的 code

namespace 是一個 `(user_id, name)` tuple。

1 -  **存檔**：`store.put(namespace, key, value)`

```python
# Save Object to store
import uuid
from langgraph.store.memory import InMemoryStore
in_memory_store = InMemoryStore()

# Namespace for the memory to save
user_id = "1"
namespace_for_memory = (user_id, "memories")
# Save a memory to namespace as key and value
key = str(uuid.uuid4())
# The value needs to be a dictionary
value = {"food_preference" : "I like pizza"}
# Save the memory
in_memory_store.put(namespace_for_memory, key, value)
```

---
2 - **搜尋檔案清單**：`store.search(namespace)`

```python
# Retrieve Object from store
# Search
memories = in_memory_store.search(namespace_for_memory)
# getting list[Item] class object
memories[0].dict()
# model to dict, list of object (includes key, value)
```

```text
{'value': {'food_preference': 'I like pizza'},
 'key': 'a754b8c5-e8b7-40ec-834b-c426a9a7c7cc',
 'namespace': ['1', 'memories'],
 'created_at': '2024-11-04T22:48:16.727572+00:00',
 'updated_at': '2024-11-04T22:48:16.727574+00:00'}
```

- `search()` 回傳 `list[Item]`，所以要用 `memories[0]` 取出第一筆。

---
3 - **讀單一檔案**：`store.get(namespace, key)`

```python
# Get the memory by namespace and key
memory = in_memory_store.get(namespace_for_memory, key)
# getting Item class object
memory.dict()
```

```text
{'value': {'food_preference': 'I like pizza'},
 'key': 'a754b8c5-e8b7-40ec-834b-c426a9a7c7cc',
 'namespace': ['1', 'memories'],
 'created_at': '2024-11-04T22:48:16.727572+00:00',
 'updated_at': '2024-11-04T22:48:16.727574+00:00'}
```

- `get()` 回傳單一個 `Item`，直接 `.dict()` 就好；輸出和 `search()` 那筆相同，因為是同一個 `key`。

---
## 3. 在 node 裡用 BaseStore

node 的參數（例如 `config`、`store`）是由 graph 注入的：

- **你提供**：在 `.invoke()` 的入口給參數（`thread_id` 和 `user_id`）。
- **Graph engine 提供**：自動化的部分。
  - 把 `thread_id` 交給 checkpointer，填好你的 state。
  - 把活的 `store` 連線直接注入 node 的變數。

**`BaseStore` 是什麼**
- LangGraph 所有 store 共用的抽象介面（abstract base class），定義了 <u>Section 2</u> 的 `put`、`search`、`get`。
- `InMemoryStore`、`PostgresStore` 都是它的實作。
    - node 的 type hint 寫 `BaseStore`，之後把 `InMemoryStore` 換成 `PostgresStore`，node 的 code 不用改（`PostgresStore` 的設定見 [03-postgres-store.md](03-postgres-store.md)）。

**`store` 怎麼被注入**
1. compile 時把 store 交給 graph：`builder.compile(checkpointer=within_thread_memory, store=across_thread_memory)`。
2. LangGraph 包裝 node 時檢查 signature：參數**名字叫 `store`**，而且 type hint 是 `BaseStore`（或 `Optional[BaseStore]`、或不寫）。
3. 每次執行 node，engine 把第 1 步那個 store 當成 `store=` 傳進去。
    - 所以下面的 `call_model` 和 `write_memory` 拿到的是同一個 `across_thread_memory`。

<br/>

> **名字和 type hint 都要對**：
> - 參數名是 `store`，但 type hint 寫錯（例如 `store: dict`）：不會注入。
> - type hint 是 `BaseStore`，但 compile 時沒給 store：報錯 `Missing required config key 'store' for '<node name>'.`。
> - type hint 是 `Optional[BaseStore]`，compile 時沒給 store：收到 `None`。
>
> 查證日期：2026-10-30，引自 LangGraph 原始碼 main branch 的 `langgraph/_internal/_runnable.py`（`KWARGS_CONFIG_KEYS`），未實測。

<br/>

> `config` 參數怎麼被注入見 [01-config-basics.md](../03-runtime-config/01-config-basics.md)。

```python
from IPython.display import Image, display
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.store.base import BaseStore
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables.config import RunnableConfig

# Chatbot instruction
MODEL_SYSTEM_MESSAGE = """You are a helpful assistant with memory that provides information about the user.
If you have memory for this user, use it to personalize your responses.
Here is the memory (it may be empty): {memory}"""

# Create new memory from the chat history and any existing memory
CREATE_MEMORY_INSTRUCTION = """"You are collecting information about the user to personalize your responses.

CURRENT USER INFORMATION:
{memory}

INSTRUCTIONS:
1. Review the chat history below carefully
2. Identify new information about the user, such as:
   - Personal details (name, location)
   - Preferences (likes, dislikes)
   - Interests and hobbies
   - Past experiences
   - Goals or future plans
3. Merge any new information with existing memory
4. Format the memory as a clear, bulleted list
5. If new information conflicts with existing memory, keep the most recent version

Remember: Only include factual information directly stated by the user. Do not make assumptions or inferences.

Based on the chat history below, please update the user information:"""

def call_model(state: MessagesState, config: RunnableConfig, store: BaseStore):
    """Load memory from the store and use it to personalize the chatbot's response."""

    # Get the user ID from the config
    user_id = config["configurable"]["user_id"]
    # Retrieve memory from the store
    namespace = ("memory", user_id)
    key = "user_memory"
    existing_memory = store.get(namespace, key)
    # Extract the actual memory content if it exists and add a prefix
    if existing_memory:
        # Value is a dictionary with a memory key
        existing_memory_content = existing_memory.value.get('memory')
    else:
        existing_memory_content = "No existing memory found."

    # Format the memory in the system prompt
    system_msg = MODEL_SYSTEM_MESSAGE.format(memory=existing_memory_content)

    # Respond using memory as well as the chat history
    response = model.invoke([SystemMessage(content=system_msg)]+state["messages"])
    return {"messages": response}

def write_memory(state: MessagesState, config: RunnableConfig, store: BaseStore):
    """Reflect on the chat history and save a memory to the store."""

    # Get the user ID from the config
    user_id = config["configurable"]["user_id"]
    # Retrieve existing memory from the store
    namespace = ("memory", user_id)
    existing_memory = store.get(namespace, "user_memory")

    # Extract the memory
    if existing_memory:
        existing_memory_content = existing_memory.value.get('memory')
    else:
        existing_memory_content = "No existing memory found."
    # Format the memory in the system prompt
    system_msg = CREATE_MEMORY_INSTRUCTION.format(memory=existing_memory_content)
    new_memory = model.invoke([SystemMessage(content=system_msg)]+state['messages'])
    # Overwrite the existing memory in the store
    key = "user_memory"
    # Write value as a dictionary with a memory key
    store.put(namespace, key, {"memory": new_memory.content})

# Define the graph
builder = StateGraph(MessagesState)
builder.add_node("call_model", call_model)
builder.add_node("write_memory", write_memory)
builder.add_edge(START, "call_model")
builder.add_edge("call_model", "write_memory")
builder.add_edge("write_memory", END)

# Store for long-term (across-thread) memory
across_thread_memory = InMemoryStore()

# Checkpointer for short-term (within-thread) memory
within_thread_memory = MemorySaver()

# Compile the graph with the checkpointer fir and store
graph = builder.compile(checkpointer=within_thread_memory, store=across_thread_memory)

# View
display(Image(graph.get_graph(xray=1).draw_mermaid_png()))
```

- `write_memory` 從 `config["configurable"]["user_id"]` 取出 user ID，再用它組 namespace `("memory", user_id)`。

---
## 4. Short-term 和 long-term 一起用

- `thread_id` → short-term（同一個 thread 內）
- `user_id` → long-term（跨 thread）

> 兩個 ID 都要提供。

```python
# We supply a thread ID for short-term (within-thread) memory
# We supply a user ID for long-term (across-thread) memory
config = {"configurable": {"thread_id": "1", "user_id": "1"}}

# User input
input_messages = [HumanMessage(content="Hi, my name is Lance")]

# Run the graph
for chunk in graph.stream({"messages": input_messages}, config, stream_mode="values"):
    chunk["messages"][-1].pretty_print()
```

- short-term 的 checkpointer 見 [01-checkpointer-and-thread-id.md](../04-persistence/01-checkpointer-and-thread-id.md)。
