---
title: parallel_tool_calls = True
aliases: [parallel tool calls, parallel_tool_calls]
tags: [langgraph, agent, python, tools, parallel]
created: 2026-08-17
related: ["[[03-toolnode]]", "[[memory-agent]]"]
updated: 2026-10-28
---
# parallel_tool_calls = True

開啟 `parallel_tool_calls` 之後，LLM 在同一輪可以發出多個 tool call：

- **同一個 [Class] tool 同時跑多次**：

```json
[
  { "name": "UpdateMemory", "args": { "update_type": "user" }, "id": "call_1" },
  { "name": "UpdateMemory", "args": { "update_type": "todo" }, "id": "call_2" },
  { "name": "UpdateMemory", "args": { "update_type": "todo" }, "id": "call_3" }
]
```

- **同一個 [Function] tool 同時跑多次**，例如查整週的天氣：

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

- **不同的 tools 同時跑**：

```json
[
  { "name": "update_profile", "args": { "location": "Boston" }, "id": "call_A" },
  { "name": "update_todos", "args": { "task": "Pack boxes" }, "id": "call_B" },
  { "name": "check_weather", "args": { "city": "Boston" }, "id": "call_C" }
]
```

---
## 1. True 和 False 的差別

User 說：*「嗨，我是 Jason，我今晚前要買牛奶。」*

- **`False`（線性 pipeline）**：LLM 被迫只能挑一個優先項目。
  - 這一輪*只能*更新 profile *或*新增 todo，不能兩個都做。
  - 另一個更新要等 user 下次說話才會處理。
- **`True`（並行）**：LLM 可以在同一毫秒產生多個 tool call block。
  - 一個 tool call 更新 profile，另一個同時處理 todo list。

---
## 2. AIMessage 結構的變化

`parallel_tool_calls=False`：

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

`parallel_tool_calls=True`（預設）：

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
## 3. 流程

```text
task_mAIstro → route_message ──┬──▶ [update_profile node] ──┐
                                │                             ├──▶ (Merge Receipts) ──▶ Back to task_mAIstro
                                └──▶ [update_todos node]  ────┘
```

- 兩個平行 node 執行完後，LangGraph 會合併它們各自回傳的 payload。
- 等執行 loop 回來、第二次進入 `task_mAIstro` node 時，`state["messages"]` 的最尾端剛好會多出兩筆不同的 `ToolMessage`。
