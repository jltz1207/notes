---
title: ToolNode
aliases: [ToolNode, tools_condition]
tags: [langgraph, agent, python, tools, toolnode]
created: 2026-08-17
related: ["[[02-tools]]", "[[04-parallel-tool-calls]]"]
updated: 2026-10-28
---
# ToolNode

LLM 不能執行 Python code，只能請求呼叫 function。

- **`ToolNode`** 是 LangGraph 預建的元件：監聽這些請求，並執行真正的 Python function。
- `ToolNode` 跟一般 node 一樣運作。

```python
from langgraph.prebuilt import ToolNode

# You pass the same list of tools to the Node
tool_node = ToolNode(tools)
```

---
## 1. ToolNode 實作

```python
# 1. Define the tool function using the @tool decorator
@tool
def lookup_database_user(user_id: int) -> str:
    """Look up a user's account name by their numeric database ID."""
    database = {
        101: "Jason (Software Developer)",
        102: "Howard (Project Collaborator)"
    }
    return database.get(user_id, "User account not found.")

# Put the tool in a list
tools = [lookup_database_user]

# 2. Bind the tool schema directly to the model
model = ChatOpenAI(model="gpt-4o", temperature=0).bind_tools(tools)

# 3. Define the core Agent Node
def call_model(state: MessagesState):
    system_prompt = SystemMessage(content="You are a helpful assistant. Use tools when...")
    response = model.invoke([system_prompt] + state["messages"])
    return {"messages": [response]}

# 4. Define the Conditional Edge Router
def should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
    last_message = state["messages"][-1]
    # If the LLM output tool calls, route to the tools node
    if last_message.tool_calls:
        return "tools"
    # Otherwise, stop and respond to the user
    return END

# 5. Build the Graph Workflow
workflow = StateGraph(MessagesState)

# Define our nodes
workflow.add_node("agent", call_model)
# --- MAGIC HAPPENS HERE: We pass our list of tools directly into ToolNode ---
workflow.add_node("tools", ToolNode(tools))

# Establish connections
workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")  # Loop back to agent after executing tools

# Compile the runnable graph
app_with_toolnode = workflow.compile()

# --- RUN THE GRAPH ---
events = app_with_toolnode.stream(
    {"messages": [("user", "Can you check who user 101 is in our database?")]}
)
for event in events:
    for value in event.values():
        print(value["messages"][-1].content)
```

- `should_continue`：如果 LLM 要求 tools，就去 tools；否則 END。

---
## 2. 執行流程

![手寫流程：Agent Node（已 bind_tools，需要用 tool 時加 tool_calls）→ should_continue?（conditional edge，看 AI 的 tool_calls）→ Yes → ToolNode（執行 tools，把 ToolMessage 加到 messages）→ 回到 Agent Node（LLM 看整個 message flow，回傳新的 AI message）→ proceed](images/toolnode-flow-handwritten.png)

**① `bind_tools`**
- LLM 綁定了 tools。

**② 呼叫 LLM，回傳 `AIMessage`**

**③ Conditional Router 攔截**
- LangGraph 用一個 routing function（通常是 `tools_condition`）檢查 state 裡最新的 message。

**④ 進入 tool node**
- **Extraction**：逐一走過 `AIMessage.tool_calls` array 裡的每個 tool call object。
- **Matching**：看 `"name"` 欄位（例如 `"my_tool"`），對應到初始化 `ToolNode(tools=[...])` 時用 `@tool` 包起來的 Python function。
- **Execution**：帶入參數（`"args"`）執行 Python function。
  - 有多個 tool call 時，LangGraph 可以並行執行它們。

```json
"tool_calls": [
  {
    "name": "get_weather",
    "args": {
      "location": "Paris",
      "unit": "celsius"
    },
    "id": "call_paris_999",
    "type": "tool_call"
  },
  {
    "name": "get_weather",
    "args": {
      "location": "Tokyo",
      "unit": "celsius"
    },
    "id": "call_tokyo_888",
    "type": "tool_call"
  },
  {
    "name": "convert_currency",
    "args": {
      "amount": 150,
      "from_currency": "USD",
      "to_currency": "EUR"
    },
    "id": "call_currency_777",
    "type": "tool_call"
  }
]
```

