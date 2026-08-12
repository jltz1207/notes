# parallel

# parallel\_tool\_calls \= True 

- It can run the SAME [Class] tool multiple times simultaneously

```json
[
  { "name": "UpdateMemory", "args": { "update_type": "user" }, "id": "call_1" },
  { "name": "UpdateMemory", "args": { "update_type": "todo" }, "id": "call_2" },
  { "name": "UpdateMemory", "args": { "update_type": "todo" }, "id": "call_3" }
]
```

- It can run the SAME [Function] tool multiple times simultaneously   
  e.g. get the weather of the entire week

```json
[
  { "name": "check_weather", "args": { "date": "2026-05-20" }, "id": "call_day1" },
  { "name": "check_weather", "args": { "date": "2026-05-21" }, "id": "call_day2" },
  { "name": "check_weather", "args": { "date": "2026-05-22" }, "id": "call_day3" },
  { "name": "check_weather", "args": { "date": "2026-05-23" }, "id": "call_day4" },
  { "name": "check_weather", "args": { "date": "2026-05-24" }, "id": "call_day5" },
  { "name": "check_weather", "args": { "date": "2026-05-25" }, "id": "call_day6" },
  { "name": "check_weather", "args": { "date": "2026-05-26" }, "id": "call_day7" }
]
```

- It will run DIFFERENT tools at the same time 

```json
[
  { "name": "update_profile", "args": { "location": "Boston" }, "id": "call_A" },
  { "name": "update_todos", "args": { "task": "Pack boxes" }, "id": "call_B" },
  { "name": "check_weather", "args": { "city": "Boston" }, "id": "call_C" }
]
```

## Difference between setting True and False

When `False` (Linear Pipeline): If a user says, *"Hey, I'm Jason, and I need to buy milk by tonight,"* the LLM is forced to pick one priority. It can *either* update your profile *or* add the todo item, but it can't do both on this turn. The other update gets delayed until the user says something else.

When `True` (Concurrent Matrix): The LLM can generate multiple tool call blocks at the exact same millisecond. It will emit one tool call to update the profile and a second tool call to handle the todo list simultaneously.

---

## AIMessage structure changed

With `parallel_tool_calls=False` 

```json
{
  "role": "assistant",
  "content": "",
  "tool_calls": [
    {
      "name": "UpdateMemory",
      "args": { "update_type": "user", "context_rationale": "User stated his name is Jason" },
      "id": "call_AAA"
    }
  ]
}
```

With `parallel_tool_calls=True` (default)

```json
{
  "role": "assistant",
  "content": "",
  "tool_calls": [
    {
      "name": "UpdateMemory",
      "args": { "update_type": "user", "context_rationale": "User stated his name is Jason" },
      "id": "call_AAA"
    },
    {
      "name": "UpdateMemory",
      "args": { "update_type": "todo", "context_rationale": "User added task: buy milk" },
      "id": "call_BBB"
    }
  ]
}
```

---

## Flow

```
task_mAIstro → route_message ──┬──▶ [update_profile node] ──┐
                                │                             ├──▶ (Merge Receipts) ──▶ Back to task_mAIstro
                                └──▶ [update_todos node]  ────┘
```

- When your two parallel nodes finish executing, LangGraph combines their individual return payloads. By the time execution loops back and steps foot inside the task\_mAIstro node for the second time, your state\["messages"\] list will have exactly two distinct ToolMessage entries appended right to the very end.

