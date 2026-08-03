# Tools

## 1\. Binding tools

- uses the docstring (the text in """ """) to decide if it should call this tool.  
- it converts your Python functions into a **JSON schema** that the LLM understands   
- bind\_tools attaches this "instruction manual" to your LLM.

![][image54]

---

## 2\. ToolNode

- llm can’t run python code, only can request calling the function  
- ToolNode works as a normal node  
- **ToolNode** is a pre-built LangGraph component that listens for those requests and executes the actual Python function

![][image55]  
---

## 3\. conditional edge

- If llm asked for tools, go to tools. Otherwise, END. 

![][image56]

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

- passed the calculated result to “content”

| ![][image57] |
| :---- |

---

## 5\. Return ToolMessage to the llm Node

- \* it will go through the entire code of the node ( X only return TOolMessage  
    
- Therefore, make sure you aren't resetting or clearing the state variables at the beginning of the function 

![][image58]

[image54]: ../images/image54.png
[image55]: ../images/image55.png
[image56]: ../images/image56.png
[image57]: ../images/image57.png
[image58]: ../images/image58.png
