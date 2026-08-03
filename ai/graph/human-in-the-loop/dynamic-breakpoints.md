# Dynamic breakpoints

## Dynamic Breakpoint

**previous example**

- hard-coded the interruption during compilation  
- static, reach in every single time

**Dynamic Breakpoints** are different. 

- allow the graph to decide during execution whether it needs to pause based on specific conditions

---

## Interrupt (Key Concept)

## Basic Operation

from langgraph.types import interrupt

```python
def call_model(state: State):
    response = model.invoke(state.messages)
    if response:
        print("Asking Owner Approval...")
        decision = interrupt("Please approve this action")
        if decision != "approved":
            return {"messages": ["AI Message rejected by owner."]}

    return { "messages": [response]}
```

- Graph waits indefinitely until you resume execution with a response  
- Response is passed back into the node when you resume, becoming the return value of the interrupt() call

---

### With custom defined dictionary (show state)

```python
decision = interrupt({
    "question": "Please approve this action",
    "preview": response,        # pass context to the reviewer in Studio UI
})
```

```
INTERRUPT
  question
Please approve this action
  preview
    AI    As an AI, I don't have feelings or a physical body, so I...

Provide a value to resume execution for call_model
1  ""
```

- question, preview are **custom** fields

---

### Handle Breaks in Local

**Break in Studio**

- Easier no additional code needed  
- studio handles UI

```python
def call_model(state: State):
    response = model.invoke(state.messages)
    if response:
        print("Asking Owner Approval...")
        decision = interrupt("Please approve this action")
        if decision != "approved":
            return {"messages": ["AI Message rejected by owner."]}

    return { "messages": [response]}
```

**Break in local**

- handle the **input part** after interrupt  
- invoke/stream again to resume the code

```python
interrupted_result = graph.invoke({"messages": "How are you"}, config=config)
print(interrupted_result)

# Check if the graph was interrupted and prompt for approval
if "__interrupt__" in interrupted_result:
    interrupt_data = interrupted_result["__interrupt__"][0]
    print("\n--- INTERRUPT ---")
    print("Question:", interrupt_data.value["question"])
    print("Preview:", interrupt_data.value["preview"].content)
    user_input = input("\nType 'approved' to approve, or anything else to reject: ").strip()

    # Resume the graph with the user's decision
    final_result = graph.invoke(Command(resume=user_input), config=config)
    print("\n--- FINAL RESULT ---")
    print(final_result)
```

```
{'messages': [HumanMessage(content='How are you', additional_kwargs={}, response_metadata={}, id='ef911c7d-9d55-4cbb-97f6-e4af6fbe5f9a'), HumanMessage(content='How are you', additional_kwargs={}, response_metadata={}, id='ee464711-4e80-4e9e-a385-197b0d25a835')], '__interrupt__': [Interrupt(value={'question': 'Please approve this action', 'preview': AIMessage(content='I am fine.', additional_kwargs={}, response_metadata={}, tool_calls=[], invalid_tool_calls=[], id='4c03d4fb995f752a6558db7774fc555')})]}

--- INTERRUPT ---
Question: Please approve this action
Preview: I am fine.

Type 'approved' to approve, or anything else to reject: approved
Asking Owner Approval...

--- FINAL RESULT ---
{'messages': [HumanMessage(content='How are you', additional_kwargs={}, response_metadata={}, id='ef911c7d-9d55-4cbb-97f6-e4af6fbe5f9a'), HumanMessage(content='How are you', additional_kwargs={}, response_metadata={}, id='ee464711-4e80-4e9e-a385-197b0d25a835'), AIMessage(content='I am fine.', additional_kwargs={}, response_metadata={}, id='8863794f-8b45-4cc4-91c9-79fd91fb38e8', tool_calls=[], invalid_tool_calls=[])]}
```

---

## Command (resume)

### Resume moment

- the code before "interrupt" won't be implemented again  
- start after interrupt

```python
feedback = interrupt(feedback_info)
```

### Passed object

- user\_feedback object will be passed to the feedback

```python
def get_user_feedback(state: OverallState):
    feedback_info = {
        "question": "Please provide the feedback of the Site Map. If there is...",
        "sitemap" : state.siteMap
    }
    feedback = interrupt(feedback_info)
    if feedback.lower().strip() == "approved":
        feedback = "approved"
    return {"user_feedback": feedback}
```

```python
user_feedback = input("type \"approved\" to approve, otherwise please give the feedback ba...")
final_result = graph.invoke(Command(resume=user_feedback), config=config)
```

---

## NodeInterrupt (Older way)

- the NodeInterrupt exception has been deprecated (starting from version 0.2) in favor of a more flexible and intuitive interrupt() function.

