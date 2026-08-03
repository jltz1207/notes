# RunnablePassthrough

## RunnablePassthrough

- `RunnablePassthrough` 的字面意思是「讓資料直接通過」  
- 它最神奇的地方在於，它有兩種完全不同的經典操作模式

## A) 純粹的資料複製

- 把input傳給output  
- 原封不動的

```python
# 輸入什麼，invoke() 就吐回什麼，完全不著痕跡
identity_chain = RunnablePassthrough()
print(identity_chain.invoke("Hello"))  # 輸出: "Hello"
```

\- \- \- \- \- \-

## B) 動態附加欄位

- 例如 {"question": "什麼是 AI？"}，你希望保留原本的鍵值，並在旁邊追加新的鍵值，而不是把舊的蓋掉。這時就要用 .assign()  
- 想merge dictionary

```python
from langchain_core.runnables import RunnablePassthrough

# 假設初始資料
initial_data = {"base_value": 10}

# ❌ 傳統的 RunnableParallel 寫法（你必須手動把舊的資料也寫進去，否則會遺失）
bad_approach = {
    "base_value": lambda x: x["base_value"],  # 苦力活：手動複製
    "double_value": lambda x: x["base_value"] * 2
}

# ✅ 使用 .assign() 的優雅寫法（自動繼承舊的，只需要增加的）
good_approach = RunnablePassthrough.assign(
    double_value=lambda x: x["base_value"] * 2,
    triple_value=lambda x: x["base_value"] * 3
)

print(good_approach.invoke(initial_data))
# 輸出：{'base_value': 10, 'double_value': 20, 'triple_value': 30}
# 原本的 base_value 完好如初地保留下來了！
```

# working with both

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

# 模擬一個檢索資料庫
def mock_search_db(query: str) -> str:
    return "2026年世界盃將由美國、加拿大和墨西哥聯合舉辦。"

model = ChatOpenAI(model="gpt-4o-mini")

prompt = ChatPromptTemplate.from_template("""
你是一個運動記者。請根據參考資料回答問題。
同時，請注意延封請求的系統追蹤碼是：{ticket_id}

參考資料：{context}
用戶問題：{question}
""")

# 完美的資料調度鏈
orchestrator_chain = (
    # 步驟 1：用戶只輸入一個字串 "2026世界盃在哪舉辦？"
    # 我們先用 Parallel 把字串轉成字典，並生成一個 ticket_id
    RunnableParallel(
        question=RunnablePassthrough(),
        ticket_id=lambda x: "TICKET_999"
    )
    # 此時資料流形狀：{"question": "2026世界盃...", "ticket_id": "TICKET_999"}

    # 步驟 2：我們要去找 context
    # 因為我們需要保留步驟 1 的 question 和 ticket_id，所以使用 .assign() 來「追加」context
    | RunnablePassthrough.assign(
        context=lambda x: mock_search_db(x["question"])
    )
    # 此時資料流形狀：{"question": "...", "ticket_id": "...", "context": "..."}

    # 步驟 3：完美契合 Prompt 的胃口，送入模型與解析器
    | prompt
    | model
    | StrOutputParser()
)

# 執行
print(orchestrator_chain.invoke("2026世界盃在哪舉辦？"))
```

- pass之外，額外追加 new state
