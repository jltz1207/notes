---
tags: [langgraph, agent, python, memory, trustcall, json-patch]
created: 2026-08-17
updated: 2026-10-28
---
# TrustCall

TrustCall 是 LangChain 團隊開發的 library，用來解決 [03-schema-structured-output.md](03-schema-structured-output.md) <u>Section 3</u> 的問題。

- 它是 LLM 和 database（例如 LangGraph Store）之間的聰明中介。

---
## 1. 要解決的核心問題

一般 LLM 更新資料時，會試著重寫**整個** JSON object。

- **風險**：profile 有 50 個欄位時，LLM 可能幻覺出某個值、改到不該改的欄位，或因為漏了一個括號而沒通過 Pydantic validation。
- **TrustCall 的解法**：用 **JSON Patch**。
  - 不重寫整個 profile，而是找出特定的「delta」（變動），只更新那一行。

---
### 1.1 PatchDoc

- TrustCall library 在幕後使用的系統產生 tool。
- 讓 AI agent 只修改需要更新的那幾個欄位。
- 透過一個標準化的 web protocol **JSON Patch** 做到。

---
### 1.2 主要功能

**A. 精準更新（PatchDoc）**

TrustCall 不只能「建立」或「刪除」，還能**更新**。

- user 說：*「其實，把我的主色改成紅色。」*
- TrustCall 產生一個 `PatchDoc` 指令，告訴系統：*「去 Document ID #123，把 path `/design/color` 的值改成 `#FF0000`。」*

> 其餘資料保持安全、不被動到。

**B. 自我修復的 validation**

LLM 產生的 response 違反 Pydantic schema 時，TrustCall 不會讓程式 crash，而是自動：
1. **抓住** validation error。
2. **把 error 餵回**給 LLM。
3. **要求** LLM 修正自己的錯誤。

> 這讓 AI pipeline 在 production 裡穩定得多。

**C. 多文件管理**

TrustCall 很擅長「分類」資訊。處理一段對話時，可以同時：
- **建立**一筆關於 user 嗜好的新 memory。
- **更新**一筆關於他職稱的既有 memory。
- **丟掉**無關的閒聊。

---
## 2. 用 TrustCall 建立 schema

- 用 **`create_extractor`**，傳入 model 和 output schema。
  - schema 可以是 JSON、dict 或 Pydantic model。
- 它用 tool calling 產生結構化輸出。
- 在 `tool_choice` 填 schema 名稱，強制 TrustCall 產生結構化輸出。

```python
from trustcall import create_extractor

# Schema
class UserProfile(BaseModel):
    """User profile schema with typed fields"""
    user_name: str = Field(description="The user's preferred name")
    interests: List[str] = Field(description="A list of the user's interests")

# Initialize the model
model = ChatOpenAI(model="gpt-4o", temperature=0)

# Create the extractor
trustcall_extractor = create_extractor(
    model,
    tools=[UserProfile],
    tool_choice="UserProfile"
)

# Instruction
system_msg = "Extract the user profile from the following conversation"

# Invoke the extractor
result = trustcall_extractor.invoke({"messages": [SystemMessage(content=system_msg)]+conversation})
```

回傳型別：

```
messages: The list of AIMessages that contain the tool calls.
responses: The resulting parsed tool calls that match our schema.
response_metadata: Applicable if updating existing tool calls. It says which of the responses correspond to which of the existing objects.
```

- 這三個欄位的細節見 [05-memory-types.md](05-memory-types.md) <u>Section 2</u>。

輸出：

```python
for m in result["messages"]:
    m.pretty_print()

# ============================== Ai Message ==============================
Tool Calls:
  UserProfile (call_spGGUsoaUFXU7oOrUNCASzfL)
 Call ID: call_spGGUsoaUFXU7oOrUNCASzfL
  Args:
    user_name: Lance
    interests: ['biking around San Francisco']

schema = result["responses"]
schema

[UserProfile(user_name='Lance', interests=['biking around San Francisco'])]

schema[0].model_dump()

{'user_name': 'Lance', 'interests': ['biking around San Francisco']}

result["response_metadata"]

[{'id': 'call_spGGUsoaUFXU7oOrUNCASzfL'}]
```

