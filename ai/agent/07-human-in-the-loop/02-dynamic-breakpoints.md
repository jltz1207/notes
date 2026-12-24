---
title: Dynamic Breakpoints
aliases: [NodeInterrupt, interrupt(), dynamic breakpoint]
tags: [langgraph, agent, python, human-in-the-loop, interrupt]
created: 2026-08-17
related: ["[[01-static-breakpoints]]", "[[design-spec]]", "[[website-generator]]"]
updated: 2026-10-28
---
# Dynamic Breakpoints

## 1. 和 static breakpoint 的差別

[01-static-breakpoints.md](01-static-breakpoints.md) 的做法：
- 在 compile 時把中斷點寫死。
- 是靜態的，每次執行到都一定會停。

**Dynamic breakpoint** 不一樣：
- 讓 graph 在執行**過程中**依特定條件決定要不要暫停。

---
## 2. `interrupt`（核心概念）

### 2.1 基本用法

```python
from langgraph.types import interrupt

def call_model(state: State):
    response = model.invoke(state.messages)
    if response:
        print("Asking Owner Approval...")
        decision = interrupt("Please approve this action")
        if decision != "approved":
            return {"messages": ["AI Message rejected by owner."]}

    return { "messages": [response]}
```

- graph 會無限期等待，直到你帶著一個 response 繼續執行。
- 繼續執行時，那個 response 會被傳回 node，成為 `interrupt()` 呼叫的回傳值。

---
### 2.2 傳自訂 dict（顯示 state）

```python
decision = interrupt({
    "question": "Please approve this action",
    "preview": response,        # pass context to the reviewer in Studio UI
})
```

Studio 裡看到的樣子：

```text
INTERRUPT
  question
Please approve this action
  preview
    AI    As an AI, I don't have feelings or a physical body, so I...

Provide a value to resume execution for call_model
1  ""
```

- `question`、`preview` 都是**自訂**欄位。

---
### 2.3 在 Studio 和在本地處理中斷

**在 Studio 中斷**
- 比較簡單，不需要額外的 code。
- Studio 會處理 UI。
- node 的寫法和 <u>Section 2.1</u> 一樣。

**在本地中斷**
- 要自己處理 interrupt 之後的 **input 部分**。
- 再 invoke / stream 一次來繼續執行。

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

```text
{'messages': [HumanMessage(content='How are you', additional_kwargs={}, response_metadata={}, id='ef911c7d-9d55-4cbb-97f6-e4af6fbe5f9a'), HumanMessage(content='How are you', additional_kwargs={}, response_metadata={}, id='ee464711-4e80-4e9e-a385-197b0d25a835')], '__interrupt__': [Interrupt(value={'question': 'Please approve this action', 'preview': AIMessage(content='I am fine.', additional_kwargs={}, response_metadata={}, tool_calls=[], invalid_tool_calls=[], id='4c03d4fb995f752a6558db7774fc555')})]}

--- INTERRUPT ---
Question: Please approve this action
Preview: I am fine.

Type 'approved' to approve, or anything else to reject: approved
Asking Owner Approval...

--- FINAL RESULT ---
{'messages': [HumanMessage(content='How are you', additional_kwargs={}, response_metadata={}, id='ef911c7d-9d55-4cbb-97f6-e4af6fbe5f9a'), HumanMessage(content='How are you', additional_kwargs={}, response_metadata={}, id='ee464711-4e80-4e9e-a385-197b0d25a835'), AIMessage(content='I am fine.', additional_kwargs={}, response_metadata={}, id='8863794f-8b45-4cc4-91c9-79fd91fb38e8', tool_calls=[], invalid_tool_calls=[])]}
```

- 被中斷時，`invoke` 的結果會多一個 `__interrupt__` key，裡面是 `Interrupt(value=...)`，`value` 就是傳給 `interrupt()` 的那個 dict。

---
## 3. `Command(resume=...)`

### 3.1 繼續的時間點

- 原筆記的說法：`interrupt` 之前的 code 不會再執行一次，會從 `interrupt` 之後開始。

```python
feedback = interrupt(feedback_info)
```

> [!note] 和本筆記輸出的差異（推論）
> <u>Section 2.3</u> 的輸出裡，user 輸入 `approved` **之後**又印了一次 `Asking Owner Approval...`，而那行 `print` 在 `interrupt()` 之前。
> 由此推論：resume 時 node 是**從頭重新執行**，只是這次 `interrupt()` 直接回傳 resume 的值、不再暫停。所以 `interrupt` 之前有 side effect 的 code（寫 DB、呼叫 API）會被執行兩次，要保持 idempotent。未另外實測。

---
### 3.2 傳回的值

`Command(resume=user_feedback)` 裡的 `user_feedback`，會成為 node 裡 `feedback` 的值：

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
## 4. `NodeInterrupt`（舊做法）

- `NodeInterrupt` exception 從 0.2 版開始被 deprecated，改用更彈性、更直覺的 `interrupt()` function。
