---
title: RunnablePick
aliases: [RunnablePick, pick]
tags: [rag, langchain, runnable]
created: 2026-08-31
related: ["[[09-runnable-passthrough]]", "[[03-lcel-basics]]", "[[04-runnable-sequence]]"]
---

# RunnablePick

> 從 dict **抽出**指定的 key，丟掉其餘欄位。跟 `RunnablePassthrough.assign()`（只加不減）正好互補。

```python
from langchain_core.runnables import RunnablePick

RunnablePick("answer")               # dict -> 該 key 的值
RunnablePick(["answer", "docs"])     # dict -> 只含這幾個 key 的 dict
```

| | 行為 |
|---|---|
| `RunnablePick("k")` | 回傳 `input["k"]` 本身（**不是 dict**） |
| `RunnablePick(["a", "b"])` | 回傳 `{"a": ..., "b": ...}` |

---
## 典型用法：管線尾端清乾淨

`.assign()` 一路累積欄位，跑到最後 dict 裡塞滿中間產物，這時用 `RunnablePick` 只留下要回給呼叫端的東西：

```python
from langchain_core.runnables import RunnablePassthrough, RunnablePick

chain = (
    RunnablePassthrough.assign(docs=lambda x: retriever.invoke(x["question"]))
    | RunnablePassthrough.assign(answer=prompt | llm | StrOutputParser())
    | RunnablePick(["answer", "docs"])      # 丟掉 question 等中間欄位
)

chain.invoke({"question": "什麼是 reranker？"})
# {'answer': '...', 'docs': [...]}
```

沒有這一步的話，回傳的 dict 會是 `{'question': ..., 'docs': [...], 'answer': '...'}`。

---
## 等價寫法

`RunnablePick("answer")` 等同 `RunnableLambda(lambda x: x["answer"])`，但：

- 名字自我說明，LangSmith trace 上看得出意圖
- key 不存在時的錯誤訊息比 `KeyError` 清楚

---
## 相關

- [09-runnable-passthrough.md](09-runnable-passthrough.md) —— `.assign()` 只加不減
