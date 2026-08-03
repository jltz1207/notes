# Conditional Edges

## Conditional Edges 

- Decision Maker  
- Edges call a **Routing Function** that looks at the current `State` and says: *"If the AI said X, go to the Tools; if the AI said Y, go to the End."* 

## Code

![][image48]  
![][image49]

### Explanation

- **`Literal["tools", "__end__"]`**:   
  This is a type hint that tells your editor (and LangGraph) exactly which strings are valid options. It prevents you from accidentally returning a typo like `"tool"`. 

- The internal name for the exit is "**\_\_end\_\_**".  
  When you use the constant END in your code, Python is actually just passing the string "\_\_end\_\_" to the system.  
    
- **`hasattr(...)`**:   
  LLMs sometimes return plain strings. We check `hasattr` or check if the message is an `AIMessage` to ensure the code doesn't crash when looking for `tool_calls`.   
  


---

## ReAct

- stands for Reasoning \+ Acting  
- turns a standard chatbot into an autonomous "Agent."

### Problems of standard AI

- AI models had two separate modes that didn't mix well

![][image50]

### Solution: ReAct

![][image51]

### Example

![][image52]

### LangGraph's architecture

![][image53]

[image48]: ../images/image48.png
[image49]: ../images/image49.png
[image50]: ../images/image50.png
[image51]: ../images/image51.png
[image52]: ../images/image52.png
[image53]: ../images/image53.png
