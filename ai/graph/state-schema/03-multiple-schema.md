# Multiple Schema

## Multiple Schemas (Model)

- **previous project:** use one TypedDict for everything  
- professional agent: use three different schema of same graph

---

## Input/Output Schema

1. **Internal State:** All the messy "scratchpad" variables the nodes use to talk to each other.
2. **Input Schema:** Only the fields the *user* is allowed to provide (e.g., just the first message).
3. **Output Schema:** Only the fields the *user* is allowed to see (e.g., the final answer, hiding the internal logic).

```python
class InputState(TypedDict):
    question: str

class OutputState(TypedDict):
    answer: str

class OverallState(TypedDict):
    question: str
    answer: str
    notes: str

def thinking_node(state: InputState):
    return {"answer": "bye", "notes": "... his is name is Lance"}

def answer_node(state: OverallState) -> OutputState:
    return {"answer": "bye Lance"}

graph = StateGraph(OverallState, input_schema=InputState, output_schema=OutputState)
graph.add_node("answer_node", answer_node)
graph.add_node("thinking_node", thinking_node)
graph.add_edge(START, "thinking_node")
graph.add_edge("thinking_node", "answer_node")
graph.add_edge("answer_node", END)

graph = graph.compile()

# View
display(Image(graph.get_graph().draw_mermaid_png()))

graph.invoke({"question":"hi"})
```

## Why this matters? 

Imagine your Salary Assistant calculates a "Confidence Score" based on how reliable the payroll database is.

- You **need** that score internally so the Manager Node can decide whether to ask a human for help.
- You **do not** want to show the user "Confidence: 0.62" because it might confuse them or look unprofessional.

By using an **Output Schema** that excludes `confidence_score`, LangGraph automatically "trims" that variable away before sending the final JSON back to your frontend. It keeps your API clean and your internal logic private.
