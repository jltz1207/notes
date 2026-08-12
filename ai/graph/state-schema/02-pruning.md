# Pruning

## To Manage state effectively

- you need to implement a "maintenance" strategy  
- otherwise, the state will keep growing bigger  
* increases token costs  
* AI forgets the beginning of the conversation 

---

## Solution (Three primary ways)

### 1\. The RemoveMessage Approach (Recommended)

- LangGraph provides a built-in helper called **RemoveMessage**. Instead of manually managing a list, you can send a "delete" command to your state history.

When your state uses **add\_messages**, it expects a list.   
If you provide an **instance of RemoveMessage** with an id matching a message in your history, LangGraph will remove that message from the state.

#### Implementation Details

1. Add a "Cleanup" node to your graph.
2. In that node, check the length of the `messages` list.
3. If it exceeds your limit, return a `RemoveMessage` object targeting the oldest messages.

```python
from langchain_core.messages import RemoveMessage

def cleanup_node(state):
    messages = state["messages"]
    # If we have more than 10 messages, delete the oldest ones
    if len(messages) > 10:
        # Create a list of deletion instructions for the oldest messages
        delete_instructions = [
            RemoveMessage(id=m.id) for m in messages[:-10]
        ]
        return {"messages": delete_instructions}
    return {"messages": []}  # Do nothing
```

---

### 

### 2\. The Summarization Pattern

For even longer conversations, simply deleting messages (as shown above) means the AI loses context entirely. The better architectural pattern is to keep a `summary` field in your state. 

**The Workflow:**

1. **Node A (Conversational):** Does the chat.
2. **Node B (Summarizer):** Runs *periodically* (e.g., every 5 turns).
   - It takes the current `messages`.
   - It asks an LLM to "summarize this conversation".
   - It saves the summary to a new `summary` key in the state.
   - It then issues `RemoveMessage` commands to delete all summarized messages, leaving only the summary and the most recent few turns.

```python
# 1. Update State to include a summary field
class State(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    summary: str

# 2. Define the Summarizer Node
def summarize_conversation(state: State):
    # Retrieve messages
    messages = state["messages"]

    # If we have a summary, we incorporate it into the prompt
    summary = state.get("summary", "")

    # Logic to build a summary (simplified for example)
    # You would typically call an LLM here: model.invoke(prompt)
    new_summary = f"Summary of previous conversation: {summary} + [New interactions]"

    # Create deletion instructions for all messages except the last 2
    # (We keep the last 2 so the agent has recent context)
    delete_instructions = [
        RemoveMessage(id=m.id) for m in messages[:-2]
    ]

    return {"summary": new_summary, "messages": delete_instructions}

# 3. Define the routing logic
def should_continue_or_summarize(state: State):
    # If messages are > 10, go to summarizer
    if len(state["messages"]) > 10:
        return "summarize"
    return "agent"
```

```python
# 4. Building the Graph
builder = StateGraph(State)
builder.add_node("agent", lambda state: {"messages": ["AI response"]})
builder.add_node("summarize", summarize_conversation)

builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", should_continue_or_summarize)
builder.add_edge("summarize", "agent")  # Return to agent after summarizing

graph = builder.compile()
```

### 3\. trim\_messages

`trim_messages` acts as a "filter" that sits right before your LLM call to ensure you only send the most relevant, recent parts of the history. 

- this specific code does NOT delete your history.  
- The trim\_messages function creates a **temporary** list just for that specific LLM call

```python
from langchain_core.messages import trim_messages

# Node
def chat_model_node(state: MessagesState):
    messages = trim_messages(
                state["messages"],
                max_tokens=100,
                strategy="last",
                token_counter=ChatOpenAI(model="gpt-4o"),
                allow_partial=False,
        )
    return {"messages": [llm.invoke(messages)]}

# Build graph
builder = StateGraph(MessagesState)
builder.add_node("chat_model", chat_model_node)
builder.add_edge(START, "chat_model")
builder.add_edge("chat_model", END)
graph = builder.compile()

# View
display(Image(graph.get_graph().draw_mermaid_png()))
```

**1. Breakdown of the Parameters**

In your code snippet, you are configuring the trimmer with these specific rules:

