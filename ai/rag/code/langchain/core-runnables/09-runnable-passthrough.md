---
title: RunnablePassthrough
aliases: [RunnablePassthrough, assign]
tags: [rag, langchain, runnable]
created: 2026-08-03
related: ["[[10-runnable-pick]]", "[[05-runnable-parallel]]"]
---

# RunnablePassthrough

讓資料「原封不動通過」，有兩種經典用法。

---
## A) 純粹複製：輸入什麼就吐回什麼

```python
identity_chain = RunnablePassthrough()
print(identity_chain.invoke("Hello"))  # "Hello"
```

---
## B) `.assign()`：保留舊欄位，追加新欄位

想在保留原本 dict 的前提下追加新 key（合併 dict）時用 `.assign()`，不用像 `RunnableParallel` 一樣手動把舊欄位複製一遍：

```python
from langchain_core.runnables import RunnablePassthrough

initial_data = {"base_value": 10}

# ❌ RunnableParallel：要手動複製舊欄位，否則會遺失
bad_approach = {
    "base_value": lambda x: x["base_value"],
    "double_value": lambda x: x["base_value"] * 2
}

# ✅ .assign()：自動繼承舊欄位，只需要寫新增的
good_approach = RunnablePassthrough.assign(
    double_value=lambda x: x["base_value"] * 2,
    triple_value=lambda x: x["base_value"] * 3
)

print(good_approach.invoke(initial_data))
# {'base_value': 10, 'double_value': 20, 'triple_value': 30}
```

---
## 綜合範例：Parallel + assign

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

def mock_search_db(query: str) -> str:
    return "2026年世界盃將由美國、加拿大和墨西哥聯合舉辦。"

model = ChatOpenAI(model="gpt-4o-mini")
prompt = ChatPromptTemplate.from_template("""
你是一個運動記者。請根據參考資料回答問題。
本次請求的系統追蹤碼是：{ticket_id}

參考資料：{context}
用戶問題：{question}
""")

orchestrator_chain = (
    # 1. 用 Parallel 把輸入字串轉成 dict，順便生成 ticket_id
    #    -> {"question": "...", "ticket_id": "TICKET_999"}
    RunnableParallel(
        question=RunnablePassthrough(),
        ticket_id=lambda x: "TICKET_999"
    )
    # 2. 用 .assign() 追加 context，同時保留 question、ticket_id
    #    -> {"question": "...", "ticket_id": "...", "context": "..."}
    | RunnablePassthrough.assign(
        context=lambda x: mock_search_db(x["question"])
    )
    | prompt
    | model
    | StrOutputParser()
)

print(orchestrator_chain.invoke("2026世界盃在哪舉辦？"))
```

---
## 鏈式 `.assign()`：逐步累積欄位

`.assign()` 可以一路串下去，每一步都在原 dict 上加東西；最後用 `RunnablePick` 把中間產物丟掉：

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

`.assign()` 的值可以是普通函數（自動升級成 `RunnableLambda`），也可以是**一整條 chain**（上面的 `prompt | llm | StrOutputParser()`）—— 那條 chain 收到的就是當下完整的 dict。

> `.assign()` 解決「後面步驟還要用到原始 query」的問題 —— 不必手動用 `RunnableParallel` 把 query 複製一份。

---
## 三個一起看

| 需求 | 用什麼 |
|---|---|
| 原樣傳遞 | `RunnablePassthrough()` |
| 保留原 dict、**新增** key | `RunnablePassthrough.assign(k=r)` |
| 從 dict **抽出** key、丟掉其餘 | `RunnablePick("k")` → [10-runnable-pick.md](10-runnable-pick.md) |
| 產生**全新** dict（舊欄位不保留） | `RunnableParallel` → [05-runnable-parallel.md](05-runnable-parallel.md) |
