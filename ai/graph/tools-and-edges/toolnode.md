# ToolNode

## ToolNode Code Implementation

![][image65]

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
  **![][image66]**  
  


**5\. ToolNode generates the Receipts (`ToolMessage`)**

- For every tool that executes, the system captures the output (return value) and wraps it in a `ToolMessage`. 

![][image67]

- update messages state and return

6\. Routing back  
![][image68]

7\. Re-entering the chatbox

- Now, the `chatbot_node` gets invoked again. The `state["messages"]` parameter it receives now includes the brand new `ToolMessage` appended at the very end.   
  ![][image69]


  
---

## Multiple LLM nodes route to the same `ToolNode` (In same graph)

### 1\. Add string state “active\_llm”

![][image70]

### 2\. Update “active\_llm” State in each node

![][image71]

### 3\. Add Two Router

![][image72]

# Manual handling Tool

## Not with ToolNode (Manual)

![][image73]  
![][image74]

[image65]: ../images/image65.png
[image66]: ../images/image66.png
[image67]: ../images/image67.png
[image68]: ../images/image68.png
[image69]: ../images/image69.png
[image70]: ../images/image70.png
[image71]: ../images/image71.png
[image72]: ../images/image72.png
[image73]: ../images/image73.png
[image74]: ../images/image74.png
