---
title: RunnableEach（.map()）
aliases: [RunnableEach, map vs batch]
tags: [rag, langchain, runnable]
created: 2026-08-31
related: ["[[05-runnable-parallel]]", "[[03-lcel-basics]]", "[[04-runnable-sequence]]"]
---

# RunnableEach（`.map()`）

> 把 `Runnable[In, Out]` 變成 `Runnable[list[In], list[Out]]` —— 同一條 chain 套用到 list 的每個元素。

| 建構語法 | IN → OUT | 執行方式 |
|---|---|---|
| `r.map()` | `list[In]` → `list[Out]` | **序列**（逐一跑，不並行） |

```python
summarize = prompt | llm | StrOutputParser()   # Runnable[dict, str]
batch_sum = summarize.map()                    # Runnable[list[dict], list[str]]

batch_sum.invoke([{"doc": d1}, {"doc": d2}])   # ['摘要1', '摘要2']
```

---
## `.map()` vs `.batch()` — 最容易搞錯的一點

| | `.map()` | `.batch()` |
|---|---|---|
| 是什麼 | 回傳一個**新的 Runnable** | 直接**執行** |
| 並行 | ❌ 逐一序列跑 | ✅ 多執行緒／async 併發 |
| 能不能放進 `\|` | ✅ 可以當管線的一節 | ❌ 是呼叫方法，不是元件 |

```python
# 只想要結果、而且要快 → batch
results = summarize.batch([{"doc": d1}, {"doc": d2}])

# 要把「對 list 逐項處理」變成管線裡的一個步驟 → map
chain = split_into_chunks | summarize.map() | merge_summaries
```

> 需要「管線中的一節」又要並行時，用 `RunnableLambda(lambda xs: summarize.batch(xs))` 包一層。

---
## 相關

- 多個**不同**分支同時跑（不是同一條 chain 套 list）→ [05-runnable-parallel.md](05-runnable-parallel.md)
