---
title: Implicit string literal concatenation
aliases: [string concatenation]
tags: [python, string]
created: 2026-08-28
related: ["[[f-string]]"]
---

## Implicit String Literal Concatenation (隱式字串字面值串接)
```python
ERROR_MSG = (
    "The retriever failed to return any documents. "
    "Check that the collection exists and the "
    "knowledge_base_id metadata filter is correct."
)
```
- 把一段太長的字串，跨多行寫得整齊，而不引入換行符
- 這段實際上是一整行字串，\n 一個都沒有 —— 每個片段結尾的空格是我手動加的。用括號 () 包起來是關鍵，讓 Python 知道這個 expression 跨行還沒結束。

```python
print(ERROR_MSG)
>>> The retriever failed to return any documents. Check that the collection exists and the knowledge_base_id metadata filter is correct.
```