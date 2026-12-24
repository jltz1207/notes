---
title: Output Parsers
aliases: [StrOutputParser, PydanticOutputParser, JsonOutputParser]
tags: [rag, langchain, structured-output]
created: 2026-08-03
related: ["[[02-with-structured-output]]"]
---

# Structure Output

---
# OutputParser

![BaseOutputParser（繼承自 Runnable，支援 LCEL）分兩類：純文字／標記類有 StrOutputParser、JsonOutputParser、MarkdownListOutputParser；結構化／物件類有 PydanticOutputParser、SimpleJsonOutputParser、EnumOutputParser](images/image73.png)

- 繼承了 `Runnable` , all of these has **invoke()**, **stream()** etc.  
- 它們可以無縫地放在 LCEL 鏈的最後端

```python
chain = prompt | model | output_parser
```

---
## A) StrOutputParser

- 不做任何複雜結構轉化，單純把 `AIMessage` 物件裡面的 **`content`（純文字字串）** 抽離出來。 

一般情況：

```python
message = chat_model.invoke("請提供一個NBA球隊和裡面最強的球員")
print(message.content)
```

```python
from langchain_core.output_parsers import StrOutputParser

chain = prompt | model | StrOutputParser()
# 執行後直接得到 string，而不是 AIMessage 物件
result_str = chain.invoke({"input": "你好"})
```

---
## B）PydanticOutputParser

- 將大模型的 JSON 字串，強行解析並驗證為 Python 的 Pydantic 物件  
- 內建了 `get_format_instructions()` 方法，能自動生成一段非常嚴謹的 JSON 格式語法指令，你可以直接注入到 Prompt 中，告訴大模型「必須按這個 JSON Schema 格式回答」 

```python
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.pydantic_v1 import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate

# 1. 定義你想要的 Python 資料結構
class TaskUrgency(BaseModel):
    task_name: str = Field(description="任務名稱")
    is_urgent: bool = Field(description="是否緊急，判斷標準為是否要在24小時內完成")
    reason: str = Field(description="判斷原因的簡短說明")

# 2. 初始化解析器
parser = PydanticOutputParser(pydantic_object=TaskUrgency)

# 3. 將格式化指令 (Format Instructions) 注入 Prompt
prompt = ChatPromptTemplate.from_messages([
    ("system", "請分析用戶輸入的任務。\n{format_instructions}"),
    ("human", "{user_input}")
]).partial(format_instructions=parser.get_format_instructions())  # 預先注入格式指令

# 4. 組裝 LCEL 鏈
chain = prompt | model | parser

# 5. 執行
result = chain.invoke({"user_input": "伺服器好像掛了，網頁進不去，今天下班前必須修好"})
print(type(result))  # 輸出: <class '__main__.TaskUrgency'>
print(result.is_urgent)  # 輸出: True (可以直接用點運算子呼叫屬性！)
```

---
## C) JsonOutputParser 

- 與 `PydanticOutputParser` 類似，但它不強制綁定特定的 Pydantic 類別，而是直接回傳一個 Python **`dict`**   
- 支援**串流Streaming。**能在線上即時解析出已經完整的 JSON 片段，這在構建有前端 UI 的即時儀表板時非常強大。
