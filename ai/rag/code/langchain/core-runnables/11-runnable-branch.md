---
title: RunnableBranch
aliases: [RunnableBranch, LCEL 條件分支]
tags: [rag, langchain, runnable]
created: 2026-08-31
related: ["[[04-edges-layer]]", "[[02-with-fallbacks]]"]
---

# RunnableBranch

> LCEL 的 if / elif / else。依條件把輸入路由到不同的 chain。

```python
from langchain_core.runnables import RunnableBranch

router = RunnableBranch(
    (lambda x: "code" in x["query"].lower(), code_chain),
    (lambda x: len(x["query"]) < 10, short_chain),
    default_chain,                    # 最後一個是 default，不帶 cond
)

router.invoke({"query": "python code for quicksort"})   # -> code_chain
```

| 建構語法 | 觸發條件 |
|---|---|
| `RunnableBranch((cond1, r1), (cond2, r2), ..., default)` | **第一個** `cond(input)` 為真的分支；全不中就走 default |

規則：

- 條件是普通 callable（`input -> bool`），不需要是 Runnable
- 由上而下短路判斷，第一個中的就跑，不會再試後面
- 最後一個參數是 default，**不帶條件**，而且**必填**

---
## 用 LLM 當路由器

條件也可以是先跑一次分類的結果。常見寫法是先 classify 成 dict 欄位，再交給 branch：

```python
classify = (
    ChatPromptTemplate.from_template("這個問題屬於 code / math / other？只回一個詞：{query}")
    | llm
    | StrOutputParser()
)

chain = (
    RunnablePassthrough.assign(topic=classify)
    | RunnableBranch(
        (lambda x: x["topic"].strip() == "code", code_chain),
        (lambda x: x["topic"].strip() == "math", math_chain),
        default_chain,
    )
)
```

---
## 限制與判準

- **型別退化**：整條鏈的靜態型別變成 `Runnable[Any, Any]`（各分支 OUT 不一定同型）
- **無法回頭**：走完一個分支就結束，沒有 loop、沒有共享狀態

| 情境 | 選擇 |
|---|---|
| 分支 ≤ 2–3 條、無狀態 | `RunnableBranch` |
| 分支多 / 有狀態 / 需要 loop 或回頭重試 | **LangGraph conditional edge** |

> Adaptive RAG、Corrective RAG 這類「檢索品質不夠就重寫 query 再檢索一次」的流程，本質上有 loop，用 `RunnableBranch` 寫不出來 —— 見 [graph-architecture/04-edges-layer.md](../graph-architecture/04-edges-layer.md)。

---
## 相關

- 錯誤時切備援（不是條件路由）→ [resilience-and-routing/02-with-fallbacks.md](../resilience-and-routing/02-with-fallbacks.md)
