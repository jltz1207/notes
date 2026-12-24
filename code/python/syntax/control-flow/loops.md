---
title: Python Loops
aliases: [for loop]
tags: [python, syntax, control-flow]
created: 2026-08-03
related: ["[[if-else]]"]
---

# Loop

## For Loop

```python
for i in range(9): # from 0 - 8
 print(i)

for x in fruits:
 print(x)
```

```python
# Traditional
for item in my_list:
    process(item)


# Short form for simple operations
[process(x) for x in my_list]  # Creates list

(process(x) for x in my_list)  # Generator (more memory efficient)
```
