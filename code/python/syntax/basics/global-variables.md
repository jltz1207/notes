---
title: Global Variables
aliases: [global keyword]
tags: [python, syntax]
created: 2026-08-03
related: ["[[data-types-overview]]", "[[output]]"]
---

# Global Variables

```python
x = "awesome"

def myfunc():
  global x
  x = "fantastic"

myfunc()

print("Python is " + x) # python is fantastic
```
