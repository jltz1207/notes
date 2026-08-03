# Conditional Edges

## Conditional Edges 

- Decision Maker  
- Edges call a **Routing Function** that looks at the current `State` and says: *"If the AI said X, go to the Tools; if the AI said Y, go to the End."* 

## Code

```python
from typing import Annotated, Literal
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

# 1. Define the State
class State(TypedDict):
    # Annotated ensures messages are appended, not overwritten
    messages: Annotated[list, add_messages]

# 2. Define the Router Function
# This function decides the 'Next Step' based on the AI's output
def router(state: State) -> Literal["tools", "__end__"]:
    # Retrieve the very last message from the conversation history
    last_message = state["messages"][-1]

    # Check if the LLM generated any 'tool_calls'
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        # If the AI wants to use a tool, return the string matching our node name
        return "tools"

    # Otherwise, tell LangGraph to finish the conversation
    return END
```

```python
# 3. Setup the Graph Builder
builder = StateGraph(State)

# 4. Add the Nodes (The workers)
# 'assistant' is usually your LLM node, 'tool_node' executes the Python code
builder.add_node("assistant", call_model_node)
builder.add_node("tool_node", execute_tools_node)

# 5. Connect the Dots
builder.add_edge(START, "assistant")

# Add the Conditional Logic (The Router)
builder.add_conditional_edges(
    "assistant",  # The decision starts AFTER the assistant finishes
    router,       # The logic function we wrote above
    {
        "tools": "tool_node",  # If router returns "tools", go to tool_node
        "__end__": END         # If router returns "__end__", stop
    }
)

# Remember: If we go to tools, we MUST loop back to the assistant to summarize
builder.add_edge("tool_node", "assistant")

# 6. Compile
graph = builder.compile()
```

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

**Pure Reasoning (Chain of Thought):** The AI could "think step-by-step" to solve a math problem, but it couldn't actually *do* anything in the real world. It was trapped in a text box.

**Pure Acting:** You could give an AI tools, but it would blindly guess which tool to use without planning ahead. If the tool failed, the AI would just crash.

### Solution: ReAct

The researchers behind ReAct realized that humans don't just act, and we don't just sit and think. We do both in a continuous loop.

ReAct forces the AI to follow a strict three-step cycle:

1. **Thought:** The AI analyzes the current situation and makes a plan.
2. **Action:** The AI executes a tool based on that plan.
3. **Observation:** The AI looks at the raw result of the tool.

Then, it loops back to step 1. ("Now that I know X, what is my next thought?")

### Example

Imagine you ask an AI: *"What is the weather in Paris, and what should I wear?"*

**Without ReAct (The AI panics):** "I don't have real-time internet access, so I cannot tell you the weather in Paris."

**With ReAct (The AI works the problem):**

* **Thought 1:** The user wants the weather in Paris. I don't know it. I need to use the Weather Tool first.
* **Action 1:** `call_weather_tool(location="Paris")`
* **Observation 1:** `Result: 15°C and Raining.`
* **Thought 2:** Okay, I have the weather. Now I need to answer the second part of the prompt: what to wear. 15°C and rain means a jacket and umbrella. I have enough info to answer the user now.
* **Action 2:** `Final Answer to User.`

### LangGraph's architecture

| The ReAct Concept | LangGraph Component | What it does |
| :---- | :---- | :---- |
| **Thought & Action** | `assistant_node` | The LLM looks at the state and generates a `tool_call`. |
| **The Cycle Check** | `tools_condition` (Router) | Checks: "Did the AI take an action? If yes, route to Tools. If no, route to End." |
| **Observation** | `tool_node` | Runs the Python function and adds the result to the `MessagesState`. |
| **The Loop** | Edge from Tools to Assistant | Forces the AI to look at the observation and generate its next "Thought." |
