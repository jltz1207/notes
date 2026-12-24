---
title: Get State
aliases: [get_state, get_state_history, StateSnapshot]
tags: [langgraph, agent, python, checkpointer, state]
created: 2026-08-17
related: ["[[03-time-travel]]", "[[01-checkpointer-and-thread-id]]"]
updated: 2026-10-28
---
# Get State

## 1. 取得 checkpoint 目前的 state

用 `graph.get_state(config)`：

```python
state_snapshot = graph.get_state(config)
print(state_snapshot.values)     # the state dict
print(state_snapshot.next)       # next nodes to run (empty if finished)
print(state_snapshot.metadata)   # step count, etc.
```

---
### 1.1 回傳的 StateSnapshot 結構

timeline 上的每個 snapshot 都有一份：

```python
StateSnapshot(
    # 1. The actual data (Your TypedDict)
    values={
        'messages': [HumanMessage(...), AIMessage(...)]
    },

    # 2. What happens next?
    next=('assistant',),

    # 3. The exact ID of this specific snapshot
    config={
        'configurable': {
            'thread_id': 'jason_thread_123',
            'checkpoint_ns': '',
            'checkpoint_id': '1ef0b1a2-3c4d-5e6f-7a8b-9c0d1e2f3a4b'
        }
    },

    # 4. Metadata about how this state was created
    metadata={
        'source': 'loop',
        'step': 2,
        'writes': {'assistant': {'messages': [...]}}
    },

    # 5. The timestamp
    created_at='2024-05-12T14:32:01.123456Z',

    # 6. The ID of the snapshot that came right before this one
    parent_config={
        'configurable': {
            'thread_id': 'jason_thread_123',
            'checkpoint_ns': '',
            'checkpoint_id': '1ef0a9b8-7c6d-5e4f-3a2b-1c0d9e8f7a6b'
        }
    },

    # 7. Pending tasks (used for Human-in-the-Loop)
    tasks=()
)
```

- `checkpoint_id`、`checkpoint_ns` 的意義見 [03-time-travel.md](03-time-travel.md) <u>Section 2</u>。

---
## 2. 取得所有 checkpoint 的完整歷史

用 `graph.get_state_history(config)`：

```python
for snapshot in graph.get_state_history(config):
    print(snapshot.values)
    print(snapshot.metadata)
    print("---")
```

```text
{'log': 'Log 1[added][added][added][added][added]', 'ans': 7}
{'step': 26, 'source': 'loop', 'parents': {}}
---
{'log': 'Log 1[added][added][added][added]', 'ans': 7}
{'step': 25, 'source': 'loop', 'parents': {}}
---
{'log': 'Log 1[added][added][added]', 'ans': 6}
{'step': 24, 'source': 'loop', 'parents': {}}
---
{'log': 'Log 1[added][added]', 'ans': 6}
{'step': 23, 'source': 'input', 'parents': {}}
---
{'log': 'Log 1[added]', 'ans': 6}
{'step': 22, 'source': 'loop', 'parents': {}}
```

- 順序是從最新到最舊（`step` 26 → 22）。