---
### 2.1 `result["responses"]` 是什麼

```python
class UserProfile(BaseModel):
    """User profile schema with typed fields"""
    user_name: str = Field(description="The user's preferred name")
    interests: List[str] = Field(description="A list of the user's interests")
```

- 它是一個 `UserProfile` 的 list。
- list 裡的 class 就是你定義的那個，也就是你寫的 Pydantic model `UserProfile`。
- `result["responses"][0]` 是輸出 list 的第一個項目。

---
## 3. 用 TrustCall 更新 schema

- TrustCall 會提示 model 產生一個 **JSON Patch**，只更新 schema 裡相關的部分（更有效率）。
  - 比起天真地覆寫整個 schema，比較不容易出錯。
- 做法：
  - 用 **`model_dump()`** 把 Pydantic model instance serialize 成 dict，存成既有 schema。
  - 把它和 schema 名稱 `UserProfile` 一起傳給 `"existing"` argument。

```python
# Update the conversation
updated_conversation = [HumanMessage(content="Hi, I'm Lance."),
                        AIMessage(content="Nice to meet you, Lance."),
                        HumanMessage(content="I really like biking around San Francisco."),
                        AIMessage(content="San Francisco is a great city! Where do you go after biking?"),
                        HumanMessage(content="I really like to go to a bakery after biking."),]

# Update the instruction
system_msg = f"""Update the memory (JSON doc) to incorporate new information from the following conversation"""

# Invoke the extractor with the updated instruction and existing profile with the corresponding tool name (UserProfile)
result = trustcall_extractor.invoke({"messages": [SystemMessage(content=system_msg)]+updated_conversation},
                                    {"existing": {"UserProfile": schema[0].model_dump()}})
```

```python
for m in result["messages"]:
    m.pretty_print()

# ============================== Ai Message ==============================
Tool Calls:
  UserProfile (call_WeZl0ACfQStxblim0ps8LNKT)
 Call ID: call_WeZl0ACfQStxblim0ps8LNKT
  Args:
    user_name: Lance
    interests: ['biking', 'visiting bakeries']

result["response_metadata"]

[{'id': 'call_WeZl0ACfQStxblim0ps8LNKT'}]

updated_schema = result["responses"][0]
updated_schema.model_dump()

{'user_name': 'Lance', 'interests': ['biking', 'visiting bakeries']}
```

---
## 4. 把 TrustCall 接進 MemoryStore

`call_model` 的 input：
- `SystemMessage`：傳入 user profile。
- `HumanMessage`：傳入 user 的輸入（問題）。

```python
from IPython.display import Image, display
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langchain_core.runnables.config import RunnableConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.store.base import BaseStore

# Initialize the model
model = ChatOpenAI(model="gpt-4o", temperature=0)

# Schema
class UserProfile(BaseModel):
    """ Profile of a user """
    user_name: str = Field(description="The user's preferred name")
    user_location: str = Field(description="The user's location")
    interests: list = Field(description="A list of the user's interests")

# Create the extractor
trustcall_extractor = create_extractor(
    model,
    tools=[UserProfile],
    tool_choice="UserProfile", # Enforces use of the UserProfile tool
)

# Chatbot instruction
MODEL_SYSTEM_MESSAGE = """You are a helpful assistant with memory that provides information about the user.
If you have memory for this user, use it to personalize your responses.
Here is the memory (it may be empty): {memory}"""

# Extraction instruction
TRUSTCALL_INSTRUCTION = """Create or update the memory (JSON doc) to incorporate information from the following conversation:"""

def call_model(state: MessagesState, config: RunnableConfig, store: BaseStore):
    """Load memory from the store and use it to personalize the chatbot's response."""

    # Get the user ID from the config
    user_id = config["configurable"]["user_id"]

    # Retrieve memory from the store
    namespace = ("memory", user_id)
    existing_memory = store.get(namespace, "user_memory")

    # Format the memories for the system prompt
    if existing_memory and existing_memory.value:
        memory_dict = existing_memory.value
        formatted_memory = (
            f"Name: {memory_dict.get('user_name', 'Unknown')}\n"
            f"Location: {memory_dict.get('user_location', 'Unknown')}\n"
            f"Interests: {', '.join(memory_dict.get('interests', []))}"
        )
    else:
        formatted_memory = None

    # Format the memory in the system prompt
    system_msg = MODEL_SYSTEM_MESSAGE.format(memory=formatted_memory)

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

    # Get the profile as the value from the list, and convert it to a JSON doc
    existing_profile = {"UserProfile": existing_memory.value} if existing_memory else None

    # Invoke the extractor
    result = trustcall_extractor.invoke({"messages": [SystemMessage(content=TRUSTCALL_INSTRUCTION)]+state["messages"], "existing": existing_profile})

    # Get the updated profile as a dict
    updated_profile = result["responses"][0].model_dump()

    # Save the updated profile
    key = "user_memory"
    store.put(namespace, key, updated_profile)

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

# We supply a thread ID for short-term (within-thread) memory
# We supply a user ID for long-term (across-thread) memory
config = {"configurable": {"thread_id": "1", "user_id": "1"}}

# User input
input_messages = [HumanMessage(content="Hi, my name is Lance")]

# Run the graph
for chunk in graph.stream({"messages": input_messages}, config, stream_mode="values"):
    chunk["messages"][-1].pretty_print()

# Namespace for the memory to save
user_id = "1"
namespace = ("memory", user_id)
existing_memory = across_thread_memory.get(namespace, "user_memory")
existing_memory.dict()
```

