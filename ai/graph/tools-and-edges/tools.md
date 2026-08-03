# Tools

## 1\. Binding tools

- uses the docstring (the text in """ """) to decide if it should call this tool.  
- it converts your Python functions into a **JSON schema** that the LLM understands   
- bind\_tools attaches this "instruction manual" to your LLM.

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

---

## 2\. ToolNode

- llm can't run python code, only can request calling the function  
- ToolNode works as a normal node  
- **ToolNode** is a pre-built LangGraph component that listens for those requests and executes the actual Python function

```python
from langgraph.prebuilt import ToolNode

# You pass the same list of tools to the Node
tool_node = ToolNode(tools)
```
---

## 3\. conditional edge

- If llm asked for tools, go to tools. Otherwise, END. 

```python
# We use a conditional edge to decide: "Stop" or "Go to Tools"?
def should_continue(state: MessagesState):
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        return "tools"
    return "__end__"
```

---

## 4\. ToolMessage

- represents the **execution receipt or answer** returned by your backend Python code after running a tool requested by the LLM.  
- If an `AIMessage` with `tool_calls` is the LLM asking a question, the `ToolMessage` is your local code providing the official answer.   
- content property includes the “answer”

- ToolNode will generate it automatically

Memory Agent (Example)

- pass class  
- “role” approach is OpenAi’s format (equals to the ToolMessage approach)

|     tool\_calls \= state\['messages'\]\[\-1\].tool\_calls     return {"messages": \[{"role": "tool", "content": "updated profile", "tool\_call\_id":tool\_calls\[0\]\['id'\]}\]}  |
| :---- |

Manual (No ToolNode)

- passed the calculated result to "content"

```python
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

---

## 5\. Return ToolMessage to the llm Node

- \* it will go through the entire code of the node ( X only return TOolMessage  
    
- Therefore, make sure you aren't resetting or clearing the state variables at the beginning of the function 

**Why it feels like it "knows" what to do**

Because the `ToolMessage` is now sitting at the very end of your `messages` array, the LLM reads it, recognizes that its previous tool call was successful, and figures out the next step (e.g., answering the user or calling another tool).

Your code runs **completely**, but the context *inside* the state has changed, which causes your LLM or conditional routing logic to take a different path than it did on the first pass.