**⑤ ToolNode 產生收據（`ToolMessage`）**
- 每個執行完的 tool，系統都會抓下它的輸出（return value），包成一個 `ToolMessage`。
- 更新 messages state 後回傳。

```json
[
  {
    "role": "user",
    "content": "What is 10 * 2 and what is 50 * 2?"
  },
  {
    "role": "assistant",
    "content": "",
    "tool_calls": [
      {
        "name": "my_tool",
        "args": { "x": 10 },
        "id": "call_abc123",
        "type": "tool_call"
      },
      {
        "name": "my_tool",
        "args": { "x": 50 },
        "id": "call_xyz789",
        "type": "tool_call"
      }
    ]
  },
  {
    "role": "tool",
    "content": "Result is 20",
    "tool_call_id": "call_abc123"
  },
  {
    "role": "tool",
    "content": "Result is 100",
    "tool_call_id": "call_xyz789"
  }
]
```

**⑥ Route 回去**

```python
# This line tells LangGraph: As soon as "tools" node updates the State,
# immediately transition the control flow back to the "chatbot" node.
workflow.add_edge("tools", "chatbot")
```

**⑦ 重新進入 chatbot node**
- `chatbot_node` 再被呼叫一次，收到的 `state["messages"]` 尾端多了剛加上的 `ToolMessage`。

```python
def chatbot_node(state: State):
    # Under the hood, state["messages"] now contains:
    # [UserMessage, AIMessage(tool_calls), ToolMessage]

    # The LLM reads the full history, pairs the ToolMessage to its previous
    # tool_call using the matching IDs, and generates the final natural language answer.
    response = model.invoke(state["messages"])

    return {"messages": [response]}
```

---
## 3. 不用 ToolNode（手動處理）

自己寫一個 tools node 取代 `ToolNode`：

- 把算出的結果放進 `ToolMessage` 的 `content`。
- **一定要**把 `tool_call_id` 對回原本的 `tool_call["id"]`。

```python
# 1. Define the tool function exactly the same way
@tool
def lookup_database_user(user_id: int) -> str:
    """Look up a user's account name by their numeric database ID."""
    database = {101: "Jason (Software Developer)", 102: "Howard (Project Collaborator)"}
    return database.get(user_id, "User account not found.")

# 2. Bind tools to the model
tools = [lookup_database_user]
model = ChatOpenAI(model="gpt-4o", temperature=0).bind_tools(tools)

# 3. Define the core Agent Node
def call_model(state: MessagesState):
    system_prompt = SystemMessage(
        content="You are a helpful assistant. Use tools when looking up user information."
    )
    response = model.invoke([system_prompt] + state["messages"])
    return {"messages": [response]}

# 4. MANUAL TOOLS NODE: This replaces ToolNode entirely
def manual_tools_node(state: MessagesState):
    """Custom node that intercepts, executes, and formats tool calls manually."""
    last_message = state["messages"][-1]
    tool_messages = []

    # Iterate over every single tool call requested by the LLM
    for tool_call in last_message.tool_calls:
        print(
            f"\n[MANUAL NODE] Executing tool: '{tool_call['name']}' with args: {tool_call['args']}"
        )

        # String match the tool name to find your physical function execution path
        if tool_call["name"] == "lookup_database_user":
            # Invoke the tool passing the unboxed dictionary arguments
            result = lookup_database_user.invoke(tool_call["args"])

            # CRITICAL STEP: You must build a ToolMessage and map the ID string back perfectly!
            tool_msg = ToolMessage(content=str(result), tool_call_id=tool_call["id"])
            tool_messages.append(tool_msg)
        else:
            # Fallback if the LLM calls a tool name you forgot to register in your manual code block
            tool_messages.append(
                ToolMessage(
                    content=f"Error: Tool {tool_call['name']} not found.",
                    tool_call_id=tool_call["id"],
                )
            )

    # Return the list of ToolMessages to append them to the conversation state history
    return {"messages": tool_messages}
```

