---
title: 在 LangGraph node 裡用 LCEL
aliases: [LCEL in node, LangGraph + LangChain]
tags: [rag, langchain, langgraph, lcel]
created: 2026-08-03
related: ["[[03-lcel-basics]]", "[[01-node-signatures]]"]
---

# LangGraph \+ LangChain

---
# LCEL inside Node

---
### LCEL在Node內執行

在Node的funtion內部，我們將 State 中的某個variable（例如用戶輸入）傳給 LangChain 的 LCEL 鏈。

Decoupling： 觀察上面的程式碼可以發現，LCEL Chain（prompt | llm）並不知道自己被放在一個圖裡面。這種設計模式讓你的 Chain 可以單獨進行單元測試（Unit Test），非常易於維護。

```python
def generate_draft(state: GraphState):
    print("--- 節點 A：正在生成初稿 ---")
    # 從 LangGraph 的狀態中獲取輸入
    user_topic = state["topic"]

    # 建立 LangChain LCEL 鏈
    prompt = ChatPromptTemplate.from_template(
        "你是一位資深架構師。請針對主題：{topic}，撰寫一份簡短但專業的技術評估報告草稿。"
    )
    model = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)
    chain = prompt | model | StrOutputParser()

    # 執行 LangChain 鏈
    draft_result = chain.invoke({"topic": user_topic})

    # 回傳要更新的 State 欄位
    return {"draft": draft_result}
```
