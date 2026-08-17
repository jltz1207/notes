# Get State

## Retreive current state of checkpoint

- graph.get\_state(config)

```python
state_snapshot = graph.get_state(config)
print(state_snapshot.values)     # the state dict
print(state_snapshot.next)       # next nodes to run (empty if finished)
print(state_snapshot.metadata)   # step count, etc.
```

---

## Get the full history of all checkpoints

- graph.get\_state\_history(config)

```python
for snapshot in graph.get_state_history(config):
    print(snapshot.values)
    print(snapshot.metadata)
    print("---")
```

```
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

-  from latest to oldest
