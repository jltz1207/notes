# LCEL

## LCEL

LCEL (LangChain Expression Language) is LangChain’s declarative way to chain components together using a simple pipe | operator. Developers use it to build AI apps quickly, as it provides streaming, parallelism, and async support out-of-the-box without extra code.

- use pipe operator **|**  
- to connect Runnables

### Composition

![][image39]

```
[使用者輸入: Dict]
      ↓
   (Prompt)
      ↓
[提示詞物件: PromptValue]
      ↓
   (LLM)
      ↓
[模型回傳訊息: ChatMessage]
      ↓
   (Parser)
      ↓
[最終結果: String/JSON]
```

---

## Basic Example

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

# 1. 定義 Prompt 模板
prompt = ChatPromptTemplate.from_template("請幫我寫一首關於 {topic} 的五言絕句。")

# 2. 定義模型
model = ChatOpenAI(model="gpt-4o-mini")

# 3. 定義輸出解析器
output_parser = StrOutputParser()

# 4. 用 | 運算子把大家串起來！
# 語法精髓：左邊的輸出會自動變成右邊的輸入
poem_chain = prompt | model | output_parser

# 5. 調用這條鏈
# 整個 chain 本身也是一個 Runnable，所以一樣用 .invoke()
result = poem_chain.invoke({"topic": "秋天的楓葉"})

print(result)
```

# Advanced Runnable Primitives

[image39]: ../images/image39.png