---
## 5. Collection Schema（處理 append item）

前面的 profile 是單一文件；collection 則像「資料夾裡有很多檔案」。

- 用 collection schema 存關於 user 互動的 memory。
- 每筆 memory 只有一個 `content` 欄位。

---
### 5.1 `"existing"` 的格式要求

TrustCall 要求一個 3 元素 tuple 的 list，結構必須完全是這樣：

```python
(existing_item.key, tool_name, existing_item.value)
```

每一格都是 TrustCall 做事所必需的：
- **`existing_item.key`（ID）**：database 文件的唯一識別碼（例如 UUID string）。
  - LLM 決定要編輯這筆 memory 時，TrustCall 用這個 key 產生只針對*那個*檔案的 JSON patch。
- **`tool_name`（Schema 對應）**：告訴 TrustCall *哪一個* Pydantic schema model 管這筆資料。
  - extractor 用了好幾個不同 tool（例如 `Memory` tool、`Preference` tool、`To-Do` tool）時，這個 string 確保 TrustCall 用正確的藍圖驗證 value dict。
- **`existing_item.value`（資料 payload）**：代表 memory 本身的原始 JSON / dict 資料（例如 `{"content": "Lance loves biking in SF"}`）。
  - 它會被當成「目前 state」餵回 LLM，讓 model 知道自己在修改什麼資訊。

---
### 5.2 定義 collection schema，存進 store

```python
from pydantic import BaseModel, Field

class Memory(BaseModel):
    content: str = Field(description="The main content of the memory. For example: User expressed interest in learning about French.")

class MemoryCollection(BaseModel):
    memories: list[Memory] = Field(description="A list of memories about the user.")

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

# Initialize the model
model = ChatOpenAI(model="gpt-4o", temperature=0)

# Bind schema to model
model_with_structure = model.with_structured_output(MemoryCollection)

# Invoke the model to produce structured output that matches the schema
memory_collection = model_with_structure.invoke([HumanMessage("My name is Lance. I like to bike.")])
memory_collection.memories
```

存進 store：
- 把 Pydantic model 轉成 Python dict。
- 把 dict 存進 store，每個 uuid key 對應一筆 memory。

```python
import uuid
from langgraph.store.memory import InMemoryStore

# Initialize the in-memory store
in_memory_store = InMemoryStore()

# Namespace for the memory to save
user_id = "1"
namespace_for_memory = (user_id, "memories")

# Save a memory in dict to namespace as key and value
key = str(uuid.uuid4())
value = memory_collection.memories[0].model_dump()
in_memory_store.put(namespace_for_memory, key, value)

key = str(uuid.uuid4())
value = memory_collection.memories[1].model_dump()
in_memory_store.put(namespace_for_memory, key, value)
```

```python
# Search from store
for m in in_memory_store.search(namespace_for_memory):
    print(m.dict())
```

