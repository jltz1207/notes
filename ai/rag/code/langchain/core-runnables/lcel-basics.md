# LCEL (LangChain Expression Language)

LangChain 宣告式的元件串接方式，用 pipe 運算子 `|` 串接多個 `Runnable`。開箱即用支援 streaming、平行處理、async，不用額外寫這些邏輯。

## 資料流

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

![][image39]

## 範例

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

prompt = ChatPromptTemplate.from_template("請幫我寫一首關於 {topic} 的五言絕句。")
model = ChatOpenAI(model="gpt-4o-mini")
output_parser = StrOutputParser()

# 左邊的輸出自動變成右邊的輸入
poem_chain = prompt | model | output_parser

# chain 本身也是 Runnable，一樣用 .invoke()
result = poem_chain.invoke({"topic": "秋天的楓葉"})
print(result)
```

[image39]: ../images/image39.png
