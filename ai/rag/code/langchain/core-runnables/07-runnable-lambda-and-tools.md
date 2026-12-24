---
title: RunnableLambda 與 bind_tools()
aliases: [RunnableLambda, bind_tools]
tags: [rag, langchain, runnable, tools]
created: 2026-08-03
related: ["[[08-runnable-generator]]", "[[03-lcel-basics]]", "[[01-runnable-basics]]"]
---

# RunnableLambda 與 bind_tools()

## 是什麼、為什麼需要

`RunnableLambda` 把一般的 Python function／lambda 包裝成符合 LangChain 規範的 `Runnable`。一般 function 不是 `Runnable`，無法 `.invoke()`、`.stream()`，也不能直接放進 LCEL pipe（`|`）。

---
## 隱式轉換

把 function／lambda 放進 LCEL 時，LangChain 會在背後自動幫你包一層 `RunnableLambda`，不需要手動包裝：

```python
# 你寫的：
chain = prompt | model | parser | (lambda x: x.upper())

# LangChain 幕後自動轉換成：
chain = prompt | model | parser | RunnableLambda(lambda x: x.upper())
```

這對一般 `def` function 和 `lambda` 都成立。

---
## 使用情境

### 1. 放在 dict 裡（作為某個 key 的值）

dict 裡每個 function／lambda 都會**各自**收到同一份上游輸入：

```python
def clean_and_upper_topic(user_input: str) -> str:
    return user_input.strip().upper()

def get_word_count(user_input: str) -> int:
    return len(user_input.strip())

prompt = ChatPromptTemplate.from_template(
    "請為主題「{topic}」（字數：{count}）寫一個專欄行銷標題。"
)
model = ChatOpenAI(model="gpt-4o-mini")

# clean_and_upper_topic、get_word_count 都會自動升級為 RunnableLambda
chain = {
    "topic": clean_and_upper_topic,
    "count": get_word_count
} | prompt | model | StrOutputParser()

result = chain.invoke("  artificial intelligence  ")
```

等價的 lambda 寫法：

```python
chain_a = {
    "topic": lambda x: x.strip().upper(),
    "max_chars": lambda x: len(x.strip()) * 2
} | prompt | ChatOpenAI()
```

---
### 2. 放在管線最後（單獨一個 callable，做後處理）

```python
def save_to_database_and_format(ai_response: str) -> str:
    """模擬存進資料庫，並加上排版"""
    print(f"[系統訊息] 已存入資料庫，字數共 {len(ai_response)} 字。")
    return f"=== AI 專家的建議 ===\n{ai_response}\n===================="

prompt = ChatPromptTemplate.from_template("請給一個給新手程式設計師的建議。")
model = ChatOpenAI(model="gpt-4o-mini")

final_chain = prompt | model | StrOutputParser() | save_to_database_and_format
```

---
## 進階範例：RAG 管線

搭配 `RunnablePassthrough.assign()`，在管線中途插入純函數做檢索、格式化、log：

```python
class MockDocument:
    def __init__(self, content): self.page_content = content

def mock_retriever(query: str) -> list:
    return [MockDocument("LangChain 是一個用來建構 LLM 應用的強大框架。"), MockDocument("...")]

def format_my_documents(docs: list) -> str:
    """將 Document 列表編號並黏合成字串"""
    return "\n".join(f"[文件 {i}] : {doc.page_content}" for i, doc in enumerate(docs, 1))

def log_user_question(info: dict) -> str:
    """印出 log，並把 question 原封不動傳回去"""
    print(f"【系統日誌】正在處理用戶問題：{info['question']}")
    return info["question"]

prompt = ChatPromptTemplate.from_template("""請根據參考資料回答問題。
參考資料：
{context}

問題：{question}
""")
model = ChatOpenAI(model="gpt-4o-mini")

rag_chain = (
    # A：把純字串輸入，變成含 question 的 dict
    {"question": RunnablePassthrough()}
    # B：.assign() 追加欄位，內部的普通函數自動升級為 RunnableLambda
    | RunnablePassthrough.assign(
        context=lambda x: format_my_documents(mock_retriever(x["question"])),
        question=log_user_question
    )
    | prompt
    | model
    | StrOutputParser()
)

ans = rag_chain.invoke("LangChain是什麼？")
```

> 原筆記中 `context=lambda x: mock_retriever(x["question"]) | format_my_documents` 語法有誤（`mock_retriever` 回傳 `list`，不能直接 `|` 一個 function），上面已修正為 `format_my_documents(mock_retriever(x["question"]))`。

---
## 限制 1：只吃一個位置參數

`RunnableLambda` 包的函式**只能收一個位置參數**（就是上游傳下來的那個值）。需要多個輸入時，用 dict 當載體：

```python
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough

# ❌ reranker.compress_documents(docs, query) 要兩個參數，不能直接 retriever | reranker

# ✅ 先用 RunnableParallel 把兩個值湊成一個 dict，再由 lambda 拆開
def rerank_step(x: dict) -> list[Document]:
    return reranker.compress_documents(x["docs"], x["query"])

chain = (
    RunnableParallel(query=RunnablePassthrough(), docs=retriever)
    | RunnableLambda(rerank_step)
)
```

這就是為什麼 LCEL 裡到處都是 dict —— 它是唯一能同時攜帶多個值往下傳的載體。代價是 **stringly-typed**：`x["docs"]` 打錯字要跑到那一步才發現。

---
## 限制 2：會阻斷 streaming

```python
# ❌ 等 LLM 全部輸出完才動作，打字機效果消失
llm | StrOutputParser() | RunnableLambda(lambda s: s.upper())

# ✅ 逐 chunk 流出
llm | StrOutputParser() | RunnableGenerator(to_upper)
```

原因與寫法見 [08-runnable-generator.md](08-runnable-generator.md)。

---
## 附帶好處：免費得到 tracing

包成 `RunnableLambda` 之後，這一步在 LangSmith 上就是一個獨立 span。配 `.with_config(run_name=...)` 給它一個看得懂的名字：

```python
r = RunnableLambda(retriever.retrieve).with_config(run_name="hybrid_rerank")
```

> 只是想要一個 tracing span，這樣就夠了 —— 不需要自訂 `Runnable` 子類，也不需要繼承 `RunnableSerializable`。

---
# bind_tools()

## 完整範例

```python
# 1. 用 @tool 裝飾器，Docstring 與型態提示是模型判斷參數的依據
@tool
def multiply(a: int, b: int) -> int:
    """將兩個整數相乘，並回傳計算結果。

    Args:
        a: 第一個整數
        b: 第二個整數
    """
    return a * b

# 2. 初始化支援 tool calling 的模型
model = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# 3. 綁定工具
model_with_tools = model.bind_tools([multiply])
```

```python
response = model_with_tools.invoke("請問 256 乘以 12 是多少？")

print(type(response))       # <class 'langchain_core.messages.ai.AIMessage'>
print(response.tool_calls)
```

```python
[{
    'name': 'multiply',
    'args': {'a': 256, 'b': 12},
    'id': 'call_abc123...',
    'type': 'tool_call'
}]
```

---
## 用在 LCEL 裡

```python
# Agent 預處理管線
agent_chain = prompt | model.bind_tools([multiply, google_search])
```
