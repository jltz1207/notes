---
title: RunnableParallel
aliases: [RunnableParallel, implicit dict conversion]
tags: [rag, langchain, runnable, concurrency]
created: 2026-08-03
related: ["[[12-runnable-binding]]", "[[09-runnable-passthrough]]", "[[06-runnable-each]]"]
---

# RunnableParallel

## 是什麼

- 把單一資料流拆成多個分支，同時（平行）執行
- 執行完後自動把所有分支結果打包成一個 dict，傳給下一個元件
- 優點：省時間（平行跑）、輸出是 dict、方便接下一個 Runnable

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableParallel
from langchain_openai import ChatOpenAI

model = ChatOpenAI(model="gpt-4o-mini")
parser = StrOutputParser()

translate_chain = ChatPromptTemplate.from_template("將以下文字翻譯成英文：{input}") | model | parser
poem_chain = ChatPromptTemplate.from_template("用以下主題寫一首短詩：{input}") | model | parser

# key（translation, poem）就是輸出 dict 的 key，兩個分支同時執行
parallel_chain = RunnableParallel(translation=translate_chain, poem=poem_chain)

result = parallel_chain.invoke({"input": "大熊貓"})
# {"translation": "Giant Panda", "poem": "竹林深處影重重，黑白分明憨態濃..."}
```

---
## 隱式轉換：`dict 自動變成 RunnableParallel`

原生 Python 字典不能用 `|`（`{} | prompt` 會直接報錯）。但在 LCEL 裡，只要滿足下面任一觸發條件，dict 就會自動被包成 `RunnableParallel`：

**1. 靠右邊觸發** —— 字典在 `|` 左邊，右邊是合法的 Runnable：

```python
chain = {
    "context": retriever,
    "question": RunnablePassthrough()
} | prompt
```

**2. 靠左邊觸發** —— 字典在 `|` 右邊，左邊是合法的 Runnable（左邊會主動包裹右邊的字典；lambda 因為會被轉成 `RunnableLambda`，本身也算 Runnable）：

```python
from langchain_core.runnables import RunnablePassthrough

chain = RunnablePassthrough() | {
    "upper_text": lambda x: x.upper(),
    "lower_text": lambda x: x.lower()
}
print(chain.invoke("Hello"))
# {'upper_text': 'HELLO', 'lower_text': 'hello'}
```

---
## 完整流程範例

```python
prompt = ChatPromptTemplate.from_template("""
請根據以下參考資料回答問題：
參考資料：{context}

問題：{question}
""")

map_chain = {
    "context": retriever,
    "question": RunnablePassthrough()
} | prompt

map_chain.invoke("LangChain 是什麼？")
```

流程：① 同一個字串同時傳給 `retriever` 和 `question` → ② `retriever` 用該字串做相似度搜尋，回傳 `List[Document]`；`question` 原樣傳回同一字串 → ③ 兩者組成的 dict 拿去 format prompt → ④ 回傳 `ChatPromptValue`

**型態問題**：Vector Store Retriever 預設回傳 `List[Document]`，但 Prompt Template 只接受字串。兩種處理方式：

**方式 1（推薦）：手動格式化**

```python
def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

rag_chain = (
    {
        "context": retriever | format_docs,   # List[Document] -> 字串
        "question": RunnablePassthrough()
    }
    | prompt
    | model
    | StrOutputParser()
)
```

**方式 2：LangChain 隱式轉換（不推薦）**

`ChatPromptTemplate` 若發現 `{context}` 收到的不是字串而是 `List[Document]`，會自動用類似 `str(doc)` 的方式硬轉成字串。可以動，但轉出來的字串會夾雜 `Document(page_content='...', metadata={...})` 這類雜訊 —— 浪費 token，也可能干擾模型理解。

---
## 型別與執行模型

| 建構語法 | IN → OUT | 執行方式 |
|---|---|---|
| `RunnableParallel(x=a, y=b)`、`{"x": a, "y": b}` | `In` → `dict` | **並行** |

- **IN 是共用的**：同一份輸入原封不動地送給每個分支，所以每個分支的 IN 型別都要能吃這份輸入
- **OUT 恆為 dict**：key 是你取的名字，value 是各分支的 OUT
- **真的並行**：sync 走 thread pool、async 走 asyncio，總延遲 ≈ 最慢那個分支，不是加總

```python
# Runnable[str, dict]
setup = {
    "context": retriever,               # str -> list[Document]
    "question": RunnablePassthrough(),  # str -> str
}
chain = setup | prompt | llm
# setup 產出 {"context": [...docs], "question": "..."} 再餵給 prompt
```

> 併發上限可用 `.with_config(max_concurrency=N)` 控制，見 [12-runnable-binding.md](12-runnable-binding.md)。

---
## 相關

- 要保留原輸入、只追加欄位（不用手動複製舊 key）→ [09-runnable-passthrough.md](09-runnable-passthrough.md)
- 同一條 chain 套用到 list 的每個元素（不是多個不同分支）→ [06-runnable-each.md](06-runnable-each.md)
