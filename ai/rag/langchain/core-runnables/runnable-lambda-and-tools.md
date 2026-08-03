# RunnableLambda

## RunnableLambda

- 把一個 Python Function / Lambda Function 包裝成符合 LangChain 規範的 `Runnable` 物件   
- 可以輕鬆打包進 LCEL pipe 當中

| 爲什麽需要 RunnableLambda 一般Function 不能裝進 LCEL pipe 不是 runnable, 不能invoke, stream 等操作 |
| :---- |

---

## \[特性\] 隱式觸發

把 Python Function / Lambda Function 裝進LCEL時，LangChain 會在背後自動幫你加上 `RunnableLambda`  

```python
# 你寫的程式碼：
chain = prompt | model | parser | (lambda x: x.upper())

# LangChain 幕後自動轉換成：
chain = prompt | model | parser | RunnableLambda(lambda x: x.upper())
```
---

## 不同例子

### A) Function

**1）Dictionary 裏面**

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

# 1. 兩個普通的 Python 函數（換言之皆主要參數，通常是上遊留下來的資料）
def clean_and_upper_topic(user_input: str) -> str:
    """普通函數：都要空字串強制轉大寫"""
    cleaned = user_input.strip()
    return cleaned.upper()

def get_word_count(user_input: str) -> int:
    """普通函數：計算乾淨文字的字數"""
    return len(user_input.strip())

# 2. 建立 Prompt
prompt = ChatPromptTemplate.from_template(
    "請為主題「{topic}」（字數：{count}）寫一個專欄行銷標題。"
)
model = ChatOpenAI(model="gpt-4o-mini")

# 3. 鏈裡混雜函數轉幾字典函數
# 鏈裡的 clean_and_upper_topic 和 get_word_count 會自動升級為 RunnableLambda
chain = {
    "topic": clean_and_upper_topic,
    "count": get_word_count
} | prompt | model | StrOutputParser()

# 4. 執行
# 輸入是一個帶有大空白的字串
result = chain.invoke("  artificial intelligence  ")
print(result)
```

**2）單獨在外面**

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

# 1. 定義一個普通的後處理函數
def save_to_database_and_format(ai_response: str) -> str:
    """普通函數：模擬把 AI 的回答存進資料庫，並加上漂亮的排版"""
    print(f"\n [系統訊息] 成功將 AI 回答存入資料庫，字數共 {len(ai_response)} 字。")

    # 做最後的格式加工
    return f"=== AI 專家的建議 ===\n{ai_response}\n===================="

prompt = ChatPromptTemplate.from_template("請給一個給新手程式設計師的建議。")
model = ChatOpenAI(model="gpt-4o-mini")

# 2. 普通函數單獨在管線的最後面
final_chain = prompt | model | StrOutputParser() | save_to_database_and_format

# 3. 執行
print(final_chain.invoke({}))
```

\- \- \- \- \- \- \-

### B) lambda

**1） Dictionary 裏面**

```python
prompt = ChatPromptTemplate.from_template("主題是 {topic}，長度限制為 {max_chars} 字。")

# lambda 在字典裡
# 兩個 lambda 都會同時收到外面的輸入字串 "  Generative AI  "
chain_a = {
    "topic": lambda x: x.strip().upper(),        # 處理後變成 "GENERATIVE AI"
    "max_chars": lambda x: len(x.strip()) * 2    # 處理後變成 26
} | prompt | ChatOpenAI()

print(chain_a.invoke("  Generative AI  "))
```

**2）單獨在外面**

```python
# 你寫的程式碼：
chain = prompt | model | parser | (lambda x: x.upper())

# LangChain 幕後自動轉換成：
chain = prompt | model | parser | RunnableLambda(lambda x: x.upper())
```

---

## 困難例子

```python
# 模擬一個縮寫器回傳的 Document 物件
class MockDocument:
    def __init__(self, content): self.page_content = content

def mock_retriever(query: str):
    return [MockDocument("LangChain 是一個抹建構 LLM 應用的強大框架。"), MockDocument("...")]

# 1. 定義普通函數：處理 List[Document] 變成純字串
def format_my_documents(docs: list) -> str:
    """將 Document 列表包裝、編號並黏合"""
    formatted_list = []
    for i, doc in enumerate(docs, 1):
        formatted_list.append(f"[文件 {i}] : {doc.page_content}")
    return "\n".join(formatted_list)

# 2. 定義普通函數：純粹用來在後台印出 log 的工具
def log_user_question(info: dict) -> str:
    """從上遊字典中拿出 question，印出 log，再原封不動傳回去"""
    print(f"【系統日誌】正在處理用戶問題：{info['question']}")
    return info["question"]

# 3. 建立鏈
prompt = ChatPromptTemplate.from_template("""請根據參考資料回答問題。
參考資料：
{context}

問題：{question}
""")
model = ChatOpenAI(model="gpt-4o-mini")

# 4. 複雜管線中的普通函數式轉換
rag_chain = (
    # 步驟 A：先把純字串輸入，變成一個包含 question 的大字典
    {
        "question": RunnablePassthrough()
    }
    # 步驟 B：使用 .assign() 追加。內部的普通函數會自動變身 RunnableLambda
    | RunnablePassthrough.assign(
        # 這裡會先把 question 丟給 retriever，再把結果 List 丟給普通函數 format_my_documents
        context=lambda x: mock_retriever(x["question"]) | format_my_documents,
        # 這裡把整個字典丟給 log_user_question 去印 log，重置回 question
        question=log_user_question
    )
    | prompt
    | model
    | StrOutputParser()
)

# 5. 執行
ans = rag_chain.invoke("LangChain是什麼？")
print("\n--- AI 回答 ---")
print(ans)
```

# bind\_tools()

## Complete Code

```python
# 1. 使用 @tool 裝飾器，並寫下極其重要的 Docstring 與型態提示！
@tool
def multiply(a: int, b: int) -> int:
    """將兩個整數相乘，並回傳計算結果。

    Args:
        a: 第一個整數
        b: 第二個整數
    """
    return a * b

# 2. 初始化一個支援工具調用的模型
model = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# 3. 使用 .bind_tools() 施展魔法！
model_with_tools = model.bind_tools([multiply])
```

```python
# 丟給模型一個需要計算的問題
response = model_with_tools.invoke("請問 256 乘以 12 是多少？")

print("--- 模型回傳的訊息型態 ---")
print(type(response))  # <class 'langchain_core.messages.ai.AIMessage'>

print("\n--- 檢查是否觸發工具調用 ---")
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

## Working in LCEL

```python
# 完美的 Agent 預處理管線
# model_with_tools
agent_chain = prompt | model.bind_tools([multiply, google_search])
```
