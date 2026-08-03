# RunnnableParallel

## RunnableParallel

- LangChain 幫你準備的「分流與並行處理處理器」  
- **能把原本單一的資料流拆分成多個分支，讓它們**同時（平行）執行   
- 並在最後將所有分支的結果自動打包成一個 **Python 字典（Dict）** 傳給下一個元件 

* Run two runnables (chain is a big runnable) at the same time

| Why use? save time (Running in parallel) from left to right (good structure) output dict, easy to work with other runnable |
| :---- |

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableParallel
from langchain_openai import ChatOpenAI

# 初始化模型與基本 Parser
model = ChatOpenAI(model="gpt-4o-mini")
parser = StrOutputParser()

# 定義兩個不同的分支鏈
translate_chain = ChatPromptTemplate.from_template("將以下文字翻譯成英文：{input}") | model | parser
poem_chain = ChatPromptTemplate.from_template("用以下主題寫一首短詩：{input}") | model | parser

# 使用 RunnableParallel 將兩個分支打包
# 字典的 Key (translation, poem) 就是最後輸出的 Key
parallel_chain = RunnableParallel(
    translation=translate_chain,
    poem=poem_chain
)

# 呼叫這條平行鏈
# 內部會同時啟動 translate_chain 和 poem_chain，不會傻傻地等一個完才做下一個
result = parallel_chain.invoke({"input": "大熊貓"})

print(result)
# 輸出結果會是一個乾淨的字典：
# {
#     "translation": "Giant Panda",
#     "poem": "竹林深處影重重，黑白分明憨態濃..."
# }
```

---

## **\[特性\]** Convert from dict：隱式 `RunnableParallel`

{ "context": ..., "question": ... } 本來只是一個普通的字典（Dict）。普通的字典是不能使用 | 運算子的，如果你在原生 Python 裡寫 {} | prompt，程式一定會崩潰報錯 

```python
map_chain = {
    "context": retriever,
    "question": RunnablePassthrough()
} | prompt
```

Convert to RunnableParallel automatically:

```python
map_chain = RunnableParallel(
    context=retriever,
    question=RunnablePassthrough()
) | prompt
```

\- \- \- \- \- \-  
Trigger Condition

1\. 靠「右邊」觸發 

- 當字典放在 | 的左邊，且右邊是一個合法的 Runnable（如 Prompt, LLM, Parser）時

```python
# 成功觸發！右邊的 prompt 施展了魔法，把左邊升級了
chain = {
    "context": retriever,
    "question": RunnablePassthrough()
} | prompt
```

2\. 靠「左邊」觸發 

- 當字典放在 `|` 的**右邊**，且左邊是一個合法的 `Runnable` 時，一樣能觸發！因為左邊的 Runnable 會主動去包裹右邊的字典。   
* lambda用了RunnableLambda \=\> 也是Runnable

```python
from langchain_core.runnables import RunnablePassthrough

# 成功觸發！
# 左邊的 Passthrough 是一個 Runnable，它看見右邊字典，會主動把右邊升級成 RunnableParallel
chain = RunnablePassthrough() | {
    "upper_text": lambda x: x.upper(),
    "lower_text": lambda x: x.lower()
}

print(chain.invoke("Hello"))
# 輸出：{'upper_text': 'HELLO', 'lower_text': 'hello'}
```

\- \- \- \- \- \-

### Entire flow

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

1\) pass str to both runnables (retriever, question)

2a) retriever use the passed str, do the simiilar search, returning the **list of documents**

2b) question passed same str in output

3\) use the passed dict, to generate the prompt

4\) returned the final prompt in `ChatPromptValue` 

Format/Type Problem: Vector Store Retriever 預設回傳的是 List\[Document\]，在 RAG 的管線中, Prompt Template 只能接受 String。

方式 1：最安全、推薦的標準寫法（手動格式化）

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

# 1. 定義一個小幫手函數：把 List[Document] 變成一個乾淨的字串
def format_docs(docs):
    # 把每個 Document 的 page_content 拿出來，用兩個換行符號接起來
    return "\n\n".join(doc.page_content for doc in docs)

# 2. 建立 LCEL 鏈
rag_chain = (
    {
        # 資料流：輸入字串 -> retriever 撈出 List[Document] -> format_docs 變成純字串
        "context": retriever | format_docs,
        "question": RunnablePassthrough()
    }
    | prompt
    | model
    | StrOutputParser()
)
```

\- \- \- \- \- \-

方式 2：LangChain 的隱式轉換

LangChain 的 ChatPromptTemplate 內部做了一層安全防護（Fallback）： 當資料流傳進 Prompt 模板時，如果 Prompt 發現 {context} 變數收到的不是字串，而是一個 List\[Document\]，它在強制填入文字之前，會自動在幕後幫你呼叫一種類似 str(doc) 的機制，強制把 Document 列表壓扁成字串。

雖然直接放 `retriever` 可能會動，但它隱式轉換出來的字串通常長得很醜（可能會包含 `Document(page_content='...', metadata={'source': ...})` 這些雜訊）。

這會導致兩個壞處：

- 浪費 Token：把沒必要的 metadata（如欄位名稱、資料庫 ID）也一起送給 LLM。
- 干擾模型回答：LLM 看到一堆 JSON 結構或程式碼雜訊，可能會影響它理解文本的準確度。