- `state["messages"]`: This is the raw "source of truth" from your graph state. It contains every message since the beginning of the thread.
- `max_tokens=100`: This is your "budget." The trimmer will keep cutting messages until the total token count is ≤ 100.
- `strategy="last"`: This tells the trimmer to keep the **most recent** messages. It starts from the end of the list and works backward until the budget is spent.
- `token_counter=ChatOpenAI(...)`: Different models count tokens differently (e.g., GPT-4o vs. Claude). By passing the model instance, LangChain accurately calculates the size of the messages based on that model's specific encoder.
- `allow_partial=False`: This is a safety setting.
  - If `False`: It will only include **complete** messages. If a message is 20 tokens and you only have 10 tokens left in your budget, it will discard the *entire* message.
  - If `True`: It might slice a single long message in half to fit the budget.

---

**Which method to choose?**

| Feature | `RemoveMessage` (Windowing) | Summarization |
| :---- | :---- | :---- |
| **Complexity** | Simple | Complex (requires a summarizer node) |
| **Context** | Keeps only recent history | Keeps long-term context via summary |
| **Use Case** | Short-term tasks | Long-term chatbots / Agents |

---

Notes

**Architectural Best Practices for Pruning**

- **Don't Prune Every Step:** Running a logic check or a summarizer on every single node transition is expensive. Use a **Conditional Edge** to run your cleanup node only when `len(state['messages']) > N`.
- **Keep the System Prompt:** When you prune messages, never delete the first system message. The AI needs to keep its instructions. Always check that your slice logic or `RemoveMessage` logic ignores the index `0` of your message list.
- **Visibility:** Use **LangSmith** to visualize your state after the pruning node runs. It is often non-obvious if your code is successfully deleting messages or if it's accidentally appending deletion instructions to the history. Checking the `messages` list in the Studio trace will confirm if the size is actually shrinking.

---

## Full Code \- RemoveMessage

from typing import Annotated, TypedDict  
from operator import add

from langchain\_core.messages import BaseMessage, HumanMessage, RemoveMessage  
from langgraph.graph import StateGraph, START, END  
from langgraph.graph.message import add\_messages

\# 1\. Define your State with the 'add\_messages' reducer  
class State(TypedDict):  
    messages: Annotated\[list\[BaseMessage\], add\_messages\]

\# 2\. Define the main worker node (e.g., an LLM interaction)  
def agent\_node(state: State):  
    \# Simulate an AI response  
    response \= "This is a dummy response."  
    return {"messages": \[response\]}

\# 3\. Define the cleanup node  
\# This node doesn't need to "know" the limit, it just receives   
\# the removal instructions if the conditional edge routes here.  
def cleanup\_node(state: State):  
    messages \= state\["messages"\]  
      
    \# We want to keep the last 5 messages  
    messages\_to\_keep \= 5  
      
    if len(messages) \> messages\_to\_keep:  
        \# Create RemoveMessage objects for every message we want to delete  
        \# We slice the list to target everything except the last 5  
        delete\_instructions \= \[  
            RemoveMessage(id=m.id) for m in messages\[:-messages\_to\_keep\]  
        \]  
        return {"messages": delete\_instructions}  
      
    return {"messages": \[\]}

\# 4\. Define the conditional edge logic  
def should\_prune(state: State):  
    \# If messages exceed 10, route to cleanup, otherwise go to END  
    if len(state\["messages"\]) \> 10:  
        return "cleanup"  
    return END

\# 5\. Build the graph  
builder \= StateGraph(State)

builder.add\_node("agent", agent\_node)  
builder.add\_node("cleanup", cleanup\_node)

builder.add\_edge(START, "agent")

\# The conditional edge decides where to go after the agent finishes  
builder.add\_conditional\_edges(  
    "agent",  
    should\_prune,  
    {  
        "cleanup": "cleanup",  
        END: END  
    }  
)

\# After cleanup is done, move to END  
builder.add\_edge("cleanup", END)

graph \= builder.compile()

\# Example usage:  
\# config \= {"configurable": {"thread\_id": "1"}}  
\# graph.invoke({"messages": \[HumanMessage(content="Hello")\]}, config=config)

---

