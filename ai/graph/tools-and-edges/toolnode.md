# ToolNode

## ToolNode Code Implementation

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

---

## Flow

**1\. bind\_tools**

- the llm is binded with tools

**2\. call llm and it returns the AIMessege**

**3\. The Conditional Router Intercepts** 

- LangGraph uses a routing function (typically `tools_condition`). The system checks the latest message in the state 

**4\. Inside the `@tool` Node** 

- **Extraction**: It loops through every tool call object inside the `AIMessage.tool_calls` array.  
    
- Matching: It looks at the `"name"` field (e.g., `"my_tool"`) and matches it against the actual Python functions you wrapped with the `@tool` decorator when initializing the `ToolNode(tools=[...])`.  
    
- Execution: It instantiates the arguments (`"args"`) and executes your Python function. If there are multiple tool calls, LangGraph can run them concurrently.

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

**5\. ToolNode generates the Receipts (`ToolMessage`)**

- For every tool that executes, the system captures the output (return value) and wraps it in a `ToolMessage`. 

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

- update messages state and return

6\. Routing back

```python
# This line tells LangGraph: As soon as "tools" node updates the State,
# immediately transition the control flow back to the "chatbot" node.
workflow.add_edge("tools", "chatbot")
```

7\. Re-entering the chatbox

- Now, the `chatbot_node` gets invoked again. The `state["messages"]` parameter it receives now includes the brand new `ToolMessage` appended at the very end.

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

## Multiple LLM nodes route to the same `ToolNode` (In same graph)

### 1\. Add string state "active\_llm"

```python
class State(TypedDict):
    messages: Annotated[list, add_messages]
    active_llm: str  # Tracks who sent the message to the tool node
```

### 2\. Update "active\_llm" State in each node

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

### 3\. Add Two Router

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

# Manual handling Tool

## Not with ToolNode (Manual)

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