---
## 6. 更新 Collection Schema

`enable_inserts` 決定能不能新增項目：
- **`enable_inserts=True`**（預設）：允許在既有 list 上 append 新項目；`existing` 是空的時候，會傳入新項目。
- **`enable_inserts=False`**：`existing` 是空的時候只會傳 `None`；只做更新，不 append 任何東西。
  - 用途：不想加入無關資料（例如食物）時關掉，例如只想維護固定的設定項：

```json
[
  {"id": "primary_color", "value": "#0000FF"},
  {"id": "font_family", "value": "Inter"}
]
```

---
### 6.1 初始化 `existing_memories`

```python
from trustcall import create_extractor

class Memory(BaseModel):
    content: str = Field(description="The main content of the memory. For example: User expressed interest in learning about French.")

# Create the extractor
trustcall_extractor = create_extractor(
    model,
    tools=[Memory],
    tool_choice="Memory",
    enable_inserts=True,
)

from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

# Instruction
instruction = """Extract memories from the following conversation:"""

# Conversation
conversation = [HumanMessage(content="Hi, I'm Lance."),
                AIMessage(content="Nice to meet you, Lance."),
                HumanMessage(content="This morning I had a nice bike ride in San Francisco.")]

# Invoke the extractor
result = trustcall_extractor.invoke({"messages": [SystemMessage(content=instruction)] + conversation})

# We'll save existing memories, giving them an ID, key (tool name), and value
tool_name = "Memory"
existing_memories = [(str(i), tool_name, memory.model_dump()) for i, memory in enumerate(result["responses"])] if result["responses"] else None
existing_memories
```

```python
[('0',
  'Memory',
  {'content': 'Lance had a nice bike ride in San Francisco this morning.'})]
```

輸出：

```python
# Messages contain the tool calls
for m in result["messages"]:
    m.pretty_print()

# ============================== Ai Message ==============================
Tool Calls:
  Memory (call_Pj4kctFlpg9TgcMBfMH33N30)
 Call ID: call_Pj4kctFlpg9TgcMBfMH33N30
  Args:
    content: Lance had a nice bike ride in San Francisco this morning.

# Responses contain the memories that adhere to the schema
for m in result["responses"]:
    print(m)

content='Lance had a nice bike ride in San Francisco this morning.'

# Metadata contains the tool call
for m in result["response_metadata"]:
    print(m)

{'id': 'call_Pj4kctFlpg9TgcMBfMH33N30'}
```

---
### 6.2 更新 `existing_memories`（append 新 memory）

```python
# Update the conversation
updated_conversation = [AIMessage(content="That's great, did you do after?"),
                        HumanMessage(content="I went to Tartine and ate a croissant."),
                        AIMessage(content="What else is on your mind?"),
                        HumanMessage(content="I was thinking about my Japan, and going back this winter!"),]

# Update the instruction
system_msg = """Update existing memories and create new ones based on the following conversation:"""

# Invoke the extractor with our updated conversation and existing memories
result = trustcall_extractor.invoke({"messages": updated_conversation,
                                     "existing": existing_memories})
```

輸出：

```python
# Messages from the model indicate two tool calls were made
for m in result["messages"]:
    m.pretty_print()

# ================================== Ai Message ==================================
Tool Calls:
  Memory (call_vxks0YH1hwUxkghv4f5zdkTr)
 Call ID: call_vxks0YH1hwUxkghv4f5zdkTr
  Args:
    content: Lance had a nice bike ride in San Francisco this morning. He went to Tartine and ate a croissant. He was thinking about his trip to Japan and going back this winter!
  Memory (call_Y4S3poQgFmDfPy2ExPaMRk8g)
 Call ID: call_Y4S3poQgFmDfPy2ExPaMRk8g
  Args:
    content: Lance went to Tartine and ate a croissant. He was thinking about his trip to Japan and going back this winter!

# Responses contain the memories that adhere to the schema
for m in result["responses"]:
    print(m)

content='Lance had a nice bike ride in San Francisco this morning. He went to Tartine and ate a croissant. He was thinking about his trip to Japan and going back this winter!'
content='Lance went to Tartine and ate a croissant. He was thinking about his trip to Japan and going back this winter!'

# Metadata contains the tool call
for m in result["response_metadata"]:
    print(m)

{'id': 'call_vxks0YH1hwUxkghv4f5zdkTr', 'json_doc_id': '0'}
{'id': 'call_Y4S3poQgFmDfPy2ExPaMRk8g'}
```