```python
# 5. Define the Conditional Edge Router
def should_continue(state: MessagesState) -> Literal["my_manual_tools", "__end__"]:
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        return "my_manual_tools"
    return END

# 6. Build the Graph Workflow
workflow = StateGraph(MessagesState)

workflow.add_node("agent", call_model)
# --- WE ATTACH OUR CUSTOM MANUALLY WRITTEN NODE FUNCTION HERE ---
workflow.add_node("my_manual_tools", manual_tools_node)

workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("my_manual_tools", "agent")  # Loop back to agent

app_manual = workflow.compile()

# --- RUN THE GRAPH ---
events = app_manual.stream(
    {"messages": [("user", "Can you check who user 102 is in our database?")]}
)
for event in events:
    for value in event.values():
        # Avoid printing empty tool-call blocks to keep output clean
        if value["messages"][-1].content:
            print(value["messages"][-1].content)
```

---
## 4. 多個 LLM node 共用同一個 ToolNode（同一個 graph）

問題：tools 執行完要 route 回去，但不知道是哪個 LLM node 呼叫的。

---
### 4.1 在 state 加一個 string 欄位 `active_llm`

```python
class State(TypedDict):
    messages: Annotated[list, add_messages]
    active_llm: str  # Tracks who sent the message to the tool node
```

---
### 4.2 每個 node 更新 `active_llm`

```python
def llm_node_a(state: State):
    # LLM A processes the message history
    response = model_a.invoke(state["messages"])

    # Return the message AND stamp this node's name into the state
    return {
        "messages": [response],
        "active_llm": "node_a"
    }

def llm_node_b(state: State):
    response = model_b.invoke(state["messages"])

    # Return the message AND stamp this node's name into the state
    return {
        "messages": [response],
        "active_llm": "node_b"
    }
```

---
### 4.3 加兩組 router

- LLM node → tools：用 `tools_condition` 檢查 message 有沒有 `tool_calls`。
- tools → LLM node：用 `route_after_tools` 檢查是哪個 LLM node 呼叫了 tools。

```python
# 1. Add all nodes
workflow.add_node("llm_node_a", llm_node_a)
workflow.add_node("llm_node_b", llm_node_b)
workflow.add_node("tools", ToolNode(tools=[my_tool]))

# 2. Add routing from LLM nodes to the tool node
# check if msg has tool_calls
workflow.add_conditional_edges("llm_node_a", tools_condition)
workflow.add_conditional_edges("llm_node_b", tools_condition)

# 3. Dynamic Loop Back: Route from tools back to the origin node
# check which llm_node call tools
workflow.add_conditional_edges(
    "tools",
    route_after_tools,
    {
        "llm_node_a": "llm_node_a",
        "llm_node_b": "llm_node_b"
    }
)
```

---
## 5. `messages_key`：state 欄位不叫 `messages` 時

`messages_key` 告訴 `ToolNode` **要去 state 的哪個欄位撈訊息、以及把 `ToolMessage` 結果寫回哪個欄位**。

- 它是一個 state 欄位名（字串），預設是 `"messages"`。

---
### 5.1 它控制兩件事

`ToolNode` 執行時做的是：
1. **讀**：到 `state[messages_key]` 拿最後一則 message，看它的 `.tool_calls`。
2. 逐一執行那些 tool call。
3. **寫**：把產生的 `ToolMessage` 回傳成 `{messages_key: [...]}`。

> 讀和寫用的是**同一個 key**。所以 `messages_key` 等於指定「這個 ToolNode 認哪個欄位是對話訊息流」。

---
### 5.2 為什麼要能改

預設 `"messages"` 對應最常見的 state：

```python
class State(TypedDict):
    messages: Annotated[list, add_messages]
```

但如果 state 欄位不叫 `messages`，例如用的是 `chat_history`：

```python
class LookupAgentState(...):
    chat_history: Annotated[Sequence[BaseMessage], add_messages]  # 或類似
```

這時預設值就對不上了：`ToolNode` 會去找 `state["messages"]`，但訊息在 `chat_history`。所以要顯式指定：

```python
inner = ToolNode(tools, messages_key="chat_history")
#                                     ^^^^^^^^^^^^^^ 讀 & 寫都指向 chat_history
```

> [!warning]
> 沒指定的話，`ToolNode` 讀不到帶 `tool_calls` 的那則 `AIMessage`，等於沒 tool 可執行；就算執行了，`ToolMessage` 也會寫進一個沒人讀的 `messages` 欄位。