- 第一個 tool call 帶 `json_doc_id: '0'`，代表它更新了 collection 裡的第一筆 memory。
- 第二個沒有 `json_doc_id`，代表它是新增的。

---
## 7. 完整的 Chatbot

`write_memory` 做兩件事：
1. 初始化 `existing_memories`。
2. 把新的 memory 存進 store。

存檔的關鍵段落：有 `json_doc_id` 就覆寫那筆，沒有就用新的 uuid 新增。

```python
# Save the memories from Trustcall to the store
for r, rmeta in zip(result["responses"], result["response_metadata"]):
    store.put(namespace,
              rmeta.get("json_doc_id", str(uuid.uuid4())),
              r.model_dump(mode="json"),
        )
```

完整 code：

```python
from IPython.display import Image, display

import uuid

from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.store.memory import InMemoryStore
from langchain_core.messages import merge_message_runs
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables.config import RunnableConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.store.base import BaseStore

# Initialize the model
model = ChatOpenAI(model="gpt-4o", temperature=0)

# Memory schema
class Memory(BaseModel):
    content: str = Field(description="The main content of the memory. For example: User expressed interest in learning about French.")

# Create the Trustcall extractor
trustcall_extractor = create_extractor(
    model,
    tools=[Memory],
    tool_choice="Memory",
    # This allows the extractor to insert new memories
    enable_inserts=True,
)

# Chatbot instruction
MODEL_SYSTEM_MESSAGE = """You are a helpful chatbot. You are designed to be a companion to a user.

You have a long term memory which keeps track of information you learn about the user over time.

Current Memory (may include updated memories from this conversation):

{memory}"""

# Trustcall instruction
TRUSTCALL_INSTRUCTION = """Reflect on following interaction.

Use the provided tools to retain any necessary memories about the user.

Use parallel tool calling to handle updates and insertions simultaneously:"""

def call_model(state: MessagesState, config: RunnableConfig, store: BaseStore):
    """Load memories from the store and use them to personalize the chatbot's response."""

    # Get the user ID from the config
    user_id = config["configurable"]["user_id"]

    # Retrieve memory from the store
    namespace = ("memories", user_id)
    memories = store.search(namespace)

    # Format the memories for the system prompt
    info = "\n".join(f"- {mem.value['content']}" for mem in memories)
    system_msg = MODEL_SYSTEM_MESSAGE.format(memory=info)

    # Respond using memory as well as the chat history
    response = model.invoke([SystemMessage(content=system_msg)]+state["messages"])
    return {"messages": response}

def write_memory(state: MessagesState, config: RunnableConfig, store: BaseStore):
    """Reflect on the chat history and update the memory collection."""

    # Get the user ID from the config
    user_id = config["configurable"]["user_id"]

    # Define the namespace for the memories
    namespace = ("memories", user_id)

    # Retrieve the most recent memories for context
    existing_items = store.search(namespace)

    # Format the existing memories for the Trustcall extractor
    tool_name = "Memory"
    existing_memories = ([(existing_item.key, tool_name, existing_item.value)
                          for existing_item in existing_items]
                          if existing_items
                          else None
                        )

    # Merge the chat history and the instruction
    updated_messages=list(merge_message_runs(messages=[SystemMessage(content=TRUSTCALL_INSTRUCTION)] + state["messages"]))

    # Invoke the extractor
    result = trustcall_extractor.invoke({"messages": updated_messages,
                                         "existing": existing_memories})

    # Save the memories from Trustcall to the store
    for r, rmeta in zip(result["responses"], result["response_metadata"]):
        store.put(namespace,
                  rmeta.get("json_doc_id", str(uuid.uuid4())),
                  r.model_dump(mode="json"),
            )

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

- 想看 TrustCall 在幕後呼叫了哪些 tool，見 [06-debugging-with-listeners.md](06-debugging-with-listeners.md)。
